"""Иконки рабочего стола Windows через чистый Win32 (никаких pywin32/comtypes).

Рабочий стол — это ListView («SysListView32») внутри Progman/WorkerW. С ним можно
говорить сообщениями LVM_GETITEMCOUNT / LVM_GETITEMPOSITION / LVM_SETITEMPOSITION,
но читать память чужого процесса напрямую нельзя — поэтому выделяем буфер в
том процессе через VirtualAllocEx и читаем ReadProcessMemory.

Правила безопасности:
  * все сообщения — с таймаутом (SendMessageTimeout): если проводник завис,
    Арыг не виснет вместе с ним;
  * любая ошибка Win32 глотается — функции возвращают пустой список / False,
    и Арыг просто живёт без переноса файлов. На Linux модуль ничего не делает.
"""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes
from typing import NamedTuple


class DesktopIcon(NamedTuple):
    index: int
    x: int
    y: int


_is_win = sys.platform == "win32"

if _is_win:
    _user32 = ctypes.windll.user32
    _kernel32 = ctypes.windll.kernel32

    LVM_FIRST = 0x1000
    LVM_GETITEMCOUNT = LVM_FIRST + 4
    LVM_SETITEMPOSITION = LVM_FIRST + 15
    LVM_GETITEMPOSITION = LVM_FIRST + 16
    LVM_ARRANGE = LVM_FIRST + 22
    LVA_SNAPTOGRID = 5
    LVM_GETITEMTEXTW = LVM_FIRST + 115
    LVIF_TEXT = 0x0001

    class LVITEMW(ctypes.Structure):
        """LVITEMW (Win32) — для чтения текста иконки через LVM_GETITEMTEXTW."""
        _fields_ = [
            ("mask", wintypes.UINT),
            ("iItem", ctypes.c_int),
            ("iSubItem", ctypes.c_int),
            ("state", wintypes.UINT),
            ("stateMask", wintypes.UINT),
            ("pszText", ctypes.c_void_p),
            ("cchTextMax", ctypes.c_int),
            ("iImage", ctypes.c_int),
            ("lParam", wintypes.LPARAM),
            ("iIndent", ctypes.c_int),
            ("iGroupId", ctypes.c_int),
            ("cColumns", wintypes.UINT),
            ("puColumns", ctypes.c_void_p),
        ]

    SMTO_ABORTIFHUNG = 0x0002
    SEND_TIMEOUT_MS = 800

    PROCESS_VM_OPERATION = 0x0008
    PROCESS_VM_READ = 0x0010
    PROCESS_VM_WRITE = 0x0020
    PROCESS_QUERY_INFORMATION = 0x0400
    MEM_COMMIT = 0x1000
    MEM_RESERVE = 0x2000
    MEM_RELEASE = 0x8000
    PAGE_READWRITE = 0x04

    class POINT(ctypes.Structure):
        _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

    _user32.FindWindowW.restype = wintypes.HWND
    _user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    _user32.FindWindowExW.restype = wintypes.HWND
    _user32.FindWindowExW.argtypes = [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]
    _user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    # SendMessageTimeout: HWND, Msg, wParam, lParam, flags, timeout, out result
    _user32.SendMessageTimeoutW.restype = wintypes.LPARAM
    _user32.SendMessageTimeoutW.argtypes = [
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
        wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t),
    ]

    _kernel32.OpenProcess.restype = wintypes.HANDLE
    _kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    _kernel32.VirtualAllocEx.restype = ctypes.c_void_p   # возвращает int (адрес) или None
    _kernel32.VirtualAllocEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
    _kernel32.VirtualFreeEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD]
    _kernel32.ReadProcessMemory.argtypes = [
        wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t),
    ]
    _kernel32.WriteProcessMemory.argtypes = [
        wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t),
    ]
    _kernel32.CloseHandle.argtypes = [wintypes.HANDLE]


def _find_desktop_listview() -> int:
    """HWND ListView иконок (Progman → SHELLDLL_DefView → SysListView32)."""
    if not _is_win:
        return 0
    try:
        progman = _user32.FindWindowW("Progman", None)
    except Exception:
        return 0
    if not progman:
        return 0

    defview = _user32.FindWindowExW(progman, None, "SHELLDLL_DefView", None)
    if not defview:
        # Иногда рабочий стол живёт в WorkerW (обои через WorkerW)
        worker = 0
        for _ in range(64):   # без «while True» — на случай странного проводника
            worker = _user32.FindWindowExW(None, worker, "WorkerW", None)
            if not worker:
                break
            defview = _user32.FindWindowExW(worker, None, "SHELLDLL_DefView", None)
            if defview:
                break
    if not defview:
        return 0
    return int(_user32.FindWindowExW(defview, None, "SysListView32", None) or 0)


def _send(hwnd: int, msg: int, wparam: int = 0, lparam: int = 0):
    """SendMessage с таймаутом. None — проводник не ответил (не виснем).

    Возвращается РЕЗУЛЬТАТ сообщения (например, число иконок или длину текста),
    а не признак успеха: раньше здесь терялся `result`, и LVM_GETITEMCOUNT всегда
    отдавал 1 — Арыг видел одну иконку и не мог прочитать её имя.
    """
    result = ctypes.c_size_t()
    ok = _user32.SendMessageTimeoutW(
        hwnd, msg, wparam, lparam, SMTO_ABORTIFHUNG, SEND_TIMEOUT_MS, ctypes.byref(result),
    )
    if not ok:
        return None
    return int(result.value)


