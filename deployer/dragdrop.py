"""§33 B01: приём файлов из Проводника, когда окно программы запущено от администратора.

Windows (UIPI) не пропускает `WM_DROPFILES` от обычного Проводника к окну с повышенными
правами. Обход — три шага:

1. `ChangeWindowMessageFilterEx(hwnd, WM_DROPFILES / WM_COPYDATA / 0x0049, MSGFLT_ALLOW)` —
   разрешить эти сообщения от непривилегированных процессов;
2. `RevokeDragDrop(hwnd)` — снять OLE-цель перетаскивания (её мог занять Qt);
3. `DragAcceptFiles(hwnd, True)` — зарегистрировать окно получателем `WM_DROPFILES`.

Дальше окно получает `WM_DROPFILES` (wParam — HDROP), пути читаются `DragQueryFileW` +
`DragFinish`. Всё это — ctypes, без Qt; `main.pyw` вызывает `enable_drag_and_drop` после
создания окна и разбирает сообщения в `nativeEvent`.

`api=` подменяет WinAPI в headless-тестах (класс с теми же именами методов).
"""
from __future__ import annotations

import ctypes
import os
from dataclasses import dataclass, field
from typing import Any, List, Optional, Tuple

# Сообщения оболочки Windows
WM_DROPFILES = 0x0233
WM_COPYDATA = 0x004A
WM_COPYGLOBALDATA = 0x0049          # недокументированное имя, но нужно для обхода UIPI
#: Сообщения, которые разрешаем от обычных (не elevated) процессов
UIPI_MESSAGES: Tuple[int, ...] = (WM_DROPFILES, WM_COPYDATA, WM_COPYGLOBALDATA)
MSGFLT_ALLOW = 1
#: «индекс» в DragQueryFileW, который возвращает число файлов в HDROP
HDROP_FILE_COUNT = 0xFFFFFFFF
#: DRAGDROP_E_NOTREGISTERED (0x80040100) в знаковом виде — «цель ещё не зарегистрирована»
DRAGDROP_E_NOTREGISTERED = 0x80040100 - 0x100000000


class NativeMessage(ctypes.Structure):
    """WinAPI `MSG`: окно, сообщение, wParam, lParam (и хвост структуры)."""

    _fields_ = [("hwnd", ctypes.c_void_p),
                ("message", ctypes.c_uint),
                ("wParam", ctypes.c_void_p),
                ("lParam", ctypes.c_void_p),
                ("time", ctypes.c_uint),
                ("pt_x", ctypes.c_long),
                ("pt_y", ctypes.c_long),
                ("lPrivate", ctypes.c_uint)]


class WinApi:
    """WinAPI-вызовы через ctypes. Методы возвращают bool/число, исключений не бросают."""

    @staticmethod
    def change_window_message_filter_ex(hwnd: Any, message: int,
                                        action: int = MSGFLT_ALLOW) -> bool:
        """Разрешить `message` от непривилегированных процессов (обход UIPI)."""
        try:
            func = ctypes.windll.user32.ChangeWindowMessageFilterEx
            func.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p]
            func.restype = ctypes.c_bool
            return bool(func(ctypes.c_void_p(int(hwnd)), int(message), int(action), None))
        except (AttributeError, OSError, TypeError, ValueError):
            return False

    @staticmethod
    def drag_accept_files(hwnd: Any, accept: bool = True) -> bool:
        """`DragAcceptFiles(hwnd, accept)` — окно принимает `WM_DROPFILES`."""
        try:
            func = ctypes.windll.shell32.DragAcceptFiles
            func.argtypes = [ctypes.c_void_p, ctypes.c_bool]
            func.restype = None
            func(ctypes.c_void_p(int(hwnd)), bool(accept))
            return True
        except (AttributeError, OSError, TypeError, ValueError):
            return False

    @staticmethod
    def revoke_drag_drop(hwnd: Any) -> bool:
        """`RevokeDragDrop(hwnd)` — снять OLE-цель перетаскивания (не зарегистрирована — тоже ок)."""
        try:
            func = ctypes.windll.ole32.RevokeDragDrop
            func.argtypes = [ctypes.c_void_p]
            func.restype = ctypes.c_int32
            result = int(func(ctypes.c_void_p(int(hwnd))))
            return result in (0, DRAGDROP_E_NOTREGISTERED)
        except (AttributeError, OSError, TypeError, ValueError):
            return False

    @staticmethod
    def drag_query_file_w(hdrop: Any, index: int, buffer: Any = None, size: int = 0) -> int:
        """`DragQueryFileW`: число файлов (index = 0xFFFFFFFF) или длина/имя файла."""
        try:
            func = ctypes.windll.shell32.DragQueryFileW
            func.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint]
            func.restype = ctypes.c_uint
            return int(func(ctypes.c_void_p(int(hdrop)), int(index), buffer, int(size)))
        except (AttributeError, OSError, TypeError, ValueError):
            return 0

    @staticmethod
    def drag_finish(hdrop: Any) -> None:
        """`DragFinish(hdrop)` — освободить список файлов."""
        try:
            func = ctypes.windll.shell32.DragFinish
            func.argtypes = [ctypes.c_void_p]
            func.restype = None
            func(ctypes.c_void_p(int(hdrop)))
        except (AttributeError, OSError, TypeError, ValueError):
            return None


