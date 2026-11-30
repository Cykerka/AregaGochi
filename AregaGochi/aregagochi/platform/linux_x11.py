"""Linux: питомец поверх рабочего стола — через X11 (XWayland) с честной прозрачностью.

Как это устроено (аналог Win32-цветового ключа из platform/windows.py):

  1. Открываем X-дисплей (под Hyprland/GNOME/KDE это XWayland — он включён почти
     всегда) и создаём СВОЁ окно с ARGB-визуалом (32 бита, TrueColor): 8 бит альфы.
     override_redirect=True — окно без рамки, не появляется в панели задач,
     не забирает фокус (точный аналог WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE).
  2. pygame рендерит кадр в offscreen-поверхность (SDL_VIDEODRIVER=offscreen —
     настоящего SDL-окна нет, игра рисует в память). ВАЖНО: open_overlay()
     вызывается ДО pygame.init(), чтобы SDL успел прочитать переменную.
  3. Каждый кадр: чисто чёрные пиксели (0,0,0) получают альфу 0, остальные — 255
     (то же правило, что у цветового ключа на Windows). Полученный BGRA кладём
     в X-окно через XPutImage — композитор (Hyprland и др.) сам смешивает альфу,
     поэтому прозрачность ЧЕСТНАЯ: сквозь неё видно рабочий стол.
  4. Прозрачные места не перехватывают мышь: каждый кадр строим 1-битную маску
     из альфы и применяем как INPUT-форму (XShape из libXext) — клики проходят
     насквозь, как на Windows через цветовой ключ.
  5. События мыши X отдаёт сам: нажатия читаем из очереди X, положение курсора —
     через XQueryPointer, и превращаем всё это в обычные pygame-события.
     pygame.mouse.get_pos/get_pressed на offscreen-драйвере не работают, поэтому
     app.py подменяет их у сцены на pointer_pos()/buttons_pressed() из этого
     модуля — вся игровая логика (drag&drop, броски, панель) не меняется.

Что НЕ работает иначе, чем на Windows (честно):
  * нативного правого меню нет — show_menu() молча возвращает None
    (панель кнопок покрывает всё то же меню, включая «Выход»);
  * «поверх всего»: поверх других X11/XWayland-окон питомец точно сверху,
    а поверх нативных Wayland-окон — как решит композитор (на Hyprland — сверху);
  * без запущенного композитора (голый X11) альфу никто не смешает — будет
    чёрный фон; на обычных десктопах композитор всегда есть;
  * если XWayland/libX11 недоступны — available() вернёт False и игра честно
    откроется обычным окном (основной режим Linux, см. README).

Гарантия живучести: X-ошибки не убивают процесс молча — обработчик ставит флаг,
app.py видит его через overlay_broken(), сохраняет Арыга и закрывается.
"""

from __future__ import annotations

import ctypes
import os
import sys
from ctypes import (
    Structure,
    byref,
    c_bool,
    c_char_p,
    c_int,
    c_long,
    c_ubyte,
    c_uint,
    c_ulong,
    c_void_p,
    create_string_buffer,
)
from pathlib import Path

# Этот модуль импортируется ТОЛЬКО когда оверлей реально доступен
# (см. platform/__init__.py): что умеет текущая машина — решает available().
DESKTOP_MODE_SUPPORTED = True

# --- Константы X11 ------------------------------------------------------------

TRUE_COLOR = 4
INPUT_OUTPUT = 1
Z_PIXMAP = 2

CW_BACK_PIXEL = 1 << 1
CW_EVENT_MASK = 1 << 10
CW_OVERRIDE_REDIRECT = 1 << 12

BUTTON_PRESS_MASK = 1 << 2
BUTTON_RELEASE_MASK = 1 << 3

BUTTON_PRESS = 4
BUTTON_RELEASE = 5

SHAPE_INPUT = 1
SHAPE_SET = 0

BUTTON1_MASK = 1 << 8
BUTTON2_MASK = 1 << 9
BUTTON3_MASK = 1 << 10

AUTOSTART_NAME = "aryg.desktop"


