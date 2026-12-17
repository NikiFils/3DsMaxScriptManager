"""Защита от второго экземпляра программы (B23-остаток, §14). Ядро без Qt.

Выбран именованный мьютекс Windows (`CreateMutexW`, ctypes/kernel32 — стандартная
библиотека, новых зависимостей нет):

* второй `CreateMutexW` с тем же именем возвращает `ERROR_ALREADY_EXISTS` (183) —
  второй экземпляр узнаёт о первом ещё **до** запроса прав администратора
  (UAC-каскада нет);
* мьютекс освобождает сама ОС при завершении процесса (в т.ч. аварийном) —
  «залипшего» лок-файла после падения не остаётся (у файла-замка это возможно).

Имя мьютекса — `Local\\<код программы>_single_instance` (`Local\\` — в пределах
сеанса пользователя); код программы передаёт вызывающий из `app_meta.APP_NAME`,
поэтому названия программы литералами здесь нет.
"""
from __future__ import annotations

import ctypes
import os
import sys
from typing import Optional

ERROR_ALREADY_EXISTS = 183

_kernel32 = None
if os.name == "nt":
    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p]
    _kernel32.CreateMutexW.restype = ctypes.c_void_p
    _kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
    _kernel32.CloseHandle.restype = ctypes.c_bool


def default_name(app_code: str) -> str:
    """Имя мьютекса для кода программы (например, `Local\\3DSM_single_instance`)."""
    return f"Local\\{app_code}_single_instance"


def already_running_message(title: str) -> str:
    """Текст сообщения второго экземпляра (название — из метаданных, не литералом)."""
    return (f"{title} уже запущен.\n\n"
            "Второй экземпляр не запускается: закройте уже открытое окно программы "
            "или переключитесь на него.")


class SingleInstanceLock:
    """Именованный мьютекс одного экземпляра: `acquired` — лок наш."""

    def __init__(self, name: str, handle: Optional[int] = None, acquired: bool = False,
                 already_running: bool = False, error: str = ""):
        self.name = name
        self._handle = handle
        self.acquired = acquired
        self.already_running = already_running
        self.error = error

    def release(self) -> None:
        """Освободить лок (можно звать сколько угодно раз)."""
        handle, self._handle = self._handle, None
        if handle and _kernel32 is not None:
            try:
                _kernel32.CloseHandle(ctypes.c_void_p(handle))
            except Exception:
                pass
        self.acquired = False

    def __enter__(self) -> "SingleInstanceLock":
        return self

    def __exit__(self, *exc) -> bool:
        self.release()
        return False

    def __del__(self) -> None:
        self.release()


def acquire(name: str) -> SingleInstanceLock:
    """Взять лок. `already_running=True` — другой экземпляр уже держит этот мьютекс."""
    if _kernel32 is None:
        return SingleInstanceLock(name, error="мьютекс Windows недоступен (не Windows)")
    handle = _kernel32.CreateMutexW(None, False, name)
    if not handle:
        error = ctypes.get_last_error()
        return SingleInstanceLock(name, error=f"CreateMutexW: ошибка {error}")
    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        # Мьютекс уже создан другим экземпляром — свой дескриптор закрываем.
        try:
            _kernel32.CloseHandle(ctypes.c_void_p(handle))
        except Exception:
            pass
        return SingleInstanceLock(name, already_running=True)
    return SingleInstanceLock(name, handle=handle, acquired=True)


def show_already_running(title: str) -> None:
    """Сообщение второго экземпляра: MessageBox без Qt (до UAC и до окна программы)."""
    text = already_running_message(title)
    try:
        print(f"⛔ {text}", file=sys.stderr)
    except Exception:
        pass
    if os.name != "nt":
        return
    MB_ICONINFORMATION = 0x40
    MB_SETFOREGROUND = 0x10000
    MB_TOPMOST = 0x40000
    try:
        ctypes.windll.user32.MessageBoxW(
            None, text, title, MB_ICONINFORMATION | MB_SETFOREGROUND | MB_TOPMOST)
    except Exception:
        pass
