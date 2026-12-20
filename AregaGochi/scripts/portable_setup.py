"""Per-user installation of a complete portable tree. No network or system Python."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from aregagochi.platform.desktop_entry import exec_arg, path_value
from aregagochi.updates import MARK, preserve_edits


SOURCE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("XDG_DATA_HOME") or Path.home()/".local/share").resolve()
TARGET = DATA/"aregagochi-portable"
MENU = DATA/"applications"
ENTRIES = {"aregagochi-portable.desktop": ("Арыг", "Run.sh"),
           "aregagochi-portable-hub.desktop": ("Арыг · Пульт", "Control.sh")}


def ensure_closed():
    """Never stop a running pet from a different installation."""
    binary = (TARGET/"runtime/bin/python3.13").resolve()
    for proc in Path("/proc").glob("[0-9]*"):
        try:
            if proc.name == str(os.getpid()):
                continue
            executable = (proc/"exe").resolve()
            command = (proc/"cmdline").read_bytes().split(b"\0")
            cwd = (proc/"cwd").resolve()
            module_run = b"-m" in command and b"aregagochi" in command
            if executable == binary or (cwd == TARGET.resolve() and module_run):
                raise SystemExit("Закройте пульт и Арыга из установленной копии и повторите.")
        except OSError:
            pass


def backup_edits():
    original = json.loads((TARGET/MARK).read_text())["data"]
    current = {f.relative_to(TARGET).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
               for f in (TARGET/"data").rglob("*") if f.is_file()}
    if current != original:
        backup = Path(tempfile.mkdtemp(dir=DATA, prefix="AregaGochi-content-"))
        shutil.copytree(TARGET/"data", backup/"data", symlinks=True)
        print("Копия изменённых текстов сохранена в", backup)


def entry(name, script):
    path = exec_arg(TARGET/script)
    icon = path_value(TARGET/"assets/icon.png")
    return (f'[Desktop Entry]\nType=Application\nName={name}\nExec={path}\n'
            f'Icon={icon}\nTerminal=false\nCategories=Game;\nX-AregaGochi-Portable=true\n')


def install():
    if TARGET == SOURCE:
        print("Арыг уже установлен в", TARGET)
        return
    if TARGET.is_relative_to(SOURCE) or SOURCE.is_relative_to(TARGET):
        raise SystemExit("Распакуйте архив вне папки установки.")
    MENU.mkdir(parents=True, exist_ok=True)
    entries = {MENU/key: entry(*value) for key, value in ENTRIES.items()}
    for path in entries:
        if path.is_symlink() or (path.exists() and "X-AregaGochi-Portable=true" not in path.read_text()):
            raise SystemExit(f"Уже существует чужой ярлык {path}")
    with tempfile.TemporaryDirectory(dir=DATA, prefix=".arega-") as folder:
        stage, old = Path(folder)/"new", Path(folder)/"old"
        shutil.copytree(SOURCE, stage, symlinks=True, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        if TARGET.exists():
            ensure_closed()
            preserve_edits(TARGET, stage)
        subprocess.run([stage/"Run.sh", "--check-content"], check=True)
        if TARGET.exists():
            ensure_closed()
            backup_edits()
            TARGET.rename(old)
        try:
            stage.rename(TARGET)
        except OSError:
            if old.exists():
                old.rename(TARGET)
            raise
        for path, text in entries.items():
            staged = Path(folder)/path.name
            staged.write_text(text)
            staged.replace(path)
    print("Установлено в", TARGET)
    print("Меню приложений — «Арыг» и «Арыг · Пульт».")


def uninstall():
    if not TARGET.exists():
        print("Установленная копия отсутствует.")
        return
    ensure_closed()
    backup_edits()
    for name in ENTRIES:
        path = MENU/name
        if path.is_file() and "X-AregaGochi-Portable=true" in path.read_text():
            path.unlink()
    startup = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home()/".config")/"autostart/aregagochi.desktop"
    if startup.is_file() and f"Path={path_value(TARGET)}" in startup.read_text().splitlines():
        startup.unlink()
    shutil.rmtree(TARGET)
    print("Программа удалена. История и настройки остались в", DATA/"AregaGochi")


if __name__ == "__main__":
    if TARGET.is_symlink() or TARGET.exists() and not (TARGET/MARK).is_file():
        raise SystemExit(f"Эта папка не принадлежит установщику Арыга — {TARGET}")
    if sys.argv[1:] == ["install"]:
        install()
    elif sys.argv[1:] == ["uninstall"]:
        uninstall()
    else:
        raise SystemExit("Используйте Install.sh или Uninstall.sh")