class XVisualInfo(Structure):
    _fields_ = [
        ("visual", c_void_p), ("visualid", c_ulong), ("screen", c_int),
        ("depth", c_int), ("class_", c_int), ("red_mask", c_ulong),
        ("green_mask", c_ulong), ("blue_mask", c_ulong),
        ("colormap_size", c_int), ("bits_per_rgb", c_int),
    ]


class XSetWindowAttributes(Structure):
    _fields_ = [
        ("background_pixmap", c_ulong), ("background_pixel", c_ulong),
        ("border_pixmap", c_ulong), ("border_pixel", c_ulong),
        ("bit_gravity", c_int), ("win_gravity", c_int),
        ("backing_store", c_int), ("backing_planes", c_ulong), ("backing_pixel", c_ulong),
        ("save_under", c_bool), ("event_mask", c_long), ("do_not_propagate_mask", c_long),
        ("override_redirect", c_bool), ("colormap", c_ulong), ("cursor", c_ulong),
    ]


class XPointerEvent(Structure):
    """XButtonEvent / XMotionEvent — раскладка полей одинаковая до button."""

    _fields_ = [
        ("type", c_int), ("serial", c_ulong), ("send_event", c_bool),
        ("display", c_void_p), ("window", c_ulong), ("root", c_ulong),
        ("subwindow", c_ulong), ("time", c_ulong),
        ("x", c_int), ("y", c_int), ("x_root", c_int), ("y_root", c_int),
        ("state", c_uint), ("button", c_uint), ("same_screen", c_bool),
    ]


class XEvent(Structure):
    """Союз XEvent: 192 байта на 64-битных системах — стандартный размер."""

    _fields_ = [("pad", c_ubyte * 192)]


# --- Состояние модуля ----------------------------------------------------------

_x11 = None            # ctypes-обёртка libX11
_xext = None           # ctypes-обёртка libXext
_dpy = None            # Display*
_win = None            # наше ARGB-окно
_gc = None             # Graphics Context
_visual = None         # указатель на Visual
_screen_w = 0
_screen_h = 0
_buffer = None         # ctypes-буфер кадра: жив, пока его читает XPutImage
_mask_bits = None      # буфер 1-битной маски: жив, пока его читает XCreateBitmapFromData
_error_flag = False    # X-сервер сказал, что мы сломаны — пора сохраняться и выходить
_buttons = {1: False, 2: False, 3: False}
_last_pos = None
_last_state = 0


class OverlayError(RuntimeError):
    """X-оверлей недоступен: app.py откатится на обычное окно."""


def _load_libs():
    """Найти libX11/libXext. Возвращает (x11, xext) или бросает OverlayError."""
    x11 = xext = None
    for name in ("libX11.so.6", "libX11.so"):
        try:
            x11 = ctypes.CDLL(name)
            break
        except OSError:
            continue
    for name in ("libXext.so.6", "libXext.so"):
        try:
            xext = ctypes.CDLL(name)
            break
        except OSError:
            continue
    if x11 is None or xext is None:
        raise OverlayError("libX11/libXext не найдены — установлен ли XWayland?")
    return x11, xext


