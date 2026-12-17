#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
screenshot_window.py — снимок отдельного окна Windows через Win32 PrintWindow.

Самодостаточный инструмент: из внешних библиотек нужен только Pillow (PNG и
--max-width). Никаких сторонних «обёрток» над WinAPI — только стандартный
ctypes. Окно рисуется целиком самим Windows (PrintWindow): без обоев, панели
задач и чужих окон, даже если окно частично закрыто другими. Окно НЕ выводится
на передний план и не получает фокус — снимать можно фоном и пачкой подряд.

Куда сохраняет: `--out` (имя файла или путь) → `--dir` → переменная окружения
SCREENSHOT_DIR → `<корень проекта>/screenshots`. Корень проекта — родитель
папки набора (имя на `_` или `tools`, внутри которой лежит `tools`), иначе
папка самого скрипта. Пути нигде не захардкожены: проект переносится на другой
компьютер без правок.

Примеры:
    python tools/screenshot_window.py --list
    python tools/screenshot_window.py --list "Блокнот"
    python tools/screenshot_window.py "Untitled - Notepad" --out 01_main_window.png
    python tools/screenshot_window.py "Мой проект" --out shots/main.png --client --max-width 1200
    python tools/screenshot_window.py "Мой проект" --match exact --timeout 10 --restore
    python tools/screenshot_window.py --pid 1234 --out window.png
    python tools/screenshot_window.py --hwnd 0x1A2B3C --out window.png

Коды возврата: 0 — снимок есть; 1 — окно не найдено или снимок не удался;
2 — не установлен Pillow (или не задано окно); 3 — файл сохранён, но картинка
одноцветная (окно не отрисовалось).

Модуль можно импортировать:
    import screenshot_window as sw
    win = sw.find_window(title="Блокнот", timeout=5)
    img = sw.capture_window(win.hwnd, client_only=False)
    sw.save_png(img, "shot.png", max_width=1200)
