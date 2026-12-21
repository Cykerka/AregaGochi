"""Запуск Арыга.

Windows: прозрачное окно на весь экран поверх всех окон, виден только Арыг
(цветовой ключ). Linux: Wayland layer-shell, если доступен, иначе
X11/XWayland. Если оверлей не открылся — честное обычное окно.
Флаг --window принудительно открывает окно на любой ОС, --desktop требует
рабочий стол и падает с понятной ошибкой, если его нет.

Единственный модуль, который владеет pygame-инициализацией.

Защита от «сам закрылся»: игра запускается через pythonw без консоли, поэтому
любая ошибка раньше просто убивала окно. Теперь ошибка в кадре пишется в лог
(%APPDATA%\\AregaGochi\\errors.log), кадр пропускается, игра живёт дальше.
Фатальная ошибка при запуске показывается нативным окном — чтобы её было видно.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import traceback
import time
from datetime import datetime

if sys.platform == "win32":
    # Use a software DIB for the full-monitor colour-key surface.
    os.environ.setdefault("SDL_FRAMEBUFFER_ACCELERATION", "0")

import pygame

from aregagochi import config, platform
from aregagochi.core.session_control import StopRequest
from aregagochi.ui.desktop_scene import DesktopScene, STATE_PANIC

ERROR_LOG_NAME = "errors.log"
MAX_ERRORS_PER_SESSION = 300   # столько ошибок подряд — значит всё сломалось, показываем и выходим


def log_path():
    """Путь к logs-файлу в папке сейва (создаём папку, если её нет)."""
    folder = config.get_save_dir()
    folder.mkdir(parents=True, exist_ok=True)
    return folder / ERROR_LOG_NAME


def log_exception(where: str) -> None:
    """Записать текущее исключение в лог и на stderr (если консоль есть). Никогда не бросает."""
    text = f"\n[{datetime.now():%Y-%m-%d %H:%M:%S}] {where}\n{traceback.format_exc()}"
    try:
        sys.stderr.write(text)
        sys.stderr.flush()
    except Exception:
        pass
    try:
        with open(log_path(), "a", encoding="utf-8") as f:
            f.write(text)
    except Exception:
        pass


def log_info(message: str) -> None:
    """Строка в лог без стектрейса (старт, выход)."""
    text = f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {message}\n"
    try:
        with open(log_path(), "a", encoding="utf-8") as f:
            f.write(text)
    except Exception:
        pass


def _soften_console() -> None:
    """Не падать на кириллице, если stdout/stderr перенаправлены в cp1252/cp866.

    Python в Windows пишет в консоль через WriteConsoleW, но при `> файл` или
    в GUI-сборке поток может быть в однобайтовой кодировке. Ошибка вывода
    не должна убивать команду `--stop`.
    """
    for stream in (sys.stdout, sys.stderr):
        if stream is None or not hasattr(stream, "reconfigure"):
            continue
        try:
            stream.reconfigure(errors="replace")
        except (OSError, ValueError, AttributeError):
            pass


def show_error(text: str) -> None:
    """Показать ошибку нативным окном (для pythonw, где консоли нет)."""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, text[-1800:], "Арыг: ошибка", 0x10)
            return
        except Exception:
            pass
    try:
        print(text, file=sys.stderr)
    except Exception:
        pass


class DesktopUnavailable(RuntimeError):
    """Запрошенный режим поверх рабочего стола недоступен."""


class _OverlayPlatform:
    """Пробрасывает команды платформы, но мышь берёт из активного оверлея."""

    def __init__(self, backend) -> None:
        self.backend = backend

    def __getattr__(self, name):
        return getattr(platform, name)

    def pointer_pos(self):
        return self.backend.pointer_pos()

    def buttons_pressed(self):
        return self.backend.buttons_pressed()


class Game:
    """Окно и главный цикл. При выходе сохраняет Арыга."""

    def __init__(self, windowed: bool | None = None, *, require_desktop: bool = False) -> None:
        self.stop_request = StopRequest()
        self.focus_poll = 0.0
        self.game_active = self.manager_active = self.desktop_active = False
        self.stop_poll = 0.0
        platform.make_dpi_aware()
        if windowed is None:
            windowed = not platform.DESKTOP_MODE_SUPPORTED
        if require_desktop and not platform.DESKTOP_MODE_SUPPORTED:
            raise DesktopUnavailable(
                "Режим рабочего стола недоступен на этой системе: "
                "Арыг умеет жить поверх рабочего стола только на Windows и Linux."
            )

        # Linux-оверлей должен переключить SDL на dummy до инициализации дисплея:
        # эту переменную SDL читает один раз при создании дисплея.
        self.linux_overlay = False
        self.linux_overlay_backend = None
        self.linux_size = None
        if not windowed and sys.platform.startswith("linux"):
            failures = []
            if os.environ.get("WAYLAND_DISPLAY"):
                try:
                    from aregagochi.platform import linux_wayland
                    if linux_wayland.available():
                        self.linux_size = linux_wayland.open_overlay()
                        self.linux_overlay_backend = linux_wayland
                except Exception as exc:
                    failures.append(f"Wayland layer-shell: {exc}")
                    try:
                        linux_wayland.close_overlay()
                    except Exception:
                        pass
            if self.linux_overlay_backend is None:
                try:
                    from aregagochi.platform import linux_x11
                    self.linux_size = linux_x11.open_overlay()
                    self.linux_overlay_backend = linux_x11
                except Exception as exc:
                    failures.append(f"X11/XWayland: {exc}")
            self.linux_overlay = self.linux_overlay_backend is not None
            if not self.linux_overlay:
                message = "; ".join(failures) or "не найден поддерживаемый оверлей"
                if require_desktop:
                    raise DesktopUnavailable(f"Не удалось открыть Арыга на рабочем столе: {message}")
                log_info(f"Оверлей недоступен ({message}), открываюсь обычным окном")
                windowed = True

        # A native Linux layer only needs a software buffer, not a hidden GL context.
        pygame.display.init()
        pygame.font.init()
        self.clock = pygame.time.Clock()
        self.screen = None
        self.scene = None
        self.running = False
        self.termination_requested = False
        self.frames = 0
        self.errors = 0
        if not windowed:
            try:
                self._open_desktop_overlay()
                self.desktop_active = True
                return
            except Exception as exc:
                if self.linux_overlay:
                    self.linux_overlay_backend.close_overlay()
                    self.linux_overlay = False
                    self.linux_overlay_backend = None
                    if os.environ.get("SDL_VIDEODRIVER") in ("offscreen", "dummy"):
                        os.environ.pop("SDL_VIDEODRIVER", None)
                    pygame.display.quit()
                if require_desktop:
                    pygame.quit()
                    raise DesktopUnavailable(f"Не удалось открыть Арыга на рабочем столе: {exc}") from exc
                log_exception("прозрачный режим не удался, открываюсь окном")
                if not pygame.display.get_init():
                    pygame.display.init()
        self._open_window()

    def _open_window(self) -> None:
        """Отладочный режим: обычное окно, Арыг на чёрном фоне."""
        os.environ.pop("SDL_VIDEO_WINDOW_POS", None)
        self.screen = pygame.display.set_mode(config.WINDOW_SIZE)
        pygame.display.set_caption("Арыг (окно)")
        self.scene = DesktopScene(exit_cb=self.stop, platform_api=platform)

    def _open_desktop_overlay(self) -> None:
        """Прозрачный питомец поверх всего экрана.

        Windows: pygame-окно на весь экран + цветовой ключ (чистый чёрный
        прозрачен и для глаза, и для мыши).
        Linux: SDL рисует в offscreen-поверхность, кадр уходит в ARGB-окно
        (platform/linux_x11.py или linux_wayland.py), мышь приходит из X11
        или GTK layer-surface.
        """
        if self.linux_overlay:
            backend = self.linux_overlay_backend
            width, height = self.linux_size
            self.screen = pygame.display.set_mode((width, height))
            pygame.display.set_caption("Арыг")
            self.scene = DesktopScene(
                exit_cb=self.stop,
                platform_api=_OverlayPlatform(backend),
            )
            # pygame.mouse on offscreen has no real pointer; use the selected
            # native input source (X11/XWayland or GTK Wayland layer surface).
            self.scene._mouse_pos = backend.pointer_pos
            self.scene._mouse_pressed = backend.buttons_pressed
            return
        os.environ.pop("SDL_VIDEO_WINDOW_POS", None)
        width, height = pygame.display.get_desktop_sizes()[0]
        self.screen = pygame.display.set_mode((width, height), pygame.NOFRAME)
        pygame.display.set_caption("Арыг")
        platform.apply_desktop_window(always_on_top=True)
        self.scene = DesktopScene(exit_cb=self.stop, platform_api=platform)
        if sys.platform == "win32":
            from aregagochi.platform import windows
            self.scene._mouse_pos = windows.pointer_pos
            self.scene._mouse_pressed = windows.buttons_pressed

    # --- Цикл ------------------------------------------------------------------

    def _follow_output(self, name):
        if not self.linux_overlay:
            return
        follow = getattr(self.linux_overlay_backend, "follow_output", None)
        size = follow(name) if follow else None
        if not size:
            return
        self.screen = pygame.display.set_mode(size)
        lo, hi = self.scene._walk_range()
        self.scene.x = max(lo, min(hi, self.scene.x))
        self.scene.y = self.scene.floor_y()

    def stop(self) -> None:
        self.running = False

    def _handle_terminate_signal(self, _signum, _frame) -> None:
        """Defer SIGTERM handling to the main loop so the scene can react safely."""
        self.termination_requested = True

    def run(self) -> None:
        from aregagochi.ui.visit_player import VisitPlayer
        from aregagochi.platform.life import boot_id, first_boot_visit
        player = VisitPlayer(self.scene, getattr(self, "preview_hour", None)) if isinstance(self.scene, DesktopScene) else None
        preview = getattr(self, "preview_scene", None)
        if preview:
            player.preview = True
            player.director.start(preview, player.hour if player.hour is not None else datetime.now().hour)
        from aregagochi.core.conductor import Conductor, open_store
        conductor = Conductor(player,open_store()) if player and not preview else None
        pending_boot = bool(player and not preview)
        sensors = None
        close_tray = None
        if self.desktop_active and conductor:
            from aregagochi.platform.activity import Sensors
            from aregagochi.platform.autostart import configure_once
            from aregagochi.updates import installed
            configure_once(conductor.store, installer_managed=sys.platform == "win32" and installed())
            display = None
            if sys.platform == "win32":
                try:
                    from aregagochi.ui import windows_tray
                    close_tray = windows_tray.start()
                except Exception:
                    log_exception("значок Windows")
                display = pygame.display.get_wm_info().get("window"), pygame.display.get_desktop_sizes()
            sensors = Sensors(display)
        from aregagochi.updates import Updates, installed
        updates = Updates(conductor.store) if conductor and installed() else None
        if conductor:
            conductor.updates = updates
        busy = False
        blank = False
        intro_presented = False
        self.running = True
        previous_sigterm = None
        try:
            previous_sigterm = signal.signal(signal.SIGTERM, self._handle_terminate_signal)
        except ValueError:
            # signal.signal is only available from Python's main thread.
            pass
        try:
            while self.running:
                fps = 2 if blank else config.FPS
                if not blank and player and player.low_motion():
                    fps = min(fps, 30)
                dt = self.clock.tick(fps) / 1000.0
                self.frames += 1
                self.stop_poll -= dt
                if self.stop_poll <= 0:
                    self.stop_poll = 0.25
                    if self.stop_request.requested():
                        self.stop()
                        break

                if self.termination_requested:
                    self.termination_requested = False
                    request_exit = getattr(self.scene, "_request_exit", None)
                    if request_exit is None or (conductor and (conductor.blocked or self.scene.invisible)):
                        self.stop()
                        break
                    request_exit()

                if updates:
                    sample = sensors.snapshot if sensors else None
                    defer = sensors is not None and (sample is None or sample.defer_install)
                    if updates.tick(automatic=self.desktop_active, defer_install=defer):
                        break
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        self.running = False
                        break
                    if (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
                            and not (player and player.director.blue_screen)
                            and config.DEV_MODE and not getattr(self.scene, "menu_open", False)):
                        self.running = False
                        break
                    try:
                        if (updates and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                                and updates.click(event.pos)):
                            continue
                        self.scene.handle_event(event)
                    except Exception:
                        self._count_error("событие")

                if not self.running:
                    break

                # Один плохой кадр не должен убить Арыга: лог — и дальше
                try:
                    if conductor:
                        conductor.poll(dt,self.clock.get_fps())
                        if self.scene.exit_requested:
                            break
                    if sensors:
                        old_width = self.screen.get_width()
                        sensors.options = (conductor.d.settings["idle_minutes"],
                                           conductor.d.settings["music"], not blank,
                                           conductor.d.settings.get("cinema_titles", False)
                                           and conductor.d.settings["apps"] and conductor.d.settings["enabled"])
                        sig = sensors.snapshot
                        self.focus_poll -= dt
                        if self.focus_poll <= 0 and sig:
                            self.focus_poll = .5
                            output, workspace = sig.output, sig.workspace
                            if sys.platform == "win32":
                                from aregagochi.platform.virtual_desktop import follow_foreground
                                follow_foreground()
                                from aregagochi.platform.workspaces import windows_output
                                import ctypes
                                output, rect = windows_output(conductor.d.settings["output"] if conductor else "")
                                if rect and rect != getattr(self,"monitor_rect",None):
                                    x,y,w,h=rect
                                    if self.screen.get_size()!=(w,h):
                                        self.screen=pygame.display.set_mode((w,h),pygame.NOFRAME)
                                        platform.apply_desktop_window()
                                    hwnd=pygame.display.get_wm_info()["window"]
                                    ctypes.windll.user32.SetWindowPos(ctypes.c_void_p(hwnd),None,x,y,w,h,0x14)
                                    self.monitor_rect=rect
                            if conductor:
                                conductor.output,conductor.workspace=output,workspace
                            self._follow_output((conductor.d.settings["output"] if conductor else "") or output)
                            if self.screen.get_width() != old_width and player.home:
                                player.home = round(player.home * self.screen.get_width() / old_width)
                            if pending_boot:
                                conductor.boot(first_boot_visit(config.get_save_dir(), boot_id()), desktop=True)
                                pending_boot = False
                            conductor.sense(sig, time.monotonic())
                            if self.scene.exit_requested:
                                break
                            busy = sig.idle is not None and 0 < sig.idle < 1.8
                    elif conductor:
                        # Window fallback still obeys manual audience / quiet mode.
                        if pending_boot:
                            conductor.boot(first_boot_visit(config.get_save_dir(), boot_id()), desktop=False)
                            pending_boot = False
                        self.focus_poll -= dt
                        if self.focus_poll <= 0:
                            from aregagochi.core.context import Signals
                            self.focus_poll = .5
                            conductor.sense(Signals(), time.monotonic())
                    if not player or not player.director.blue_screen:
                        intro_presented = False
                    first_intro_frame = not intro_presented and player and player.director.blue_screen
                    if first_intro_frame:
                        # Startup and the wait for the first desktop sample aren't screen time.
                        dt = 0.
                    if ((sensors and not sig or conductor and conductor.blocked)
                            and self.scene.state != STATE_PANIC):
                        hidden_now = True
                    else:
                        if player:
                            # A suspended or stalled process never catches up a show in one frame.
                            if conductor and self.scene.state != STATE_PANIC:
                                conductor.update(min(dt,1.),busy)
                            else:
                                player.update(min(dt,1.),busy=busy)
                        else:
                            self.scene.update(dt)
                        hidden_now = self.scene.invisible is True
                    show_update = updates and sensors and sensors.snapshot and updates.can_show(conductor, self.scene)
                    if updates and not show_update:
                        updates.buttons = ()
                    if show_update:
                        hidden_now = False
                        self.screen.fill((0, 0, 0))
                        updates.draw(self.screen, self.scene)
                    elif not hidden_now or not blank:
                        # A failed renderer must never restrict the next clear.
                        self.screen.set_clip(None)
                        if hidden_now:
                            self.screen.fill((0, 0, 0))
                        else:
                            (player or self.scene).draw(self.screen)
                    if player and player.finished:
                        self.stop()
                    if hidden_now and blank:
                        if self.linux_overlay:
                            idle = getattr(self.linux_overlay_backend, "pump_idle", None)
                            if idle:
                                idle()
                        continue
                    if self.linux_overlay:
                        # Пока Арыга тащат, Wayland-оверлею нужен весь экран
                        # как область ввода, иначе быстрый жест обрывается.
                        from aregagochi.ui.desktop_scene import STATE_DRAG
                        full_input = not hidden_now and getattr(self.scene, "state", None) == STATE_DRAG
                        self.linux_overlay_backend.pump_frame(self.screen, full_input)
                        error = self.linux_overlay_backend.overlay_error()
                        if error:
                            raise DesktopUnavailable(f"Оверлей Арыга остановился: {error}")
                    else:
                        pygame.display.flip()
                    if first_intro_frame and not hidden_now:
                        if conductor:
                            conductor.presented()
                        # Loading system fonts and presenting the first frame can also be slow.
                        self.clock.tick()
                        intro_presented = True
                    blank = hidden_now
                    ready = os.environ.pop("ARYG_READY", None)
                    if ready:
                        from pathlib import Path
                        Path(ready).touch()
                except DesktopUnavailable:
                    raise
                except Exception:
                    self._count_error(f"кадр #{self.frames}")
                    if self.errors > MAX_ERRORS_PER_SESSION:
                        raise
                    continue

                if getattr(self.scene, "exit_requested", False):
                    self.running = False
        finally:
            try:
                if previous_sigterm is not None:
                    signal.signal(signal.SIGTERM, previous_sigterm)
                if self.scene is not None and not preview:
                    self.scene.save()
            except Exception:
                log_exception("сохранение при выходе")
            finally:
                if close_tray:
                    try:
                        close_tray()
                    except Exception:
                        log_exception("закрытие значка Windows")
                if sensors:
                    sensors.close()
                if updates and updates.work:
                    import shutil
                    shutil.rmtree(updates.work, ignore_errors=True)
                if conductor:
                    conductor.cancel()
                    conductor.store.db.close()
                if self.linux_overlay:
                    self.linux_overlay_backend.close_overlay()
                pygame.quit()

    def _count_error(self, where: str) -> None:
        self.errors += 1
        log_exception(where)


def _start_linux_tray():
    # GTK3 in the tray cannot inherit the GTK4 layer-shell preload.
    env = dict(os.environ)
    env.pop("LD_PRELOAD", None)
    env.pop("GDK_BACKEND", None)
    # A later restart from the tray must not signal an already finished update.
    env.pop("ARYG_READY", None)
    return subprocess.Popen(
        [sys.executable, "-m", "aregagochi", "--tray"],
        cwd=str(config.PROJECT_ROOT), env=env, start_new_session=True,
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


def main(argv: list[str] | None = None) -> None:
    """Собрать Game и запустить. `--window` — обычное окно вместо рабочего стола."""
    _soften_console()
    argv = sys.argv[1:] if argv is None else argv
    if "--check-content" in argv:
        from aregagochi.core.content import issues
        errors = list(issues())
        print("\n".join(errors) if errors else "Тексты и реквизит проверены.")
        if errors:
            raise SystemExit(1)
        return
    if "--hub" in argv:
        from aregagochi.ui.hub import main as hub_main
        hub_main()
        return
    if "--tray" in argv:
        from aregagochi.ui.tray import run as tray_run
        tray_run()
        return
    if "--stop" in argv:
        try:
            StopRequest().send()
        except OSError as exc:
            print(f"Could not send the stop request: {exc}", file=sys.stderr)
            raise SystemExit(1) from None
        print("Stop request sent to all running Aryg instances.")
        return
    import argparse
    from aregagochi.core.visits import NAMES, rehearse_events
    parser = argparse.ArgumentParser(description="Арыг — настольный театр")
    from aregagochi.core.catalog import BY_NUMBER
    def scene_id(value):
        return BY_NUMBER[int(value)].id if value.isdecimal() and int(value) in BY_NUMBER else value
    parser.add_argument("--scene", type=scene_id, choices=NAMES)
    parser.add_argument("--hour", type=int, choices=range(24))
    parser.add_argument("--days", type=int, choices=(1,7,30))
    parser.add_argument("--simulate-day", action="store_true")
    parser.add_argument("--events", nargs="+", choices=("boot","restart","resume","unlock","btop","taskmgr","close-monitor"))
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--list-scenes", action="store_true")
    parser.add_argument("--window", action="store_true")
    parser.add_argument("--desktop", action="store_true")
    args = parser.parse_args(argv)
    if args.list_scenes:
        print(" ".join(NAMES))
        return
    if args.events:
        for event, scene in rehearse_events(args.events, args.hour if args.hour is not None else datetime.now().hour):
            print(event, "→", scene or "отсутствие")
        return
    if args.simulate_day or args.days:
        import json
        from aregagochi.core.tour import simulate_tour
        print(json.dumps(simulate_tour(args.days or 1,args.seed), ensure_ascii=False, indent=2))
        return
    windowed = args.window or bool(args.scene and args.scene not in ("intro", "bsod") and not args.desktop)
    if sys.platform.startswith("linux") and os.getenv("WAYLAND_DISPLAY") and not windowed:
        # GTK layer-shell must interpose libwayland before SDL or GTK loads it.
        # Перезапуск через execve идёт ПЕРВЫМ: иначе лоток успел бы
        # стартовать дважды — до и после подмены окружения.
        from ctypes.util import find_library
        library=find_library("gtk4-layer-shell")
        if library and library not in os.environ.get("LD_PRELOAD","").split():
            env=dict(os.environ,GDK_BACKEND="wayland",LD_PRELOAD=(library+" "+os.environ.get("LD_PRELOAD","")).strip())
            os.execve(sys.executable,[sys.executable,"-m","aregagochi",*argv],env)
    tray = instance = None
    try:
        from aregagochi.core.conductor import Instance
        if not args.scene:
            try:
                instance = Instance()
            except RuntimeError as exc:
                if "Арыг уже запущен" not in str(exc):
                    raise
                from aregagochi.ui.hub import main as hub_main
                hub_main()
                return
            if not windowed and sys.platform.startswith("linux"):
                tray = _start_linux_tray()
        log_info("старт")
        game = Game(windowed=windowed, require_desktop=args.desktop and not windowed)
        game.preview_scene = args.scene
        game.preview_hour = args.hour
        if args.scene:
            from tempfile import TemporaryDirectory
            from pathlib import Path
            with TemporaryDirectory() as rehearsal:
                game.scene.save_dir = Path(rehearsal)
                game.run()
        else:
            game.run()
        log_info("выход")
    except DesktopUnavailable as exc:
        log_info(str(exc))
        show_error(str(exc))
        raise SystemExit(1) from None
    except (KeyboardInterrupt, SystemExit):
        raise
    except BaseException:
        log_exception("фатальная ошибка")
        try:
            where = str(log_path())
        except Exception:
            where = "?"
        show_error(
            "Арыг споткнулся и выключился. Вот что произошло:\n\n"
            + traceback.format_exc()[-1400:]
            + f"\n\nПолный лог: {where}"
        )
    finally:
        # The tray may relaunch us on exit. Release the desktop lock first.
        if instance is not None:
            instance.close()
        if tray and tray.poll() is None:
            tray.terminate()
            try:
                tray.wait(timeout=2)
            except subprocess.TimeoutExpired:
                tray.kill()
                tray.wait()