def _setup_signatures(x11, xext) -> None:
    """Точные типы аргументов: без них ctypes режет 64-битные указатели."""
    x11.XOpenDisplay.argtypes = [c_char_p]
    x11.XOpenDisplay.restype = c_void_p
    x11.XCloseDisplay.argtypes = [c_void_p]
    x11.XDefaultScreen.argtypes = [c_void_p]
    x11.XDefaultScreen.restype = c_int
    x11.XRootWindow.argtypes = [c_void_p, c_int]
    x11.XRootWindow.restype = c_ulong
    x11.XGetGeometry.argtypes = [c_void_p, c_ulong, ctypes.POINTER(c_ulong),
                                 ctypes.POINTER(c_int), ctypes.POINTER(c_int),
                                 ctypes.POINTER(c_uint), ctypes.POINTER(c_uint),
                                 ctypes.POINTER(c_uint), ctypes.POINTER(c_uint)]
    x11.XGetGeometry.restype = c_int
    x11.XMatchVisualInfo.argtypes = [c_void_p, c_int, c_int, c_int, ctypes.POINTER(XVisualInfo)]
    x11.XMatchVisualInfo.restype = c_int
    x11.XCreateWindow.argtypes = [c_void_p, c_ulong, c_int, c_int, c_uint, c_uint,
                                  c_int, c_int, c_uint, c_void_p, c_ulong,
                                  ctypes.POINTER(XSetWindowAttributes)]
    x11.XCreateWindow.restype = c_ulong
    x11.XMapWindow.argtypes = [c_void_p, c_ulong]
    x11.XFlush.argtypes = [c_void_p]
    x11.XSync.argtypes = [c_void_p, c_bool]
    x11.XSelectInput.argtypes = [c_void_p, c_ulong, c_long]
    x11.XCreateGC.argtypes = [c_void_p, c_ulong, c_ulong, c_void_p]
    x11.XCreateGC.restype = c_void_p
    x11.XFreeGC.argtypes = [c_void_p, c_void_p]
    x11.XFreePixmap.argtypes = [c_void_p, c_ulong]
    x11.XCreateImage.argtypes = [c_void_p, c_void_p, c_uint, c_int, c_int,
                                 c_void_p, c_uint, c_uint, c_int, c_int]
    x11.XCreateImage.restype = c_void_p
    x11.XPutImage.argtypes = [c_void_p, c_ulong, c_void_p, c_void_p,
                              c_int, c_int, c_int, c_int, c_uint, c_uint]
    x11.XFree.argtypes = [c_void_p]
    x11.XPending.argtypes = [c_void_p]
    x11.XPending.restype = c_int
    x11.XNextEvent.argtypes = [c_void_p, ctypes.POINTER(XEvent)]
    x11.XQueryPointer.argtypes = [c_void_p, c_ulong, ctypes.POINTER(c_ulong),
                                  ctypes.POINTER(c_ulong), ctypes.POINTER(c_int),
                                  ctypes.POINTER(c_int), ctypes.POINTER(c_int),
                                  ctypes.POINTER(c_int), ctypes.POINTER(c_int)]
    x11.XQueryPointer.restype = c_bool
    x11.XCreateBitmapFromData.argtypes = [c_void_p, c_ulong, c_void_p, c_uint, c_uint]
    x11.XCreateBitmapFromData.restype = c_ulong
    x11.XCreateRegion.restype = c_void_p
    x11.XSetErrorHandler.argtypes = [c_void_p]
    x11.XSetErrorHandler.restype = c_void_p
    x11.XSetIOErrorHandler.argtypes = [c_void_p]
    x11.XSetIOErrorHandler.restype = c_void_p

    xext.XShapeCombineMask.argtypes = [c_void_p, c_ulong, c_int, c_int, c_int, c_ulong, c_int]
    xext.XShapeCombineRegion.argtypes = [c_void_p, c_ulong, c_int, c_int, c_int, c_void_p, c_int]


def _on_x_error(*_args) -> int:
    """XLib вызвала обработчик ошибки: помечаемся и говорим «обработано».

    Возвращаем 0 — иначе XLib добьёт процесс (exit по XIOError).
    """
    global _error_flag
    _error_flag = True
    return 0


def available() -> bool:
    """Дешёвая проверка до открытия дисплея: DISPLAY + numpy + libX11/libXext.

    Проверить X-сервер по-настоящему может только open_overlay(); если он
    упадёт, app.py откатится на оконный режим сам.
    """
    if not sys.platform.startswith("linux"):
        return False
    if not os.environ.get("DISPLAY"):
        return False
    try:
        import numpy  # noqa: F401 — конвертер кадров без numpy невозможен
    except ImportError:
        return False
    try:
        _load_libs()
    except OverlayError:
        return False
    return True


