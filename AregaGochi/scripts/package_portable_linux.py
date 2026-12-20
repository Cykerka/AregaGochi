"""Build the offline Linux kit from a git snapshot, uv Python and pinned wheels.

Fetch once with the bundled CPython 3.13 from a Linux x86_64 build machine.
    uv python install 3.13.16
    "$(uv python find --managed-python 3.13.16)" -m pip download --no-deps \
        --only-binary=:all: -d /tmp/areg-wheels-linux313 pygame==2.6.1 numpy==2.4.6 pillow==12.2.0
Build without network access.
    python3 scripts/package_portable_linux.py --wheels /tmp/areg-wheels-linux313
"""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RUNTIME = Path.home()/".local/share/uv/python/cpython-3.13.16-linux-x86_64-gnu"
WHEELS = {
    "pygame-2.6.1": "ef07c0103d79492c21fced9ad68c11c32efa6801ca1920ebfd0f15fb46c78b1c",
    "numpy-2.4.6": "a7830bab239b79cda9c08c2da014761cafb48da6150e1da17ac06283f43b6089",
    "pillow-12.2.0": "eedf4b74eda2b5a4b2b2fb4c006d6295df3bf29e459e198c90ea48e130dc75c3",
}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def copy_runtime(target, runtime, wheels):
    # python-build-standalone uses a statically linked interpreter. Never copy
    # uv's site-packages, scripts, build headers or compiled bytecode.
    binary = target/"bin/python3.13"
    binary.parent.mkdir(parents=True)
    shutil.copy2(runtime/"bin/python3.13", binary)
    lib = target/"lib/python3.13"
    shutil.copytree(runtime/"lib/python3.13", lib, symlinks=True, ignore=shutil.ignore_patterns(
        "site-packages", "__pycache__", "*.pyc", "config-3.13-*", "ensurepip", "idlelib",
        "tkinter", "turtledemo", "turtle.py", "venv", "_tkinter.*.so"))
    for config in lib.glob("_sysconfigdata*.py"):
        config.write_text(config.read_text().replace(str(runtime.resolve()), "/install"))
    packages = lib/"site-packages"
    for name, sha in WHEELS.items():
        wheel, = wheels.glob(name+"-cp313-cp313-manylinux*x86_64.whl")
        if digest(wheel) != sha:
            raise ValueError(f"Unexpected wheel digest for {wheel.name}")
        with zipfile.ZipFile(wheel) as z:
            for member in z.namelist():
                if member.startswith(("pygame/docs/", "pygame/examples/")) or ".data/headers/" in member:
                    continue
                z.extract(member, packages)
    # Keep child processes, autostart and direct launches isolated alike.
    binary.with_name(binary.name+"._pth").write_text(
        "../lib/python3.13\n../lib/python3.13/lib-dynload\n../lib/python3.13/site-packages\n../..\n")