"""
from __future__ import annotations

import argparse
import ctypes
import fnmatch
import os
import re
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

try:  # Pillow нужен только для PNG/масштабирования — без него скрипт честно скажет
    from PIL import Image
except ImportError:  # pragma: no cover - зависит от машины
    Image = None

IS_WINDOWS = sys.platform == "win32"

# Длительность паузы после разворачивания свёрнутого окна: первый кадр после
# восстановления часто чёрный, окну нужно время на перерисовку.
RESTORE_PAUSE = 1.0
BAD_NAME_CHARS = '<>:"/\\|?*'

if IS_WINDOWS:
    import ctypes.wintypes as wt

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)

    PW_CLIENTONLY = 0x1
    PW_RENDERFULLCONTENT = 0x2
    SRCCOPY = 0x00CC0020
    CAPTUREBLT = 0x40000000
    DIB_RGB_COLORS = 0
    SW_SHOWNOACTIVATE = 4
    WM_CLOSE = 0x0010
    DWMWA_EXTENDED_FRAME_BOUNDS = 9

    HANDLE = ctypes.c_void_p
    WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, HANDLE, wt.LPARAM)

    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [
            ("biSize", wt.DWORD), ("biWidth", ctypes.c_long), ("biHeight", ctypes.c_long),
            ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
            ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", ctypes.c_long),
            ("biYPelsPerMeter", ctypes.c_long), ("biClrUsed", wt.DWORD),
            ("biClrImportant", wt.DWORD),
        ]

    class BITMAPINFO(ctypes.Structure):
        _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wt.DWORD * 3)]

    def _sig(func, restype, *argtypes):
        func.restype = restype
        func.argtypes = list(argtypes)

    # Явные сигнатуры: чтобы 64-битные хендлы не обрезались до 32 бит.
    _sig(user32.EnumWindows, wt.BOOL, WNDENUMPROC, wt.LPARAM)
    _sig(user32.IsWindowVisible, wt.BOOL, HANDLE)
    _sig(user32.IsWindow, wt.BOOL, HANDLE)
    _sig(user32.IsIconic, wt.BOOL, HANDLE)
    _sig(user32.ShowWindow, wt.BOOL, HANDLE, ctypes.c_int)
    _sig(user32.GetWindowTextLengthW, ctypes.c_int, HANDLE)
    _sig(user32.GetWindowTextW, ctypes.c_int, HANDLE, wt.LPWSTR, ctypes.c_int)
    _sig(user32.GetClassNameW, ctypes.c_int, HANDLE, wt.LPWSTR, ctypes.c_int)
    _sig(user32.GetWindowThreadProcessId, wt.DWORD, HANDLE, ctypes.POINTER(wt.DWORD))
    _sig(user32.GetWindowRect, wt.BOOL, HANDLE, ctypes.POINTER(wt.RECT))
    _sig(user32.GetClientRect, wt.BOOL, HANDLE, ctypes.POINTER(wt.RECT))
    _sig(user32.ClientToScreen, wt.BOOL, HANDLE, ctypes.POINTER(wt.POINT))
    _sig(user32.GetDC, HANDLE, HANDLE)
    _sig(user32.ReleaseDC, ctypes.c_int, HANDLE, HANDLE)
    _sig(user32.PrintWindow, wt.BOOL, HANDLE, HANDLE, wt.UINT)
    _sig(user32.PostMessageW, wt.BOOL, HANDLE, wt.UINT, wt.WPARAM, wt.LPARAM)
    _sig(gdi32.CreateCompatibleDC, HANDLE, HANDLE)
    _sig(gdi32.CreateCompatibleBitmap, HANDLE, HANDLE, ctypes.c_int, ctypes.c_int)
    _sig(gdi32.SelectObject, HANDLE, HANDLE, HANDLE)
    _sig(gdi32.DeleteObject, wt.BOOL, HANDLE)
    _sig(gdi32.DeleteDC, wt.BOOL, HANDLE)
    _sig(gdi32.BitBlt, wt.BOOL, HANDLE, ctypes.c_int, ctypes.c_int, ctypes.c_int,
         ctypes.c_int, HANDLE, ctypes.c_int, ctypes.c_int, wt.DWORD)
    _sig(gdi32.GetDIBits, ctypes.c_int, HANDLE, HANDLE, wt.UINT, wt.UINT,
         ctypes.c_void_p, ctypes.POINTER(BITMAPINFO), wt.UINT)

    # DWM (необязательна): даёт видимые границы окна без невидимой рамки Win10/11.
    try:
        dwmapi = ctypes.WinDLL("dwmapi", use_last_error=True)
        _sig(dwmapi.DwmGetWindowAttribute, ctypes.c_long, HANDLE, wt.DWORD,
             ctypes.c_void_p, wt.DWORD)
    except OSError:  # pragma: no cover - старая Windows
        dwmapi = None
else:  # pragma: no cover - модуль рассчитан на Windows
    dwmapi = None



class ScreenshotWindowError(RuntimeError):
    """Ошибка поиска или съёмки окна."""


@dataclass
class WindowInfo:
    """Описание верхнеуровневого окна."""

    hwnd: int
    title: str
    class_name: str
    pid: int
    rect: tuple  # (left, top, right, bottom)
    visible: bool

    @property
    def width(self) -> int:
        return self.rect[2] - self.rect[0]

    @property
    def height(self) -> int:
        return self.rect[3] - self.rect[1]

    def __str__(self) -> str:
        return "0x%08X pid=%-6d %dx%d %s | %s" % (
            self.hwnd, self.pid, self.width, self.height, self.class_name, self.title)


def _require_windows() -> None:
    if not IS_WINDOWS:
        raise ScreenshotWindowError("съёмка окон работает только в Windows (сейчас %r)" % sys.platform)


# ============================================================================
#  Пути: только относительные — всё считается от расположения скрипта
# ============================================================================
def kit_root(script_path=None) -> Path:
    """Папка набора: родитель папки `tools` (если скрипт лежит в `tools\\`)."""
    here = Path(script_path or __file__).resolve().parent
    if here.name.lower() == "tools" and here.parent.name:
        here = here.parent
    return here


def project_root(script_path=None) -> Path:
    """Корень проекта: родитель папки набора, иначе папка набора.

    Схема `<проект>\\_screenshots\\tools\\screenshot_window.py` → `<проект>`;
    `<проект>\\tools\\tools\\screenshot_window.py` (набор переименован в `tools`) → `<проект>`.
    Если скрипт скопирован прямо в корень проекта — вернётся эта же папка.
    """
    kit = kit_root(script_path)
    if not kit.parent.name or kit.parent == kit:
        return kit
    here = Path(script_path or __file__).resolve().parent
    if kit.name.startswith("_") or (kit.name.lower() == "tools" and here.name.lower() == "tools"):
        return kit.parent
    return kit


def resolve_out_dir(dir_arg=None) -> Path:
    """Папка для снимков: `--dir` → SCREENSHOT_DIR → `<корень проекта>/screenshots`."""
    if dir_arg:
        return Path(str(dir_arg)).expanduser()
    env = os.environ.get("SCREENSHOT_DIR")
    if env:
        return Path(env).expanduser()
    return project_root() / "screenshots"


def unique_path(target: Path) -> Path:
    """Не перезаписывать существующий файл: `shot.png` → `shot_2.png` → `shot_3.png`."""
    if not target.exists():
        return target
    n = 2
    while True:
        candidate = target.with_name("%s_%d%s" % (target.stem, n, target.suffix))
        if not candidate.exists():
            return candidate
        n += 1


def slugify(text: str, limit: int = 60) -> str:
    """Заголовок окна → безопасное имя файла (`PixForge — DeepSeek` → `PixForge_DeepSeek`)."""
    cleaned = "".join("_" if (ch in BAD_NAME_CHARS or ord(ch) < 32) else ch for ch in text)
    cleaned = re.sub(r"\s+", "_", cleaned.strip())
    cleaned = re.sub(r"_{2,}", "_", cleaned).strip("._-")
    cleaned = cleaned[:limit].rstrip("._-")
    return cleaned or "window"


def build_target(out=None, dir_arg=None, title: str = "", overwrite: bool = True) -> Path:
    """Итоговый путь файла для снимка.

    * `out` с папкой (или абсолютный) — используется как есть (относительно cwd);
    * `out` — просто имя — кладётся в папку снимков (`resolve_out_dir`);
    * `out` не задан — `<папка снимков>/<заголовок окна>_<дата-время>.png`;
    * `overwrite=False` — существующий файл не трогаем, добавляем `_2`, `_3`.
    """
    out_dir = resolve_out_dir(dir_arg)
    if out:
        raw = str(out).strip()
        candidate = Path(raw).expanduser()
        target = candidate if (candidate.is_absolute() or len(candidate.parts) > 1) \
            else out_dir / candidate
    else:
        stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        target = out_dir / ("%s_%s.png" % (slugify(title or "window"), stamp))
    if not target.suffix:
        target = target.with_name(target.name + ".png")
    if not target.is_absolute():
        target = Path.cwd() / target
    target.parent.mkdir(parents=True, exist_ok=True)
    return target if overwrite else unique_path(target)


_RESAMPLE = getattr(Image, "Resampling", Image).LANCZOS if Image is not None else None


def enable_dpi_awareness() -> None:
    """Чтобы координаты и размеры окон были в реальных пикселях на масштабированных экранах."""
    if not IS_WINDOWS:
        return
    try:
        user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))  # per-monitor v2
        return
    except (AttributeError, OSError):
        pass
    try:
        user32.SetProcessDPIAware()
    except (AttributeError, OSError):
        pass


# ============================================================================
#  Поиск окон
# ============================================================================
def _text(hwnd: int) -> str:
    n = user32.GetWindowTextLengthW(hwnd)
    if n <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    return buf.value


def _class_name(hwnd: int) -> str:
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, 256)
    return buf.value


def enumerate_windows(visible_only: bool = False) -> list:
    """Все верхнеуровневые окна системы (в порядке перечисления)."""
    _require_windows()
    found = []

    def callback(hwnd, _lparam):
        pid = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        rc = wt.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rc))
        found.append(WindowInfo(
            hwnd=int(hwnd or 0),
            title=_text(hwnd),
            class_name=_class_name(hwnd),
            pid=int(pid.value),
            rect=(rc.left, rc.top, rc.right, rc.bottom),
            visible=bool(user32.IsWindowVisible(hwnd)),
        ))
        return True

    user32.EnumWindows(WNDENUMPROC(callback), 0)
    if visible_only:
        found = [w for w in found if w.visible]
    return found


def is_window(hwnd: int) -> bool:
    """Существует ли ещё окно с таким хендлом."""
    if not IS_WINDOWS:
        return False
    return bool(user32.IsWindow(hwnd))


def restore_if_minimized(hwnd: int) -> bool:
    """Развернуть свёрнутое окно, не активируя его. True — если окно было свёрнуто."""
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)
        time.sleep(0.15)
        return True
    return False


def _title_matches(haystack: str, needle: str, match: str = "substring") -> bool:
    """Сравнить заголовок окна с шаблоном: substring | exact | glob | regex."""
    hay = haystack.lower()
    low = (needle or "").lower()
    if match == "exact":
        return hay == low
    if match == "glob":
        return fnmatch.fnmatchcase(hay, low)
    if match == "regex":
        try:
            return re.search(needle, haystack, re.IGNORECASE) is not None
        except re.error:
            return False
    return low in hay


def find_windows(title=None, pid=None, class_name=None, match="substring", exact=False,
                 visible_only=True, min_size=1) -> list:
    """Найти все видимые окна под фильтры.

    title — подстрока заголовка (или шаблон, см. `match`); `exact=True` — точное
    совпадение целиком (старый вариант вызова, равен `match="exact"`).
    """
    if title is None and pid is None and class_name is None:
        raise ValueError("укажите хотя бы одно: title, pid или class_name")
    if exact:
        match = "exact"
    result = []
    for w in enumerate_windows(visible_only=visible_only):
        if title is not None and not _title_matches(w.title, title, match):
            continue
        if pid is not None and w.pid != pid:
            continue
        if class_name is not None and class_name.lower() not in w.class_name.lower():
            continue
        if w.width < min_size or w.height < min_size:
            continue
        result.append(w)
    return result


def find_window(title=None, pid=None, class_name=None, match="substring", exact=False,
                timeout=0.0, interval=0.25, prefer_largest=True):
    """Подождать появления окна до timeout секунд. Вернуть WindowInfo или None."""
    deadline = time.time() + max(0.0, float(timeout))
    while True:
        found = find_windows(title=title, pid=pid, class_name=class_name,
                             match=match, exact=exact)
        if found:
            if prefer_largest:
                return max(found, key=lambda w: w.width * w.height)
            return found[0]
        if time.time() >= deadline:
            return None
        time.sleep(interval)


def find_window_by_hwnd(hwnd: int):
    """WindowInfo для окна с этим хендлом (или None, если такого окна нет)."""
    if not is_window(hwnd):
        return None
    for w in enumerate_windows(visible_only=False):
        if w.hwnd == hwnd:
            return w
    return None


# ============================================================================
#  Съёмка окна
# ============================================================================
def frame_insets(hwnd: int) -> tuple:
    """Толщина невидимой рамки Win10/11 `(left, top, right, bottom)` в пикселях.

    Возвращает нули, если DWM недоступна или границы выглядят подозрительно —
    тогда снимок остаётся как есть (лишняя обрезка хуже, чем её отсутствие).
    """
    if not IS_WINDOWS or dwmapi is None:
        return 0, 0, 0, 0
    rc = wt.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rc)):
        return 0, 0, 0, 0
    bounds = wt.RECT()
    try:
        hr = dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_EXTENDED_FRAME_BOUNDS,
                                          ctypes.byref(bounds), ctypes.sizeof(bounds))
    except Exception:  # noqa: BLE001 - DWM необязательна
        return 0, 0, 0, 0
    if hr != 0:
        return 0, 0, 0, 0
    left, top = bounds.left - rc.left, bounds.top - rc.top
    right, bottom = rc.right - bounds.right, rc.bottom - bounds.bottom
    width, height = rc.right - rc.left, rc.bottom - rc.top
    vis_w, vis_h = bounds.right - bounds.left, bounds.bottom - bounds.top
    if min(left, top, right, bottom) < 0 or vis_w <= 0 or vis_h <= 0:
        return 0, 0, 0, 0
    if width - left - right <= 0 or height - top - bottom <= 0:
        return 0, 0, 0, 0
    if vis_w > width or vis_h > height:
        return 0, 0, 0, 0
    return left, top, right, bottom


def _grab(hwnd: int, client_only: bool = False, full_content: bool = True,
          fallback: str = "bitblt"):
    """Снять окно в память. Возвращает (width, height, BGRA-байты сверху вниз)."""
    _require_windows()
    rc = wt.RECT()
    getter = user32.GetClientRect if client_only else user32.GetWindowRect
    if not getter(hwnd, ctypes.byref(rc)):
        raise ScreenshotWindowError("не удалось получить размер окна 0x%X" % hwnd)
    width, height = rc.right - rc.left, rc.bottom - rc.top
    if width <= 0 or height <= 0:
        raise ScreenshotWindowError("у окна 0x%X нет видимой области (%dx%d)" % (hwnd, width, height))

    hdc_window = user32.GetDC(hwnd)
    if not hdc_window:
        raise ScreenshotWindowError("GetDC не сработал для окна 0x%X" % hwnd)
    hdc_mem = gdi32.CreateCompatibleDC(hdc_window)
    hbmp = gdi32.CreateCompatibleBitmap(hdc_window, width, height)
    old = gdi32.SelectObject(hdc_mem, hbmp)
    try:
        flags = (PW_CLIENTONLY if client_only else 0) | (PW_RENDERFULLCONTENT if full_content else 0)
        ok = bool(user32.PrintWindow(hwnd, hdc_mem, flags))
        if not ok and fallback == "bitblt":
            # запасной путь: копия из контекста самого окна (обычно тоже без чужих окон)
            ok = bool(gdi32.BitBlt(hdc_mem, 0, 0, width, height, hdc_window, 0, 0, SRCCOPY))
        elif not ok and fallback == "screen":
            # последний шанс: прямоугольник окна с экрана (в кадр попадёт то, что его перекрывает)
            if client_only:
                origin = wt.POINT(0, 0)
                user32.ClientToScreen(hwnd, ctypes.byref(origin))
                sx, sy = origin.x, origin.y
            else:
                sx, sy = rc.left, rc.top
            hdc_screen = user32.GetDC(None)
            try:
                ok = bool(gdi32.BitBlt(hdc_mem, 0, 0, width, height, hdc_screen, sx, sy,
                                       SRCCOPY | CAPTUREBLT))
            finally:
                user32.ReleaseDC(None, hdc_screen)
        if not ok:
            raise ScreenshotWindowError(
                "PrintWindow не сработал для окна 0x%X (fallback: %s)" % (hwnd, fallback))

        info = BITMAPINFO()
        info.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        info.bmiHeader.biWidth = width
        info.bmiHeader.biHeight = -height  # отрицательная высота = строки сверху вниз
        info.bmiHeader.biPlanes = 1
        info.bmiHeader.biBitCount = 32
        info.bmiHeader.biCompression = 0
        buf = ctypes.create_string_buffer(width * height * 4)
        # Пока GetDIBits читает битмап, он не должен быть выбран в DC.
        gdi32.SelectObject(hdc_mem, old)
        old = None
        got = gdi32.GetDIBits(hdc_mem, hbmp, 0, height, buf, ctypes.byref(info), DIB_RGB_COLORS)
        if got != height:
            raise ScreenshotWindowError("GetDIBits вернул %d строк из %d" % (got, height))
        data = bytearray(buf.raw)
        data[3::4] = b"\xff" * (width * height)  # альфа непрозрачная
        return width, height, bytes(data)
    finally:
        if old:
            gdi32.SelectObject(hdc_mem, old)
        gdi32.DeleteObject(hbmp)
        gdi32.DeleteDC(hdc_mem)
        user32.ReleaseDC(hwnd, hdc_window)


def capture_window(hwnd: int, client_only: bool = False, full_content: bool = True,
                   fallback: str = "bitblt", restore: bool = True,
                   crop_to_frame: bool = True):
    """Снять окно по хендлу и вернуть PIL.Image.Image (RGB).

    client_only=True — только клиентская область без рамки и заголовка.
    full_content=True — флаг PW_RENDERFULLCONTENT (рисует и окна на DirectComposition/GPU).
    restore=True — развернуть свёрнутое окно перед съёмкой (с паузой на перерисовку).
    crop_to_frame=True — срезать невидимую рамку изменения размера (Win10/11).
    """
    if Image is None:
        raise ScreenshotWindowError(
            "не установлен Pillow. Установить: py -3 -m pip install pillow")
    if not is_window(hwnd):
        raise ScreenshotWindowError("окно 0x%X не существует" % hwnd)
    if restore and restore_if_minimized(hwnd):
        time.sleep(RESTORE_PAUSE)  # первый кадр после разворачивания бывает чёрным
    width, height, bgra = _grab(hwnd, client_only=client_only,
                                full_content=full_content, fallback=fallback)
    img = Image.frombuffer("RGB", (width, height), bgra, "raw", "BGRX", 0, 1)
    if crop_to_frame and not client_only:
        left, top, right, bottom = frame_insets(hwnd)
        if left or top or right or bottom:
            img = img.crop((left, top, img.width - right, img.height - bottom))
    return img


def is_blank(img) -> bool:
    """Снимок одноцветный: окно, похоже, не отрисовалось (или пустое)."""
    extrema = img.getextrema()
    return all(low == high for low, high in extrema)


def fit_width(img, max_width=None):
    """Уменьшить картинку до ширины max_width (пропорционально), если она шире."""
    if not max_width or img.width <= int(max_width):
        return img
    h = max(1, round(img.height * float(max_width) / img.width))
    return img.resize((int(max_width), h), _RESAMPLE)


def save_png(img, out_path, max_width=None) -> str:
    """Сохранить PIL.Image как PNG. Расширение .png добавляется само, папки создаются.

    Возвращает абсолютный путь сохранённого файла.
    """
    if Image is None:
        raise ScreenshotWindowError(
            "не установлен Pillow. Установить: py -3 -m pip install pillow")
    img = fit_width(img, max_width)
    path = str(out_path)
    if not path.lower().endswith(".png"):
        path += ".png"
    path = os.path.abspath(path)
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    img.save(path, "PNG")
    return path


def close_window(hwnd: int, timeout: float = 0.0) -> bool:
    """Попросить окно закрыться (WM_CLOSE). При timeout>0 — подождать закрытия."""
    if not is_window(hwnd):
        return True
    user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
    if timeout <= 0:
        return True
    deadline = time.time() + timeout
    while time.time() < deadline:
        if not is_window(hwnd):
            return True
        time.sleep(0.1)
    return not is_window(hwnd)


def close_windows_of_pid(pid: int, timeout: float = 0.0) -> bool:
    """Попросить закрыться все окна процесса (WM_CLOSE). True — если окон процесса не осталось."""
    hwnds = [w.hwnd for w in enumerate_windows(visible_only=False) if w.pid == pid]
    for h in hwnds:
        user32.PostMessageW(h, WM_CLOSE, 0, 0)
    if timeout <= 0:
        return not hwnds
    deadline = time.time() + timeout
    while time.time() < deadline:
        if not any(w.pid == pid for w in enumerate_windows(visible_only=False)):
            return True
        time.sleep(0.1)
    return not any(w.pid == pid for w in enumerate_windows(visible_only=False))


# ============================================================================
#  Командная строка
# ============================================================================
def _print_list(args) -> int:
    wins = enumerate_windows(visible_only=not args.all)
    if not args.all:
        wins = [w for w in wins if w.title and w.width > 0 and w.height > 0]
    if args.pid is not None:
        wins = [w for w in wins if w.pid == args.pid]
    if args.class_name:
        wins = [w for w in wins if args.class_name.lower() in w.class_name.lower()]
    flt = (args.list or "").strip()
    if flt:
        wins = [w for w in wins if _title_matches(w.title, flt, args.match)]
    if not wins:
        print("Окна не найдены.")
        print("Подсказка: `--list` без фильтра покажет все окна и их точные заголовки.")
        return 0
    print("%-10s %-8s %-11s %-24s %s" % ("hwnd", "pid", "size", "class", "title"))
    for w in wins:
        print("%-10s %-8d %-11s %-24s %s" % (
            "0x%08X" % w.hwnd, w.pid, "%dx%d" % (w.width, w.height),
            w.class_name[:24], w.title))
    print("Всего окон: %d" % len(wins))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Снимок окна Windows через Win32 PrintWindow (без обоев и чужих окон).")
    parser.add_argument("title", nargs="?", default=None, help="часть заголовка окна")
    parser.add_argument("--list", nargs="?", const="", metavar="FILTER", default=None,
                        help="вывести список окон (можно с фильтром по заголовку)")
    parser.add_argument("--all", action="store_true",
                        help="с --list: показать все окна, включая скрытые и без заголовка")
    parser.add_argument("--pid", type=int, default=None, help="искать окно по PID процесса")
    parser.add_argument("--hwnd", default=None, help="снять окно по хендлу: 0x1A2B или 6699")
    parser.add_argument("--class-name", default=None,
                        help="искать окно по классу Win32, например Chrome_WidgetWin_1")
    parser.add_argument("--match", choices=("substring", "exact", "glob", "regex"),
                        default="substring",
                        help="как сравнивать заголовок: подстрока (по умолчанию), "
                             "точное совпадение, glob-шаблон или регулярное выражение")
    parser.add_argument("--exact", action="store_true",
                        help="точное совпадение заголовка (то же, что --match exact)")
    parser.add_argument("--first", action="store_true",
                        help="взять первое подходящее окно, а не самое большое")
    parser.add_argument("--out", "-o", default=None,
                        help="куда сохранить PNG: имя файла или путь "
                             "(расширение .png добавляется само)")
    parser.add_argument("--dir", default=None,
                        help="папка для снимков (по умолчанию <корень проекта>/screenshots)")
    parser.add_argument("--no-overwrite", action="store_true",
                        help="не перезаписывать существующий файл (добавить _2, _3)")
    parser.add_argument("--client", action="store_true",
                        help="снять только клиентскую область, без рамки и заголовка окна")
    parser.add_argument("--max-width", type=int, default=0,
                        help="уменьшить снимок до этой ширины (px)")
    parser.add_argument("--delay", type=float, default=0.0,
                        help="подождать N секунд перед съёмкой")
    parser.add_argument("--timeout", type=float, default=0.0,
                        help="сколько секунд ждать появления окна")
    parser.add_argument("--no-restore", action="store_true",
                        help="не разворачивать свёрнутое окно перед съёмкой")
    parser.add_argument("--no-full-content", action="store_true",
                        help="не передавать PW_RENDERFULLCONTENT "
                             "(для окон, которые с ним выходят чёрными)")
    parser.add_argument("--fallback", choices=("bitblt", "screen", "none"), default="bitblt",
                        help="что делать, если PrintWindow не сработал")
    parser.add_argument("--no-crop-to-frame", action="store_true",
                        help="не срезать невидимую рамку изменения размера (Win10/11)")
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if Image is None:
        print("[ОШИБКА] Не найден Pillow. Установить: py -3 -m pip install pillow",
              file=sys.stderr)
        return 2
    enable_dpi_awareness()
    if args.list is not None:
        return _print_list(args)
    if args.hwnd is None and args.pid is None and not args.title and not args.class_name:
        parser.error("укажите заголовок окна, --pid, --hwnd, --class-name или --list")

    win = None
    hwnd = None
    if args.hwnd is not None:
        try:
            hwnd = int(str(args.hwnd), 0)
        except ValueError:
            parser.error("--hwnd ожидает число: 0x1A2B или 6699")
        win = find_window_by_hwnd(hwnd)
        if win is None:
            print("[!] окно 0x%X не существует. Подсказка: список окон — --list"
                  % hwnd, file=sys.stderr)
            return 1
    else:
        win = find_window(title=args.title, pid=args.pid, class_name=args.class_name,
                          match=args.match, exact=args.exact,
                          timeout=args.timeout, prefer_largest=not args.first)
        if win is None:
            wanted = args.title
            if wanted is None:
                wanted = ("pid=%d" % args.pid) if args.pid is not None else args.class_name
            print("[!] окно не найдено: %s (ждали %.1f с). Подсказка: список окон — --list"
                  % (wanted, args.timeout), file=sys.stderr)
            return 1
        hwnd = win.hwnd

    if args.delay > 0:
        time.sleep(args.delay)
    try:
        img = capture_window(hwnd, client_only=args.client,
                             full_content=not args.no_full_content,
                             fallback=args.fallback,
                             restore=not args.no_restore,
                             crop_to_frame=not args.no_crop_to_frame)
    except ScreenshotWindowError as exc:
        print("[!] ошибка съёмки: %s" % exc, file=sys.stderr)
        print("Подсказка: попробуйте --no-full-content, --fallback screen, --restore, "
              "--client.", file=sys.stderr)
        return 1

    blank = is_blank(img)
    title = win.title if win is not None else ""
    target = build_target(args.out, args.dir, title=title, overwrite=not args.no_overwrite)
    out_w, out_h = img.width, img.height
    if args.max_width and out_w > args.max_width:
        out_h = max(1, round(out_h * float(args.max_width) / out_w))
        out_w = args.max_width
    path = save_png(img, target, args.max_width or None)

    if blank:
        print("[ВНИМАНИЕ] Снимок одноцветный: окно, похоже, не отрисовалось.",
              file=sys.stderr)
        print("Подсказка: --no-full-content, --fallback screen, --restore, --client; "
              "проверьте, что окно не свёрнуто.", file=sys.stderr)
    print('[OK] %s <- "%s" (hwnd 0x%08X, pid %d, %dx%d)%s'
          % (path, title, hwnd, win.pid if win is not None else 0, out_w, out_h,
             " [client]" if args.client else ""))
    return 3 if blank else 0


if __name__ == "__main__":
    raise SystemExit(main())