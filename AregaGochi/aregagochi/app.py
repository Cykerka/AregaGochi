"""Запуск игры.

Windows: Арыг живёт на рабочем столе — прозрачное окно на весь экран поверх
всех окон, виден только он (цветовой ключ).
Linux: если есть XWayland (DISPLAY + libX11/libXext + numpy) — тот же режим
через ARGB X-окно (aregagochi/platform/linux_x11.py). Нет — обычное окно.
Флаг --window принудительно открывает обычное окно на любой ОС.
Единственный модуль, который владеет pygame-инициализацией.

Защита от «сам закрылся»: игра запускается через pythonw без консоли, поэтому
любая ошибка раньше просто убивала окно. Теперь ошибка в кадре пишется в лог
(%APPDATA%\\AregaGochi\\errors.log), кадр пропускается, игра живёт дальше.
Фатальная ошибка при запуске показывается нативным окном — чтобы её было видно.
"""

from __future__ import annotations

import os
import sys
import traceback
from datetime import datetime

import pygame

from aregagochi import config, platform
from aregagochi.ui.desktop_scene import (
    MENU_AUTOSTART, MENU_BIGGER, MENU_BUTTER, MENU_CLEAN, MENU_EXIT, MENU_FEED, MENU_PANEL,
    MENU_PLAY, MENU_RESET, MENU_SLEEP, MENU_SMALLER, MENU_WIPE, DesktopScene,
)
from aregagochi.ui.main_scene import MainScene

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


class Game:
    """Окно и главный цикл. При выходе сохраняет Арыга."""

    def __init__(self, windowed: bool | None = None, *, require_desktop: bool = False) -> None:
        platform.make_dpi_aware()
        if windowed is None:
            windowed = not platform.DESKTOP_MODE_SUPPORTED
        # Linux-оверлей должен переключить SDL в offscreen ДО pygame.init():
        # эту переменную SDL читает один раз при создании дисплея.
        self.linux_overlay = False
        if not windowed and sys.platform.startswith("linux"):
            try:
                from aregagochi.platform import linux_x11
                self.linux_size = linux_x11.open_overlay()   # бросит OverlayError — не страшно
                self.linux_overlay = True
            except Exception as exc:
                if require_desktop:
                    raise DesktopUnavailable(f"Не удалось открыть Арыга на рабочем столе: {exc}") from exc
                log_exception("X-оверлей не удался, открываюсь обычным окном")
                self.linux_overlay = False
                windowed = True
        if require_desktop and windowed:
            raise DesktopUnavailable("Режим рабочего стола недоступен. На Linux нужен X11 или XWayland.")
        pygame.init()
        self.clock = pygame.time.Clock()
        self.screen = None
        self.scene = None
        self.running = False
        self.frames = 0
        self.errors = 0
        if not windowed:
            try:
                self._open_desktop_overlay()
                return
            except Exception as exc:
                if self.linux_overlay:
                    from aregagochi.platform import linux_x11
                    linux_x11.close_overlay()
                    self.linux_overlay = False
                    if os.environ.get("SDL_VIDEODRIVER") == "offscreen":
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
        os.environ.pop("SDL_VIDEO_WINDOW_POS", None)
        self.screen = pygame.display.set_mode(config.WINDOW_SIZE)
        pygame.display.set_caption("AregaGochi")
        self.scene = MainScene()

    def _open_desktop_overlay(self) -> None:
        """Прозрачный питомец поверх всего экрана.

        Windows: pygame-окно на весь экран + цветовой ключ (чистый чёрный
        прозрачен и для глаза, и для мыши).
        Linux: SDL рисует в offscreen-поверхность, кадр уходит в ARGB X-окно
        (platform/linux_x11.py), а события мыши приходят из X11.
        """
        if self.linux_overlay:
            from aregagochi.platform import linux_x11
            width, height = self.linux_size
            self.screen = pygame.display.set_mode((width, height))
            pygame.display.set_caption("AregaGochi")
            self.scene = DesktopScene(exit_cb=self.stop, menu_cb=self._show_menu,
                                      platform_api=platform)
            # pygame.mouse на offscreen не работает: подменяем на X11-источник
            self.scene._mouse_pos = linux_x11.pointer_pos
            self.scene._mouse_pressed = linux_x11.buttons_pressed
            return
        os.environ.pop("SDL_VIDEO_WINDOW_POS", None)
        width, height = pygame.display.get_desktop_sizes()[0]
        self.screen = pygame.display.set_mode((width, height), pygame.NOFRAME)
        pygame.display.set_caption("AregaGochi")
        platform.apply_desktop_window(always_on_top=True)
        self.scene = DesktopScene(exit_cb=self.stop, menu_cb=self._show_menu, platform_api=platform)

    # --- Меню (правый клик) ----------------------------------------------------

    def _show_menu(self, pos) -> None:
        items = [
            ("Покормить", MENU_FEED),
            ("Поиграть", MENU_PLAY),
            ("Уложить спать / разбудить", MENU_SLEEP),
            ("Убрать какашки", MENU_CLEAN),
            ("Вытереть слюну", MENU_WIPE),
            ("Достать масло", MENU_BUTTER),
            None,
            ("Панель кнопок: закрепить / отпустить", MENU_PANEL),
            None,
            ("Арыг больше  (+)", MENU_BIGGER),
            ("Арыг меньше  (−)", MENU_SMALLER),
            None,
            ("Новый Арыг", MENU_RESET),
            ("Запускать с Windows", MENU_AUTOSTART),
            None,
            ("Выход", MENU_EXIT),
        ]
        try:
            checked = (MENU_AUTOSTART,) if platform.is_autostart() else ()
        except Exception:
            checked = ()
        try:
            cmd = platform.show_menu(items, int(pos[0]), int(pos[1]), checked=checked)
        except Exception:
            log_exception("меню правого клика")
            return
        if cmd is not None:
            self.scene.on_menu(cmd)

    # --- Цикл ------------------------------------------------------------------

    def stop(self) -> None:
        self.running = False

    def run(self) -> None:
        self.running = True
        try:
            while self.running:
                dt = self.clock.tick(config.FPS) / 1000.0
                self.frames += 1

                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        self.running = False
                        break
                    if (isinstance(self.scene, MainScene) and event.type == pygame.KEYDOWN
                            and event.key == pygame.K_ESCAPE):
                        self.running = False
                        break
                    try:
                        self.scene.handle_event(event)
                    except Exception:
                        self._count_error("событие")

                if not self.running:
                    break

                # Один плохой кадр не должен убить Арыга: лог — и дальше
                try:
                    self.scene.update(dt)
                    self.scene.draw(self.screen)
                    if self.linux_overlay:
                        from aregagochi.platform import linux_x11
                        linux_x11.pump_frame(self.screen)      # кадр → X-окно + события мыши
                        error = linux_x11.overlay_error()
                        if error:
                            raise DesktopUnavailable(f"Оверлей Арыга остановился: {error}")
                    else:
                        pygame.display.flip()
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
                self.scene.save()
            except Exception:
                log_exception("сохранение при выходе")
            finally:
                if self.linux_overlay:
                    from aregagochi.platform import linux_x11
                    linux_x11.close_overlay()
                pygame.quit()

    def _count_error(self, where: str) -> None:
        self.errors += 1
        log_exception(where)


def main(argv: list[str] | None = None) -> None:
    """Собрать Game и запустить. `--window` — обычное окно вместо рабочего стола."""
    argv = sys.argv[1:] if argv is None else argv
    windowed = "--window" in argv
    try:
        log_info("старт")
        Game(windowed=windowed, require_desktop="--desktop" in argv and not windowed).run()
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