def stage_app(app, ref):
    paths = ["aregagochi", "data", "assets", "run.py", "README.md"]
    if "BETA.md" in git("ls-tree", "--name-only", ref).decode().splitlines():
        paths.append("BETA.md")
    with subprocess.Popen(["git", "archive", ref, *paths], cwd=ROOT, stdout=subprocess.PIPE) as proc:
        with tarfile.open(fileobj=proc.stdout, mode="r|") as tar:
            tar.extractall(app, filter="data")
        if proc.wait():
            raise RuntimeError("git archive failed")
    (app/"LICENSE").write_bytes(git("show", ref+":LICENSE"))
    # The binary pygame wheel references the LGPL but omits its full text.
    for license_path in ("/usr/share/licenses/spdx/LGPL-2.1-or-later.txt",
                         "/usr/share/common-licenses/LGPL-2.1"):
        if Path(license_path).is_file():
            shutil.copyfile(license_path, app/"pygame-LGPL-2.1.txt")
            break
    (app/"portable_setup.py").write_bytes(git("show", ref+":AregaGochi/scripts/portable_setup.py"))
    manifest = {"revision": ref, "wheels": WHEELS, "data": {
        f.relative_to(app).as_posix(): digest(f) for f in sorted((app/"data").rglob("*")) if f.is_file()}}
    (app/"AregaGochi-Portable.json").write_text(json.dumps(manifest, indent=2))
    (app/"Run.sh").write_text('''#!/bin/sh
set -eu
cd -P "$(dirname -- "$0")"
unset PYTHONHOME PYTHONPATH
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1

# Ryoku ships GTK4/PyGObject for its system Python 3.14. Use those bindings
# with bundled CPython 3.14 wheels when present; otherwise keep the fully
# standalone CPython 3.13 path for other distributions.
if [ "${1:-}" != "--check-content" ] && [ -d ./runtime-py314 ] && command -v python3.14 >/dev/null 2>&1; then
    if python3.14 -c 'import gi, cairo' >/dev/null 2>&1; then
        export PYTHONPATH="$PWD/runtime-py314"
        exec python3.14 -B -X utf8 -m aregagochi "$@"
    fi
fi
exec ./runtime/bin/python3.13 -B -X utf8 -m aregagochi "$@"
''')
    (app/"Run.sh").chmod(0o755)
    for name, args in (("Control", "--hub"), ("Stop", "--stop"),
                       ("Install", "portable_setup.py install"), ("Uninstall", "portable_setup.py uninstall")):
        launcher = app/f"{name}.sh"
        if name in ("Control", "Stop"):
            launcher.write_text(f'#!/bin/sh\nset -eu\ncd -P "$(dirname -- "$0")"\nexec ./Run.sh {args} "$@"\n')
        else:
            launcher.write_text('#!/bin/sh\nset -eu\ncd -P "$(dirname -- "$0")"\n'
                                'unset PYTHONHOME PYTHONPATH\nexport PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1\n'
                                f'exec ./runtime/bin/python3.13 -B -X utf8 {args}\n')
        launcher.chmod(0o755)
    (app/"START-LINUX.txt").write_text("""Арыг · Linux x86_64 · переносимая сборка

Распакуйте архив полностью. Откройте терминал в папке AregaGochi.
./Run.sh             запустить персонажа
./Control.sh         открыть пульт
./Stop.sh            завершить работающие копии
./Run.sh --window    запустить в окне
./Run.sh --check-content    проверить тексты

Установка необязательна. ./Install.sh добавляет две записи в меню приложений.
Папка по умолчанию — ~/.local/share/aregagochi-portable. Обновление тем же
скриптом из новой распаковки. Сначала закройте Арыга и пульт. Изменённые
тексты переносятся при обновлении и копируются при удалении. ./Uninstall.sh
удаляет установленную копию и сохраняет историю. Перед перемещением
распакованной папки отключите автозапуск, если включали его из неё.

Внутри CPython 3.13, pygame, Pillow и NumPy. Интернет не требуется. Нужен
Linux x86_64 с glibc 2.28+ и графической средой. На Ryoku с Python 3.14,
GTK4, PyGObject и Cairo автоматически выбирается нативный Wayland-слой.
Для прозрачности нужен X11 с композитором или XWayland, libX11 и libXext.
Для нативного Wayland нужны системные Python 3.14, PyGObject, Cairo, GTK4
и gtk4-layer-shell. Для трея нужны GTK3 и AppIndicator. Если нет значка,
используйте ./Control.sh.
Редактирование сценариев описано в data/README.md.
""")


def archive(app, path):
    forbidden = os.fsencode(str(Path.home())+"/")
    def clean(info):
        if not (info.isfile() or info.isdir()):
            raise ValueError(f"Unexpected link or special file: {info.name}")
        info.uid = info.gid = info.mtime = 0
        info.uname = info.gname = ""
        info.pax_headers = {}
        return info
    for file in app.rglob("*"):
        if file.is_symlink() or file.suffix == ".pyc" or "__pycache__" in file.parts:
            raise ValueError(f"Unexpected file: {file}")
        if file.is_file() and forbidden in file.read_bytes():
            raise ValueError(f"Home path in {file}")
    path.parent.mkdir(exist_ok=True)
    with path.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=5, mtime=0) as stream:
            with tarfile.open(mode="w|", fileobj=stream) as kit:
                kit.add(app, arcname=app.name, filter=clean)
    print(digest(path), path.name, sep="  ")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, default=DEFAULT_RUNTIME)
    parser.add_argument("--wheels", type=Path, required=True)
    parser.add_argument("--wheels-py314", type=Path,
                        help="optional CPython 3.14 pygame, numpy and pillow wheels for native Wayland")
    args = parser.parse_args()
    ref = git("rev-parse", "--short", "HEAD").decode().strip()
    with tempfile.TemporaryDirectory() as temp:
        app = Path(temp)/"AregaGochi"
        app.mkdir()
        stage_app(app, ref)
        copy_runtime(app/"runtime", args.runtime, args.wheels)
        if args.wheels_py314:
            expected = (("pygame", ("pygame-*", "pygame_ce-*")),
                        ("numpy", ("numpy-*",)), ("pillow", ("pillow-*",)))
            target = app/"runtime-py314"
            target.mkdir()
            for dep, patterns in expected:
                matches = [wheel for pattern in patterns
                           for wheel in args.wheels_py314.glob(f"{pattern}cp314-*x86_64.whl")]
                if len(matches) != 1:
                    raise ValueError(f"Expected one CPython 3.14 x86_64 wheel for {dep}")
                with zipfile.ZipFile(matches[0]) as wheel:
                    for member in wheel.namelist():
                        if ".data/headers/" not in member and not member.startswith(".data/scripts/"):
                            wheel.extract(member, target)
        subprocess.run([app/"Run.sh", "--check-content"], check=True)
        archive(app, ROOT/"dist"/f"AregaGochi-beta-linux-x86_64-portable-{ref}.tar.gz")


if __name__ == "__main__":
    main()