def open_overlay() -> tuple[int, int]:
    """Открыть X-дисплей и создать прозрачное окно на весь экран.

    Переключает SDL_VIDEODRIVER в offscreen — вызывать ДО pygame.init().
    Возвращает (ширина, высота) для pygame.display.set_mode().
    Бросает OverlayError — вызывающий (app.py) откатится на оконный режим.
    """
    global _x11, _xext, _dpy, _win, _gc, _visual, _screen_w, _screen_h

    import numpy  # noqa: F401 — проверяем до того, как игра начнёт рисовать

    _x11, _xext = _load_libs()
    _setup_signatures(_x11, _xext)

    # X-ошибки не должны молча убивать процесс: ставим свои обработчики.
    # Ссылки держим в globals, чтобы GC не съел callback.
    handler = ctypes.CFUNCTYPE(c_int, c_void_p, c_void_p)(_on_x_error)
    globals()["_x_error_cb"] = handler
    _x11.XSetErrorHandler(ctypes.cast(handler, c_void_p))
    io_handler = ctypes.CFUNCTYPE(c_int, c_void_p)(_on_x_error)
    globals()["_x_io_error_cb"] = io_handler
    _x11.XSetIOErrorHandler(ctypes.cast(io_handler, c_void_p))

    _dpy = _x11.XOpenDisplay(None)
    if not _dpy:
        raise OverlayError("XOpenDisplay(None) вернул NULL — DISPLAY не работает")

    screen = _x11.XDefaultScreen(_dpy)
    root = _x11.XRootWindow(_dpy, screen)
    root_ret = c_ulong()
    x_pos, y_pos = c_int(), c_int()
    width, height = c_uint(), c_uint()
    bw, depth = c_uint(), c_uint()
    if not _x11.XGetGeometry(_dpy, root, byref(root_ret), byref(x_pos), byref(y_pos),
                             byref(width), byref(height), byref(bw), byref(depth)):
        raise OverlayError("XGetGeometry(root) не удался")
    _screen_w, _screen_h = int(width.value), int(height.value)
    if _screen_w <= 0 or _screen_h <= 0:
        raise OverlayError(f"странный размер экрана: {_screen_w}x{_screen_h}")

    vinfo = XVisualInfo()
    if not _x11.XMatchVisualInfo(_dpy, screen, 32, TRUE_COLOR, byref(vinfo)):
        raise OverlayError("нет ARGB TrueColor-визуала (depth 32) — без композитора?")

    attrs = XSetWindowAttributes()
    attrs.background_pixel = 0
    attrs.event_mask = BUTTON_PRESS_MASK | BUTTON_RELEASE_MASK
    attrs.override_redirect = True
    _win = _x11.XCreateWindow(
        _dpy, root, 0, 0, _screen_w, _screen_h, 0,
        vinfo.depth, INPUT_OUTPUT, c_void_p(vinfo.visual),
        CW_BACK_PIXEL | CW_EVENT_MASK | CW_OVERRIDE_REDIRECT, byref(attrs),
    )
    if not _win:
        raise OverlayError("XCreateWindow не создал окно")
    _visual = c_void_p(vinfo.visual)

    # пока окно пустое — пропускаем весь ввод насквозь (пустая input-форма)
    region = _x11.XCreateRegion()
    if region:
        _xext.XShapeCombineRegion(_dpy, _win, SHAPE_INPUT, 0, 0, region, SHAPE_SET)

    _x11.XSelectInput(_dpy, _win, attrs.event_mask)
    _x11.XMapWindow(_dpy, _win)
    _gc = _x11.XCreateGC(_dpy, _win, 0, None)
    _x11.XFlush(_dpy)

    # SDL рисуем в память: настоящего SDL-окна нет, кадр уходит в X-окно.
    # Эту переменную SDL читает при pygame.display.init() — поэтому open_overlay()
    # обязан вызваться ДО pygame.init().
    os.environ["SDL_VIDEODRIVER"] = "offscreen"
    return _screen_w, _screen_h


def overlay_size() -> tuple[int, int]:
    """Размер экрана, на котором открыто X-окно."""
    return _screen_w, _screen_h


def apply_desktop_window(colorkey=(0, 0, 0), always_on_top: bool = True) -> None:
    """Совместимость с API платформы Windows: окно уже создано в open_overlay()."""
    return None


