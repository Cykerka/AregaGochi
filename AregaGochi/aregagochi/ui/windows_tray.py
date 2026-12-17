"""Windows notification icon, owned by the desktop process, never by a preview."""
import subprocess
import threading

from aregagochi import config
from aregagochi.core.conductor import open_store
from aregagochi.platform.autostart import launcher_argv, working_dir


def command(action):
    # pystray runs the Windows message loop on a separate thread. Do not
    # share the conductor's SQLite connection or access SDL from that thread.
    if action == "hub":
        subprocess.Popen([*launcher_argv(), "--hub"], cwd=working_dir())
        return
    store = open_store()
    try:
        store.send(action)
    finally:
        store.db.close()


def start():
    from PIL import Image
    from pystray import Icon, Menu, MenuItem

    def item(label, action, default=False):
        return MenuItem(label, lambda: command(action), default=default)

    with Image.open(config.ASSETS_DIR / "icon.png") as art:
        icon = Icon("AregaGochi", art.convert("RGBA"), config.APP_TITLE, Menu(
            item("Открыть пульт", "hub", True),
            item("Позвать", "summon"),
            item("Прогнать", "kick"),
            Menu.SEPARATOR,
            item("Пауза", "pause"),
            item("Продолжить", "resume"),
            item("Завершить работу", "shutdown"),
        ))
    # The shell may be unavailable during startup. Never block the game
    # on Explorer or leave a non-daemon message loop behind on shutdown.
    thread = threading.Thread(target=icon.run, name="tray", daemon=True)
    thread.start()

    def close():
        icon.stop()
        thread.join(timeout=1)

    return close