def _with_remote_buffer(hwnd: int, size: int):
    """Открыть процесс ListView и выделить в нём буфер. Возвращает (proc, addr:int) или None."""
    pid = wintypes.DWORD()
    _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if not pid.value:
        return None
    access = PROCESS_VM_OPERATION | PROCESS_VM_READ | PROCESS_VM_WRITE | PROCESS_QUERY_INFORMATION
    proc = _kernel32.OpenProcess(access, False, pid.value)
    if not proc:
        return None
    addr = _kernel32.VirtualAllocEx(proc, None, size, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE)
    if not addr:
        _kernel32.CloseHandle(proc)
        return None
    return proc, int(addr)


def _free_remote(proc, addr: int) -> None:
    try:
        _kernel32.VirtualFreeEx(proc, addr, 0, MEM_RELEASE)
    except Exception:
        pass
    try:
        _kernel32.CloseHandle(proc)
    except Exception:
        pass


def is_supported() -> bool:
    try:
        return bool(_find_desktop_listview())
    except Exception:
        return False


def list_icons() -> list[DesktopIcon]:
    """Все иконки рабочего стола с их координатами (или пустой список). Никогда не бросает."""
    try:
        return _list_icons()
    except Exception:
        return []


def _list_icons() -> list[DesktopIcon]:
    hwnd = _find_desktop_listview()
    if not hwnd:
        return []
    count = _send(hwnd, LVM_GETITEMCOUNT)
    if not count or count < 0 or count > 5000:
        return []
    buf = _with_remote_buffer(hwnd, ctypes.sizeof(POINT))
    if not buf:
        return []
    proc, addr = buf
    icons: list[DesktopIcon] = []
    try:
        for i in range(count):
            _send(hwnd, LVM_GETITEMPOSITION, i, addr)
            pt = POINT()
            read = ctypes.c_size_t()
            _kernel32.ReadProcessMemory(proc, addr, ctypes.byref(pt), ctypes.sizeof(pt), ctypes.byref(read))
            icons.append(DesktopIcon(i, int(pt.x), int(pt.y)))
    finally:
        _free_remote(proc, addr)
    return icons


def move_icon(index: int, x: int, y: int) -> bool:
    """Сдвинуть иконку №index в точку (x, y) — координаты клиентские для ListView."""
    try:
        hwnd = _find_desktop_listview()
        if not hwnd:
            return False
        x = max(0, min(int(x), 0xFFFF))
        y = max(0, min(int(y), 0xFFFF))
        lparam = ((y & 0xFFFF) << 16) | (x & 0xFFFF)
        _send(hwnd, LVM_SETITEMPOSITION, int(index), lparam)
        return True
    except Exception:
        return False


def get_icon_name(index: int) -> str | None:
    """Название иконки (без «.lnk»). Читаем текст элемента ListView через удалённый буфер.

    В чужом процессе выделяем LVITEMW + буфер под текст, посылаем LVM_GETITEMTEXTW
    и вычитываем текст. Любая ошибка → None (Арыг тогда скажет «вот эта хрень»)."""
    if not _is_win:
        return None
    try:
        return _get_icon_name(index)
    except Exception:
        return None


def _get_icon_name(index: int) -> str | None:
    hwnd = _find_desktop_listview()
    if not hwnd:
        return None
    pid = wintypes.DWORD()
    _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if not pid.value:
        return None
    access = PROCESS_VM_OPERATION | PROCESS_VM_READ | PROCESS_VM_WRITE | PROCESS_QUERY_INFORMATION
    proc = _kernel32.OpenProcess(access, False, pid.value)
    if not proc:
        return None
    item_size = 256                 # с запасом: проводник читает свой sizeof(LVITEMW)
    text_size = 1024
    item_addr = _kernel32.VirtualAllocEx(proc, None, item_size, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE)
    text_addr = _kernel32.VirtualAllocEx(proc, None, text_size, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE)
    if not item_addr or not text_addr:
        if item_addr:
            _free_remote(proc, int(item_addr))
        else:
            _kernel32.CloseHandle(proc)
        return None
    item_addr, text_addr = int(item_addr), int(text_addr)
    try:
        item = LVITEMW(mask=LVIF_TEXT, iItem=int(index), iSubItem=0, pszText=text_addr, cchTextMax=512)
        written = ctypes.c_size_t()
        _kernel32.WriteProcessMemory(proc, item_addr, ctypes.byref(item), ctypes.sizeof(item), ctypes.byref(written))
        length = _send(hwnd, LVM_GETITEMTEXTW, int(index), item_addr)
        if not length or length <= 0:
            return None
        # ВАЖНО: `length` приходит в СИМВОЛАХ, а не в байтах. Раньше здесь было
        # `length * 2 + 2`, и из-за страховочного `min()` читался почти весь буфер —
        # в имени иконки оказывался мусор из соседней памяти.
        read_bytes = min(text_size, int(length) * 2)
        raw = ctypes.create_string_buffer(read_bytes)
        got = ctypes.c_size_t()
        _kernel32.ReadProcessMemory(proc, text_addr, raw, read_bytes, ctypes.byref(got))
        name = raw.raw[: int(got.value)].decode("utf-16-le", errors="ignore").strip("\x00").strip()
    finally:
        _free_remote(proc, item_addr)
        _free_remote(proc, text_addr)
    if not name:
        return None
    if name.lower().endswith(".lnk"):
        name = name[:-4]
    return name[:80]


def restore_icons() -> bool:
    """Вернуть иконки на автоматические позиции (как «Упорядочить» → по сетке)."""
    try:
        hwnd = _find_desktop_listview()
        if not hwnd:
            return False
        _send(hwnd, LVM_ARRANGE, LVA_SNAPTOGRID, 0)
        return True
    except Exception:
        return False