@dataclass
class DragDropSetup:
    """Итог включения приёма файлов из Проводника (§33 B01)."""

    hwnd: int = 0
    message_filter: List[Tuple[int, bool]] = field(default_factory=list)
    revoked: bool = False
    accepted: bool = False
    error: str = ""

    @property
    def ok(self) -> bool:
        """Приём включён: `WM_DROPFILES` разрешён и `DragAcceptFiles` прошёл."""
        allowed = any(message == WM_DROPFILES and done
                      for message, done in self.message_filter)
        return bool(self.hwnd and self.accepted and allowed)

    def log_lines(self) -> List[str]:
        """Короткие строки для «Журнала»."""
        lines = [f"🔧 Drag-and-drop (hwnd {self.hwnd}): "
                 f"WM_DROPFILES={'да' if self.accepted else 'нет'}, "
                 f"фильтр UIPI={'да' if any(ok for _m, ok in self.message_filter) else 'нет'}, "
                 f"RevokeDragDrop={'да' if self.revoked else 'нет'}"]
        if self.error:
            lines.append("⚠️ Drag-and-drop из Проводника: " + self.error)
        return lines


def enable_drag_and_drop(hwnd: Any, api: Any = None) -> DragDropSetup:
    """§33 B01: разрешить окну принимать файлы из Проводника (обход UIPI).

    Вызывать после создания окна (`hwnd` — `int(window.winId())`). Ошибки WinAPI не
    бросают исключений: итог — `DragDropSetup` (`ok`, `error`, `log_lines()`).
    """
    result = DragDropSetup()
    try:
        result.hwnd = int(hwnd or 0)
    except (TypeError, ValueError):
        result.hwnd = 0
    if os.name != "nt":
        result.error = "не Windows — обход UIPI не нужен"
        return result
    if not result.hwnd:
        result.error = "окно ещё не создано (hwnd = 0)"
        return result
    backend = api or WinApi
    try:
        for message in UIPI_MESSAGES:
            allowed = bool(backend.change_window_message_filter_ex(
                result.hwnd, message, MSGFLT_ALLOW))
            result.message_filter.append((message, allowed))
        result.revoked = bool(backend.revoke_drag_drop(result.hwnd))
        result.accepted = bool(backend.drag_accept_files(result.hwnd, True))
    except Exception as error:              # WinAPI не должен ронять окно
        result.error = str(error)
        return result
    if not result.ok and not result.error:
        result.error = "WM_DROPFILES не разрешён или DragAcceptFiles не сработал"
    return result


def read_dropped_files(hdrop: Any, api: Any = None) -> List[str]:
    """§33 B01: пути из HDROP (`DragQueryFileW` + `DragFinish`)."""
    backend = api or WinApi
    files: List[str] = []
    if not hdrop:
        return files
    try:
        count = int(backend.drag_query_file_w(hdrop, HDROP_FILE_COUNT, None, 0))
    except Exception:
        return files
    for index in range(max(count, 0)):
        try:
            length = int(backend.drag_query_file_w(hdrop, index, None, 0))
        except Exception:
            continue
        if length <= 0:
            continue
        buffer = ctypes.create_unicode_buffer(length + 1)
        try:
            backend.drag_query_file_w(hdrop, index, buffer, length + 1)
        except Exception:
            continue
        if buffer.value:
            files.append(buffer.value)
    try:
        backend.drag_finish(hdrop)
    except Exception:
        pass
    return files


def _pointer_int(value: Any) -> Optional[int]:
    """Указатель из `nativeEvent` (int, voidptr, обёртка) → int."""
    try:
        return int(value)
    except (TypeError, ValueError):
        pass
    for attr in ("toInt", "to_int", "value"):
        member = getattr(value, attr, None)
        try:
            if callable(member):
                return int(member())
            if member is not None:
                return int(member)
        except (TypeError, ValueError):
            continue
    return None


def message_from_native(message: Any) -> Optional[NativeMessage]:
    """§33 B01: указатель на `MSG` из `nativeEvent` → структура (или None)."""
    address = _pointer_int(message)
    if not address:
        return None
    try:
        return NativeMessage.from_address(address)
    except Exception:
        return None


def dropped_files_from_message(message: Optional[NativeMessage],
                               api: Any = None) -> Optional[List[str]]:
    """§33 B01: `WM_DROPFILES` → пути файлов; другое сообщение — None."""
    if message is None or int(getattr(message, "message", 0)) != WM_DROPFILES:
        return None
    return read_dropped_files(message.wParam, api=api)


def handle_native_message(message: Any, api: Any = None) -> Optional[List[str]]:
    """§33 B01: сообщение из `nativeEvent` → список путей для `WM_DROPFILES`, иначе None."""
    native = message if isinstance(message, NativeMessage) else message_from_native(message)
    return dropped_files_from_message(native, api=api)