def make_dpi_aware() -> None:
    """На Linux координаты X и так логические — ничего делать не нужно."""
    return None


def get_work_area() -> tuple[int, int, int, int]:
    """Весь экран: питомец гуляет по нижней кромке (панель — поверх, как на Windows)."""
    return 0, 0, _screen_w, _screen_h


def get_window_pos() -> tuple[int, int]:
    return 0, 0


def set_always_on_top(enabled: bool) -> None:
    """override_redirect-окно вне менеджера окон — порядок слоёв фиксирован."""
    return None


def show_menu(items, x: int, y: int, checked=()) -> int | None:
    """Нативного меню нет: панель кнопок покрывает те же действия. Возвращаем None."""
    return None


# --- Автозагрузка (XDG autostart) ------------------------------------------------


def _autostart_path() -> Path:
    config_home = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(config_home) / "autostart" / AUTOSTART_NAME


def is_autostart() -> bool:
    return _autostart_path().is_file()


def set_autostart(enabled: bool, target) -> bool:
    path = _autostart_path()
    if not enabled:
        try:
            path.unlink()
        except OSError:
            pass
        return not path.exists()
    target = str(target or (Path(__file__).resolve().parents[2] / "scripts" / "run_linux.sh"))
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        project_dir = Path(target).resolve().parent.parent
        path.write_text(
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=AregaGochi\n"
            "Comment=Арыг на рабочем столе\n"
            f"Exec=/bin/sh -c 'cd \"{project_dir}\" && ./scripts/run_linux.sh'\n"
            "Terminal=false\n"
            "X-GNOME-Autostart-enabled=true\n",
            encoding="utf-8",
        )
    except OSError:
        return False
    return path.is_file()


def toggle_autostart(target=None) -> bool:
    if is_autostart():
        return set_autostart(False, None)
    return set_autostart(True, target)


# --- Кадр: конвертация и отправка ----------------------------------------------

def frame_to_bgra(surface) -> bytes:
    """Кадр pygame → BGRA, где альфа 0 у чисто чёрных пикселей (цветовой ключ).

    Отдельная функция, чтобы покрывать тестом без X-сервера.
    """
    import numpy as np
    import pygame.surfarray as surfarray

    rgb = surfarray.array3d(surface)              # (w, h, 3), копия — не вид
    frame = rgb.transpose(1, 0, 2)                # (h, w, 3)
    alpha = np.where(frame.any(axis=2), np.uint8(255), np.uint8(0))
    bgra = np.empty(frame.shape[:2] + (4,), dtype=np.uint8)
    bgra[:, :, 0] = frame[:, :, 2]                # B
    bgra[:, :, 1] = frame[:, :, 1]                # G
    bgra[:, :, 2] = frame[:, :, 0]                # R
    bgra[:, :, 3] = alpha
    return bgra.tobytes()


