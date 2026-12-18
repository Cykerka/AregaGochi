"""Background release checks and per-user installation. No network on the SDL thread."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
from urllib.request import urlopen

from aregagochi import __version__, config

REPO = "Cykerka/AregaGochi"
WINDOWS = sys.platform == "win32"
ROOT = Path(sys.executable).parent if WINDOWS else config.PROJECT_ROOT
MARK = "AregaGochi-Portable.json"


def installed():
    if WINDOWS:
        return getattr(sys, "frozen", False) and (ROOT/"unins000.exe").is_file()
    return sys.platform.startswith("linux") and (ROOT/MARK).is_file()


def select(release, windows=WINDOWS, current=__version__):
    tag = release["tag_name"]
    match = re.fullmatch(r"(?:v|aryg-)(\d+)\.(\d+)\.(\d+)", tag)
    if not match or release.get("draft") or release.get("prerelease"):
        return
    if tuple(map(int, match.groups())) <= tuple(map(int, current.split("."))):
        return
    version = ".".join(match.groups())
    short = version.removesuffix(".0")
    name = f"Aryg-Setup-{short}.exe" if windows else f"Aryg-{short}-linux-x86_64.tar.gz"
    url = f"https://github.com/{REPO}/releases/download/{tag}/{name}"
    for asset in release["assets"]:
        digest = asset.get("digest") or ""
        if (asset["name"] == name and asset["browser_download_url"] == url
                and re.fullmatch("sha256:[a-f0-9]{64}", digest)):
            return version, url, digest[7:]


def download(url, digest, path):
    checksum = hashlib.sha256()
    with urlopen(url, timeout=20) as response, path.open("xb") as dest:
        while chunk := response.read(256 * 1024):
            checksum.update(chunk)
            dest.write(chunk)
    if checksum.hexdigest() != digest:
        raise ValueError("SHA-256 mismatch")


def linux_swap(root, work):
    stage, old = work/"AregaGochi", work/"previous"
    original = json.loads((root/MARK).read_text())["data"]
    for file in (root/"data").rglob("*"):
        key = str(file.relative_to(root))
        if file.is_file() and hashlib.sha256(file.read_bytes()).hexdigest() != original.get(key):
            (stage/key).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file, stage/key)
    subprocess.run([stage/"Run.sh", "--check-content"], check=True, timeout=60)
    root.rename(old)
    try:
        stage.rename(root)
        launch(root, work)
    except Exception:
        if root.exists():
            root.rename(stage)
        old.rename(root)
        raise


def launch(root, work):
    child = subprocess.Popen([root/"Run.sh"], cwd=root,
                             env=dict(os.environ, ARYG_READY=str(work/"ready")))
    for _ in range(300):
        if child.poll() is not None:
            raise RuntimeError("startup failed")
        if (work/"ready").exists():
            return
        time.sleep(.1)
    child.kill()
    child.wait()
    raise TimeoutError()


def linux_apply(root, work, parent):
    while os.getppid() == parent:
        time.sleep(.1)
    try:
        linux_swap(root, work)
    except Exception:
        if (root/"Run.sh").exists():
            subprocess.Popen([root/"Run.sh"], cwd=root)
        raise
    finally:
        if not (work/"previous").exists() or (work/"ready").exists():
            shutil.rmtree(work, ignore_errors=True)


# Inno updates its existing uninstall registration. Keep a file backup until
# the replacement desktop has completed initialization.
POWERSHELL = r"""
$ErrorActionPreference='Stop'
$r=$env:ARYG_ROOT
$w=$env:ARYG_WORK
$exe=Join-Path $r 'Aryg.exe'
$old=Join-Path $w 'previous'
Wait-Process -Id $env:ARYG_PARENT -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2
try {
    Copy-Item -LiteralPath $r -Destination $old -Recurse
    $setup=Join-Path $w 'setup.exe'
    if ((Get-FileHash -LiteralPath $setup).Hash -ne $env:ARYG_HASH) { throw 'hash' }
    $p=Start-Process $setup -ArgumentList "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /NORESTARTAPPLICATIONS /DIR=`"$r`"" -PassThru -Wait
    if ($p.ExitCode) { throw 'setup' }
    $p=Start-Process $exe -ArgumentList '--check-content' -PassThru -Wait
    if ($p.ExitCode) { throw 'content' }
    $env:ARYG_READY=Join-Path $w 'ready'
    $p=Start-Process $exe -WorkingDirectory $r -PassThru
    for ($i=0; $i -lt 300; $i++) {
        if ($p.HasExited) { throw 'startup' }
        if (Test-Path -LiteralPath $env:ARYG_READY) { break }
        Start-Sleep -Milliseconds 100
    }
    if (!(Test-Path -LiteralPath $env:ARYG_READY)) { $p.Kill(); $p.WaitForExit(); throw 'timeout' }
} catch {
    Remove-Item Env:ARYG_READY -ErrorAction SilentlyContinue
    if ($setup) { Get-ChildItem -LiteralPath $old -Force | Copy-Item -Destination $r -Force -Recurse }
    Start-Process $exe -WorkingDirectory $r
}
Remove-Item -LiteralPath $w -Recurse -Force
"""


def handoff(work, digest):
    env = dict(os.environ)
    env.pop("LD_PRELOAD", None)
    if WINDOWS:
        import base64
        env.update(ARYG_ROOT=str(ROOT), ARYG_WORK=str(work), ARYG_HASH=digest,
                   ARYG_PARENT=str(os.getpid()), PYINSTALLER_RESET_ENVIRONMENT="1")
        command = [str(Path(env["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"),
                   "-NoProfile", "-NonInteractive", "-EncodedCommand",
                   base64.b64encode(POWERSHELL.encode("utf-16le")).decode()]
    else:
        command = [sys.executable, "-B", "-c",
                   "import sys; from pathlib import Path; from aregagochi.updates import linux_apply; "
                   "linux_apply(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]))",
                   str(ROOT), str(work), str(os.getpid())]
    subprocess.Popen(command, cwd=ROOT if not WINDOWS else ROOT.parent, env=env,
                     creationflags=subprocess.CREATE_NO_WINDOW if WINDOWS else 0,
                     start_new_session=not WINDOWS)


class Updates:
    offer = work = error = None
    busy = False
    buttons = ()

    def __init__(self, store):
        self.store = store
        self.due = store.get("update_later", 0)

    def tick(self):
        if self.work:
            self.store.put("update_exit", time.time())
            try:
                handoff(self.work, self.offer[2])
            except OSError:
                shutil.rmtree(self.work, ignore_errors=True)
                self.work = None
                self.error = "Установка не запустилась"
                return False
            return True
        if not self.busy and not self.offer and time.time() >= self.due:
            self.due = time.time() + 21600
            self.start(self.check)

    def start(self, job):
        self.busy = True

        def run():
            try:
                job()
            except Exception:
                from aregagochi.app import log_exception
                if self.offer:
                    self.error = "Не вышло. Повторим позже?"
                    log_exception("обновление")
            finally:
                self.busy = False
        threading.Thread(target=run, daemon=True).start()

    def check(self):
        with urlopen(f"https://api.github.com/repos/{REPO}/releases/latest", timeout=6) as response:
            self.offer = select(json.load(response))

    def prepare(self):
        _, url, digest = self.offer
        work = Path(tempfile.mkdtemp(prefix=".aryg-", dir=ROOT.parent if not WINDOWS else None))
        try:
            path = work/"setup.exe" if WINDOWS else work/"kit.tar.gz"
            download(url, digest, path)
            if not WINDOWS:
                with tarfile.open(path) as archive:
                    archive.extractall(work, filter="data")
            self.work = work
        except Exception:
            shutil.rmtree(work, ignore_errors=True)
            raise

    def click(self, pos):
        if self.busy or not self.offer:
            return
        for index, rect in enumerate(self.buttons):
            if rect.collidepoint(pos):
                if index or self.error:
                    self.due = time.time() + 86400
                    self.store.put("update_later", self.due)
                    self.offer = self.error = None
                else:
                    self.start(self.prepare)
                self.buttons = ()
                return True

    def draw(self, screen, scene):
        import math
        import pygame
        from aregagochi.ui.actor import draw_actor
        if not hasattr(self, "font"):
            from aregagochi.ui.text import load_font
            self.font = load_font(17)
        x, y = screen.get_width()//2, screen.get_height()-85
        jump = abs(math.sin(time.monotonic()*4))
        draw_actor(screen, scene, x, y-90-35*jump, angle=15*math.sin(time.monotonic()*8),
                   scale=100/scene.current_height(), startled=jump > .7, clone=True)
        panel = pygame.Rect(x-195, y-90, 390, 84)
        pygame.draw.rect(screen, (38, 31, 56), panel, border_radius=14)
        line = self.error or ("Качаю новые штаны…" if self.busy else
                              f"Поймал патч {self.offer[0]}! Пришьём к штанам?")
        label = self.font.render(line, True, "white")
        screen.blit(label, label.get_rect(center=(x, y-68)))
        self.buttons = []
        if not self.busy:
            for i, text in enumerate(["Позже"] if self.error else ["Обновить", "Завтра"]):
                box = pygame.Rect(x-178+i*184, y-46, 172, 34)
                pygame.draw.rect(screen, (104, 73, 162), box, border_radius=8)
                label = self.font.render(text, True, "white")
                screen.blit(label, label.get_rect(center=box.center))
                self.buttons.append(box)
