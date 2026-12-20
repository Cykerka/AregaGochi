"""Assemble offline kits from a committed tree and pre-fetched dependencies."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "dist"


def archive(path, folder, windows):
    def neutral(info):
        info.uid = info.gid = 0
        info.uname = info.gname = ""
        info.pax_headers = {}
        return info

    if windows:
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as kit:
            for file in sorted(folder.rglob("*")):
                if file.is_file():
                    kit.write(file, file.relative_to(folder.parent))
    else:
        with tarfile.open(path, "w:gz") as kit:
            kit.add(folder, arcname=folder.name, filter=neutral)
    with path.open("rb") as stream:
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    print(digest.hexdigest(), path.name, sep="  ")


def add_windows(app, runtime, wheels):
    target = app / "runtime"
    with zipfile.ZipFile(runtime) as z:
        z.extractall(target)
    pth = target / "python312._pth"
    if not pth.exists():
        raise ValueError("Expected CPython 3.12 embeddable x64")
    pth.write_bytes(b"python312.zip\r\n.\r\n..\r\n")
    packages = set()
    for path in sorted(wheels.glob("*.whl")):
        name = path.name.split("-")[0].lower()
        if name in packages or not path.name.endswith(("-win_amd64.whl", "-none-any.whl")):
            raise ValueError(f"Duplicate or wrong platform: {path.name}")
        packages.add(name)
        with zipfile.ZipFile(path) as z:
            for member in z.namelist():
                if ".data/headers/" not in member:
                    z.extract(member, target)
    if missing := {"pygame", "numpy", "pillow", "pycaw", "comtypes", "psutil", "pystray", "six", "certifi"} - packages:
        raise ValueError(f"Missing {missing}")
    for file, args in (("Start", ""), ("Control", "--hub"), ("Stop", "--stop"),
                       ("Check", "--check-content")):
        command = ('"runtime\\python.exe"' if file == "Check" else
                   'start "" "runtime\\pythonw.exe"')
        contents = f'@echo off\r\ncd /d "%~dp0" || exit /b 1\r\n{command} -B -X utf8 -m aregagochi {args}\r\n'
        if file == "Check":
            contents += "pause\r\n"
        (app / f"{file}.cmd").write_bytes(contents.encode("ascii"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--linux-wheels", type=Path)
    parser.add_argument("--windows-wheels", type=Path)
    parser.add_argument("--embed", type=Path)
    args = parser.parse_args()
    if not args.linux_wheels and not args.windows_wheels:
        parser.error("Provide at least one wheel directory")
    DEST.mkdir(exist_ok=True)
    ref = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    for win, wheels in ((False, args.linux_wheels), (True, args.windows_wheels)):
        if not wheels:
            continue
        with tempfile.TemporaryDirectory() as stage:
            stage = Path(stage)
            paths = ["aregagochi", "data", "assets", "run.py", "README.md", "BETA.md",
                     "requirements.txt", "tests", "ARCHITECTURE.md", "PROJECT_CONCEPT.md"]
            if not win:
                paths += ["install.sh", "uninstall.sh", "scripts"]
            app = stage / "AregaGochi"
            app.mkdir()
            with subprocess.Popen(["git", "archive", "HEAD", *paths], stdout=subprocess.PIPE,
                                  cwd=ROOT) as proc:
                with tarfile.open(fileobj=proc.stdout, mode="r|") as tar:
                    tar.extractall(app, filter="data")
                if proc.wait():
                    raise RuntimeError("git archive failed")
            (app / "LICENSE").write_bytes(subprocess.check_output(
                ["git", "show", "HEAD:LICENSE"], cwd=ROOT))
            if win:
                add_windows(app, args.embed, wheels)
                name = f"AregaGochi-beta-windows-x64-{ref}.zip"
            else:
                if not all(len(list(wheels.glob(f"{dep}-*cp314-*x86_64.whl"))) == 1
                           for dep in ("numpy", "pillow", "pygame")):
                    raise ValueError("Expected cp314 x86_64 wheels")
                (app / "wheels").mkdir()
                for dep in ("pygame", "numpy", "pillow"):
                    wheel, = wheels.glob(f"{dep}-*cp314-*x86_64.whl")
                    shutil.copyfile(wheel, app / "wheels" / wheel.name)
                name = f"AregaGochi-beta-linux-x86_64-py314-{ref}.tar.gz"
            archive(DEST / name, app, win)


if __name__ == "__main__":
    main()