def mask_bytes(alpha: bytes, width: int, height: int, stride: int | None = None) -> bytes:
    """Альфа (h×w байт 0/255) → биты 1-битной битмапы X.

    Биты младшим вперёд (LSBFirst): бит (y, x) живёт в байте
    stride * y + x // 8 на позиции x % 8. Каждая строка выровнена по stride
    байтам (по умолчанию — до кратности 4, как ожидает сервер).
    Тоже отдельная функция для теста.
    """
    import numpy as np

    if stride is None:
        stride = ((width + 7) // 8 + 3) & ~3
    arr = (np.frombuffer(alpha, dtype=np.uint8).reshape(height, width) > 127)
    bits = np.zeros((height, stride * 8), dtype=np.uint8)
    bits[:, :width] = arr
    return np.packbits(bits, axis=1, bitorder="little").tobytes()


def pump_frame(surface) -> None:
    """Отправить кадр в X-окно, обновить input-форму и передать мышь в pygame.

    Вызывается из игрового цикла (app.py) вместо pygame.display.flip().
    """
    global _buffer, _mask_bits, _last_pos, _last_state

    if _dpy is None or _error_flag or _win is None:
        return

    import pygame

    # 1) накопленные нажатия из очереди X → pygame-события
    _drain_events(pygame)

    # 2) положение курсора → MOUSEMOTION (сэмплов 30 Гц хватает для броска)
    pos, state = _query_pointer()
    _last_state = state
    if pos is not None and pos != _last_pos:
        _last_pos = pos
        buttons = (bool(state & BUTTON1_MASK), bool(state & BUTTON2_MASK), bool(state & BUTTON3_MASK))
        try:
            pygame.event.post(pygame.event.Event(pygame.MOUSEMOTION, pos=pos, buttons=buttons))
        except pygame.error:
            pass

    # 3) кадр → BGRA → X-окно
    data = frame_to_bgra(surface)
    _buffer = create_string_buffer(data)
    img = _x11.XCreateImage(
        _dpy, _visual, 32, Z_PIXMAP, 0,
        ctypes.cast(_buffer, c_void_p), _screen_w, _screen_h, 32, _screen_w * 4,
    )
    if not img:
        return
    _x11.XPutImage(_dpy, _win, _gc, img, 0, 0, 0, 0, _screen_w, _screen_h)
    _x11.XFree(img)

    # 4) input-форма из альфы: прозрачное не ловит мышь
    width, height = surface.get_size()
    bits = mask_bytes(data[3::4], width, height)
    _mask_bits = create_string_buffer(bits)
    pixmap = _x11.XCreateBitmapFromData(_dpy, _win, ctypes.cast(_mask_bits, c_void_p), width, height)
    if pixmap:
        _xext.XShapeCombineMask(_dpy, _win, SHAPE_INPUT, 0, 0, pixmap, SHAPE_SET)
        _x11.XFreePixmap(_dpy, pixmap)

    _x11.XFlush(_dpy)


def _drain_events(pygame) -> None:
    """XButtonPress/Release → pygame MOUSEBUTTONDOWN/UP (4/5 — колесо, мимо кнопок)."""
    while _x11.XPending(_dpy):
        ev = XEvent()
        _x11.XNextEvent(_dpy, byref(ev))
        pe = ctypes.cast(ctypes.pointer(ev), ctypes.POINTER(XPointerEvent)).contents
        pos = (int(pe.x), int(pe.y))
        button = int(pe.button)
        if pe.type == BUTTON_PRESS and button in (1, 2, 3):
            _buttons[button] = True
            _post(pygame, pygame.MOUSEBUTTONDOWN, pos, button)
        elif pe.type == BUTTON_RELEASE and button in (1, 2, 3):
            _buttons[button] = False
            _post(pygame, pygame.MOUSEBUTTONUP, pos, button)


def _post(pygame, kind, pos, button) -> None:
    try:
        pygame.event.post(pygame.event.Event(kind, pos=pos, button=button))
    except pygame.error:
        pass


def _query_pointer():
    """Текущий курсор в координатах окна + маска кнопок. (None, 0) — курсор вне экрана."""
    if _dpy is None or _win is None:
        return None, 0
    root = child = c_ulong()
    rx, ry, wx, wy = c_int(), c_int(), c_int(), c_int()
    state = c_int()
    same = _x11.XQueryPointer(_dpy, _win, byref(root), byref(child),
                              byref(rx), byref(ry), byref(wx), byref(wy), byref(state))
    if not same:
        return None, 0
    return (int(wx.value), int(wy.value)), int(state.value)


def pointer_pos() -> tuple[int, int]:
    """Замена pygame.mouse.get_pos() для offscreen-драйвера."""
    pos, _state = _query_pointer()
    return pos if pos is not None else (0, 0)


def buttons_pressed() -> tuple[bool, bool, bool]:
    """Замена pygame.mouse.get_pressed() для offscreen-драйвера."""
    _pos, state = _query_pointer()
    return (bool(state & BUTTON1_MASK), bool(state & BUTTON2_MASK), bool(state & BUTTON3_MASK))


def overlay_broken() -> bool:
    """True — X-сервер объявил ошибку/отвал: пора сохраняться и закрываться."""
    return _error_flag
