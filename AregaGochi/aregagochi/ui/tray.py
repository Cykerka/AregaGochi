"""Иконка Арыга в системном лотке (StatusNotifierItem / AppIndicator).

Отдельного видимого окна нет: только значок и меню. Процесс живёт, пока
жив сам Арыг, и сам завершается, когда питомец полностью выключен — иначе
в панели оставался бы осиротевший значок.

Почему GTK3: на Hyprland/Quickshell работает org.kde.StatusNotifierWatcher,
а libayatana-appindicator3 — самый простой способ опубликовать иконку.
PyGObject уже стоит в системе; в venv его обычно нет, поэтому путь к
системным пакетам добавляется точечно.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
import traceback
from pathlib import Path

APP_ID = "aregagochi-tray"
LOCK_NAME = "tray.lock"
STATUS_FRESH_SECONDS = 15.0
START_GRACE_SECONDS = 20.0


# --- Мелкие утилиты ---------------------------------------------------------


def _add_system_gi() -> bool:
    """Добавить системный site-packages, чтобы import gi работал из venv."""
    version = f"{sys.version_info.major}.{sys.version_info.minor}"
    added = False
    for base in ("/usr/lib", "/usr/lib64", "/usr/lib/python3/dist-packages"):
        path = base if base.endswith("dist-packages") else os.path.join(base, f"python{version}", "site-packages")
        if os.path.isdir(path) and path not in sys.path:
            sys.path.append(path)
            added = True
    return added


def _pid_alive(pid: int | None) -> bool:
    if not pid or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    # Зомби отвечает на kill(0), но питомцем уже не является: без этой
    # проверки значок считал бы мёртвый процесс живым и висел бы вечно.
    try:
        state = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0]
        if state == "Z":
            return False
    except (OSError, IndexError):
        pass
    return True


def _tray_icon_path() -> Path | None:
    """Маленькая иконка 64×64: панели не любят огромные PNG в лотке."""
    try:
        from PIL import Image

        folder = Path(os.environ.get("XDG_RUNTIME_DIR") or "/tmp") / "aregagochi-tray"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "aregagochi.png"
        source = Path(__file__).resolve().parent.parent.parent / "assets" / "icon.png"
        if source.is_file() and (not path.is_file() or path.stat().st_mtime < source.stat().st_mtime):
            image = Image.open(source).convert("RGBA")
            image.thumbnail((64, 64), Image.Resampling.LANCZOS)
            image.save(path)
        return path if path.is_file() else None
    except Exception:
        return None


def _launcher() -> tuple[list[str], str]:
    """Команда запуска второй копии Арыга (для «перезапустить» и «панель»)."""
    from aregagochi.platform.autostart import launcher_argv, working_dir

    return launcher_argv(), working_dir()


def _spawn(args: list[str], cwd: str):
    return subprocess.Popen(
        args,
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


class _RegistryLock:
    """Один значок на пользователя: второй процесс лотка сразу выходит."""

    def __init__(self, folder: Path) -> None:
        self.file = None
        self.path = folder / LOCK_NAME
        folder.mkdir(parents=True, exist_ok=True)
        try:
            self.file = self.path.open("a+b")
            if sys.platform.startswith("win"):
                import msvcrt
                self.file.seek(0)
                msvcrt.locking(self.file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            if self.file is not None:
                self.file.close()
                self.file = None
            raise RuntimeError("значок Арыга уже показан") from None

    def release(self) -> None:
        if self.file is not None:
            try:
                self.file.close()
            except OSError:
                pass
            self.file = None


# --- Сам лоток --------------------------------------------------------------


class Tray:
    def __init__(self, gtk, glib, indicator_module, store):
        self.Gtk = gtk
        self.GLib = glib
        self.Indicator = indicator_module
        self.store = store
        self.started = time.monotonic()
        self.ever_seen = False
        self.last_pid: int | None = None
        self.dead_since: float | None = None
        self.restart_pid: int | None = None
        self.quitting = False
        self.quit_at: float | None = None
        self.children: list = []
        self._sub = False
        self._autostart_guard = False

        icon = _tray_icon_path()
        theme_dir = str(icon.parent) if icon else None
        self.indicator = self.Indicator.Indicator.new(
            APP_ID,
            "aregagochi" if icon else str(Path(__file__).resolve().parent.parent.parent / "assets" / "icon.png"),
            self.Indicator.IndicatorCategory.APPLICATION_STATUS,
        )
        if theme_dir:
            try:
                self.indicator.set_icon_theme_path(theme_dir)
            except Exception:
                pass
        self.indicator.set_title("Арыг")
        self.indicator.set_status(self.Indicator.IndicatorStatus.ACTIVE)
        self.menu = gtk.Menu()
        self._build_menu()
        self.menu.show_all()
        self.indicator.set_menu(self.menu)
        self._tick = self.tick
        glib.timeout_add_seconds(2, self._tick)
        self.refresh()

    # --- Меню ---------------------------------------------------------------

    def _item(self, label: str, callback) -> "object":
        item = self.Gtk.MenuItem(label=label)
        item.connect("activate", lambda *_a: callback())
        self.menu.append(item)
        return item

    def _build_menu(self) -> None:
        Gtk = self.Gtk
        self.state_item = Gtk.MenuItem(label="Арыг: проверяю…")
        self.state_item.set_sensitive(False)
        self.menu.append(self.state_item)
        self.menu.append(Gtk.SeparatorMenuItem())

        self._item("Позвать Арыга", lambda: self.command("summon"))
        self._item("Прогнать", lambda: self.command("kick"))
        self.audience_item = self._item("На публике", self.toggle_audience)
        self.pause_item = self._item("Пауза показов", self.toggle_pause)
        self.menu.append(Gtk.SeparatorMenuItem())
        self._item("Открыть панель управления", self.open_hub)
        self._item("Перезапустить Арыга", self.restart)
        self.autostart_item = Gtk.CheckMenuItem(label="Автозапуск")
        self._autostart_guard = True
        try:
            self.autostart_item.set_active(self._autostart_on())
        finally:
            self._autostart_guard = False
        self.autostart_item.connect("toggled", self.on_autostart)
        self.menu.append(self.autostart_item)
        self.menu.append(Gtk.SeparatorMenuItem())
        self._item("Полностью завершить работу", self.quit_all)

    # --- Состояние ----------------------------------------------------------

    def status(self) -> dict:
        try:
            value = self.store.get("status", {})
        except Exception:
            return {}
        return value if isinstance(value, dict) else {}

    def settings(self) -> dict:
        try:
            return self.store.settings()
        except Exception:
            return {}

    def is_running(self) -> bool:
        status = self.status()
        pid = status.get("pid")
        if not _pid_alive(pid):
            return False
        age = time.time() - float(status.get("at", 0) or 0)
        return age <= STATUS_FRESH_SECONDS

    def alive_pid(self) -> int | None:
        status = self.status()
        pid = status.get("pid")
        return int(pid) if _pid_alive(pid) else None

    def _autostart_on(self) -> bool:
        try:
            from aregagochi.platform.autostart import is_autostart

            return bool(is_autostart())
        except Exception:
            return False

    def _state_text(self) -> str:
        if self.quitting:
            return "выключается"
        status = self.status()
        pid = status.get("pid")
        if not _pid_alive(pid):
            return "выключен"
        age = time.time() - float(status.get("at", 0) or 0)
        if age > STATUS_FRESH_SECONDS:
            return "не отвечает"
        state = str(status.get("state") or "")
        mood = status.get("mood")
        pretty = {
            "quiet": "тишина",
            "away": "ждёт возвращения",
            "idle": "тихо ждёт",
            "game": "идёт игра",
            "fullscreen": "полный экран",
            "normal": "вне рабочего пространства",
            "визит": "на сцене",
            "спит": "отдыхает",
            "отсутствует": "где-то ходит",
            "выброшен": "улетел",
            "отключён": "показы на паузе",
        }.get(state, state or "работает")
        return f"{pretty}, настроение {mood}" if isinstance(mood, int) else pretty

    def refresh(self) -> None:
        self.state_item.set_label("Арыг: " + self._state_text())
        settings = self.settings()
        enabled = bool(settings.get("enabled", True))
        self.audience_item.set_label("Вернуть авторежим" if settings.get("audience") == "on" else "На публике")
        self.pause_item.set_label("Продолжить показы" if not enabled else "Пауза показов")
        self.pause_item.set_sensitive(self.alive_pid() is not None)
        if not self._autostart_guard:
            on = self._autostart_on()
            if self.autostart_item.get_active() != on:
                self._autostart_guard = True
                try:
                    self.autostart_item.set_active(on)
                finally:
                    self._autostart_guard = False
        try:
            self.indicator.set_title("Арыг: " + self._state_text())
        except Exception:
            pass

    # --- Команды ------------------------------------------------------------

    def command(self, action: str, value=None) -> bool:
        try:
            self.store.send(action, value)
        except Exception:
            traceback.print_exc()
            return False
        return True

    def toggle_audience(self):
        settings = self.store.settings()
        settings["audience"] = "auto" if settings["audience"] == "on" else "on"
        self.store.put("settings", settings)
        self.refresh()

    def toggle_pause(self) -> None:
        action = "resume" if not bool(self.settings().get("enabled", True)) else "pause"
        self.command(action)
        self.refresh()

    def on_autostart(self, item) -> None:
        if self._autostart_guard:
            return
        from aregagochi.platform.autostart import set_autostart

        try:
            set_autostart(bool(item.get_active()))
        except Exception:
            traceback.print_exc()
        self.refresh()

    def open_hub(self) -> None:
        args, cwd = _launcher()
        try:
            _spawn([*args, "--hub"], cwd)
        except Exception:
            traceback.print_exc()

    def _signal(self, pid: int, number: int) -> None:
        try:
            os.kill(pid, number)
        except OSError:
            pass

    def restart(self) -> None:
        pid = self.alive_pid()
        self.restart_pid = pid
        self.dead_since = None
        if pid:
            # SIGTERM, без почтового ящика: старый процесс не успел бы
            # прочитать shutdown, и новый Арыг выключился бы от чужой
            # команды. Сигнал исполняет только тот процесс, которому он
            # действительно адресован.
            self._signal(pid, signal.SIGTERM)
        else:
            self._launch_pet()

    def finish_restart(self, lock) -> None:
        # The parent waits for this tray on shutdown. Its desktop lock has
        # already been released, so waiting for the PID here would deadlock.
        if self.restart_pid == os.getppid() and not self.quitting:
            self.restart_pid = None
            lock.release()
            self._launch_pet()

    def _reap(self) -> None:
        for child in list(self.children):
            if child.poll() is not None:
                self.children.remove(child)

    def _launch_pet(self) -> None:
        args, cwd = _launcher()
        try:
            # Подчистить команды, оставшиеся от старого процесса.
            try:
                self.store.drop("shutdown", "stop")
            except Exception:
                pass
            self.children.append(_spawn(args, cwd))
            # Новому процессу нужно время на старт: сторож не должен
            # принять паузу за «Арыг умер» и выключить значок.
            self.started = time.monotonic()
            self.ever_seen = False
            self.dead_since = None
        except Exception:
            traceback.print_exc()

    def quit_all(self) -> None:
        self.quitting = True
        self.quit_at = time.monotonic() + 12.0
        pid = self.alive_pid()
        if pid:
            # Сначала вежливо: Арыг успевает попрощаться и сохраниться.
            self._signal(pid, signal.SIGTERM)
        else:
            self.stop()

    def stop(self) -> None:
        self.Gtk.main_quit()

    # --- Сторож -------------------------------------------------------------

    def tick(self) -> bool:
        now = time.monotonic()
        self._reap()
        pid = self.alive_pid()
        if pid:
            self.ever_seen = True
            self.dead_since = None
            self.last_pid = pid
        else:
            if self.dead_since is None:
                self.dead_since = now

        # Перезапуск: дождаться смерти старого pid и поднять нового Арыга.
        if self.restart_pid is not None and not _pid_alive(self.restart_pid):
            self.restart_pid = None
            self._launch_pet()
            pid = self.alive_pid()

        if self.quitting:
            if not pid:
                self.stop()
                return False
            if self.quit_at is not None and now >= self.quit_at:
                # Не попрощался за 12 секунд — выключаем принудительно,
                # иначе «Полностью завершить» оставило бы процесс сиротой.
                self._signal(pid, signal.SIGKILL)
                self.store.drop("shutdown", "stop")
                self.stop()
                return False
        elif self.restart_pid is not None:
            pass  # ждём завершения старого процесса
        elif self.ever_seen and not pid and self.dead_since is not None:
            # Питомец сам вышел через меню или упал — значок не должен висеть.
            if now - self.dead_since >= 4.0:
                self.stop()
                return False
        elif not self.ever_seen and now - self.started >= START_GRACE_SECONDS:
            # Арыг так и не стартовал (например, уже была запущена другая копия).
            self.stop()
            return False

        self.refresh()
        return True


def _acquire(gui) -> "_RegistryLock | None":
    from aregagochi import config

    try:
        return _RegistryLock(config.get_save_dir())
    except RuntimeError:
        return None


WATCHER = "org.kde.StatusNotifierWatcher"
WATCHER_PATH = "/StatusNotifierWatcher"


def _watch_registration(Gio, GLib, indicator_backend):
    current = None

    def vanished(bus, name):
        nonlocal current
        current = None

    def appeared(bus, name, owner):
        nonlocal current
        current = token = object()

        def check():
            if current is token:
                _ensure_registered(Gio, GLib, bus, owner, indicator_backend, retry)
            return False

        def retry():
            if current is token:
                GLib.timeout_add_seconds(10, check)
                return True
            return False

        GLib.timeout_add_seconds(3, check)

    return Gio.bus_watch_name(
        Gio.BusType.SESSION, WATCHER, Gio.BusNameWatcherFlags.NONE,
        appeared, vanished,
    )


def _ensure_registered(Gio, GLib, bus, owner, indicator_backend, retry):
    # A late shell can miss AppIndicator's initial registration. Give the
    # library first chance, then repair only a missing item on this connection.
    def checked(connection, result):
        try:
            items = connection.call_finish(result).unpack()[0]
        except GLib.Error:
            retry()
            return
        sender = connection.get_unique_name()
        if any(item.split("/", 1)[0] == sender for item in items):
            return
        # Verify the registration on the next pass, even if the shell
        # silently ignored it while loading. Stop polling once listed.
        if not retry():
            return
        root = "ayatana" if "Ayatana" in indicator_backend else "canonical"
        path = f"/org/{root}/NotificationItem/{APP_ID.replace('-', '_')}"
        connection.call(
            owner, WATCHER_PATH, WATCHER, "RegisterStatusNotifierItem",
            GLib.Variant("(s)", (path,)), None, Gio.DBusCallFlags.NONE, 3000, None,
        )

    bus.call(
        owner, WATCHER_PATH, "org.freedesktop.DBus.Properties", "Get",
        GLib.Variant("(ss)", (WATCHER, "RegisteredStatusNotifierItems")),
        None, Gio.DBusCallFlags.NONE, 3000, None, checked,
    )
    return False


def run() -> None:
    if not sys.platform.startswith("linux"):
        return
    _add_system_gi()
    try:
        import gi

        gi.require_version("Gtk", "3.0")
        try:
            gi.require_version("AyatanaAppIndicator3", "0.1")
            from gi.repository import AyatanaAppIndicator3 as Indicator
        except (ValueError, ImportError):
            gi.require_version("AppIndicator3", "0.1")
            from gi.repository import AppIndicator3 as Indicator
        from gi.repository import Gio, GLib, Gtk
    except Exception:
        # Без PyGObject лотка нет, но сам Арыг должен работать.
        return

    from aregagochi import config
    from aregagochi.core.control import Store

    folder = config.get_save_dir()
    folder.mkdir(parents=True, exist_ok=True)
    lock = _acquire(Gtk)
    if lock is None:
        return
    store = None
    try:
        store = Store(folder / "control.sqlite3")
        tray = Tray(Gtk, GLib, Indicator, store)

        def _terminate(_signum, _frame):
            tray.stop()

        for number in (signal.SIGTERM, signal.SIGINT):
            try:
                signal.signal(number, _terminate)
            except (ValueError, OSError):
                pass
        watch = _watch_registration(Gio, GLib, Indicator.__name__)
        try:
            Gtk.main()
        finally:
            Gio.bus_unwatch_name(watch)
        tray.finish_restart(lock)
    except Exception:
        traceback.print_exc()
    finally:
        if store is not None:
            try:
                store.db.close()
            except Exception:
                pass
        lock.release()
