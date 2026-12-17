#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
screenshot.py — снимок всего экрана через PIL.ImageGrab (запасной вариант).

Основной инструмент — screenshot_window.py (снимает только нужное окно, без
обоев и чужих окон). Этот скрипт нужен, если окно снять не удалось (GPU-окно)
или пользователю действительно нужен весь рабочий стол: несколько мониторов,
конкретный монитор, прямоугольная область.

Куда сохраняет: `--out` / позиционный путь → `--dir` → переменная окружения
SCREENSHOT_DIR → `<корень проекта>/screenshots`. Пути считаются от расположения
скрипта: проект переносится на другой компьютер без правок.

Примеры:
    python tools/screenshot.py screenshots/00_screen.png
    python tools/screenshot.py --out 00_screen --max-width 1600 --delay 1
    python tools/screenshot.py --out dual --all-monitors
    python tools/screenshot.py --out second --monitor 2
    python tools/screenshot.py --out area --region 0 0 1280 720

Коды возврата: 0 — снимок есть; 1 — снимок не удался; 2 — не установлен Pillow.
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from datetime import datetime
from pathlib import Path

try:
    from PIL import Image, ImageGrab
except ImportError:  # pragma: no cover - зависит от машины
    Image = ImageGrab = None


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

    Набор — папка с именем на `_` (`_screenshots`, `_Screenshot-kit`) или `tools`
    (после переименования: `<проект>\\tools\\tools\\screenshot.py` → `<проект>`).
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


def build_target(out=None, dir_arg=None, default_name: str = "screen",
                 overwrite: bool = True) -> Path:
    """Итоговый путь файла для снимка (см. screenshot_window.build_target)."""
    out_dir = resolve_out_dir(dir_arg)
    if out:
        raw = str(out).strip()
        candidate = Path(raw).expanduser()
        target = candidate if (candidate.is_absolute() or len(candidate.parts) > 1) \
            else out_dir / candidate
    else:
        stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        target = out_dir / ("%s_%s.png" % (default_name, stamp))
    if not target.suffix:
        target = target.with_name(target.name + ".png")
    if not target.is_absolute():
        target = Path.cwd() / target
    target.parent.mkdir(parents=True, exist_ok=True)
    return target if overwrite else unique_path(target)


# ============================================================================
#  Снимок экрана
# ============================================================================
_RESAMPLE = getattr(Image, "Resampling", Image).LANCZOS if Image is not None else None


def grab_screen(all_screens: bool = False, bbox=None):
    """Снимок экрана (всех мониторов при all_screens=True, или bbox-область)."""
    try:
        return ImageGrab.grab(bbox=bbox, all_screens=all_screens)
    except TypeError:  # старые Pillow без all_screens
        return ImageGrab.grab(bbox=bbox)


def monitor_rects() -> list:
    """Прямоугольники мониторов `(left, top, right, bottom)` в координатах экрана.

    Первым идёт основной монитор. Только Windows: Pillow не умеет перечислять
    мониторы, поэтому используется WinAPI (ctypes).
    """
    if sys.platform != "win32":
        raise RuntimeError("выбор монитора реализован только для Windows")
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    found = []
    primary = user32.MonitorFromPoint(wintypes.POINT(0, 0), 1)  # MONITOR_DEFAULTTOPRIMARY
    enum_proc = ctypes.WINFUNCTYPE(
        ctypes.c_int,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.POINTER(wintypes.RECT),
        ctypes.c_void_p,
    )

    def callback(hmonitor, hdc, lprect, lparam):  # noqa: ANN001 - сигнатура WinAPI
        rect = lprect.contents
        box = (rect.left, rect.top, rect.right, rect.bottom)
        found.append((box, hmonitor == primary))
        return 1

    user32.EnumDisplayMonitors(None, None, enum_proc(callback), 0)
    found.sort(key=lambda item: (not item[1], item[0][0], item[0][1]))
    return [box for box, _is_primary in found]


def virtual_origin() -> tuple:
    """Левый верхний угол объединённого рабочего стола (может быть отрицательным)."""
    import ctypes

    user32 = ctypes.windll.user32
    return user32.GetSystemMetrics(76), user32.GetSystemMetrics(77)  # SM_X/YVIRTUALSCREEN


def fit_width(img, max_width=None):
    """Уменьшить картинку до ширины max_width (пропорционально), если она шире."""
    if not max_width or img.width <= int(max_width):
        return img
    h = max(1, round(img.height * float(max_width) / img.width))
    return img.resize((int(max_width), h), _RESAMPLE)


def save_png(img, out_path, max_width=None) -> str:
    """Сохранить как PNG (расширение .png добавляется само, папки создаются)."""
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


# ============================================================================
#  Командная строка
# ============================================================================
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Снимок всего экрана через PIL.ImageGrab (запасной вариант).")
    parser.add_argument("path", nargs="?", default=None, metavar="OUT",
                        help="куда сохранить PNG: имя или путь "
                             "(расширение .png добавляется само)")
    parser.add_argument("--out", "-o", default=None, help="то же, что позиционный OUT")
    parser.add_argument("--dir", default=None,
                        help="папка для снимков (по умолчанию <корень проекта>/screenshots)")
    parser.add_argument("--no-overwrite", action="store_true",
                        help="не перезаписывать существующий файл (добавить _2, _3)")
    parser.add_argument("--max-width", type=int, default=0,
                        help="уменьшить снимок до этой ширины (px)")
    parser.add_argument("--delay", type=float, default=0.0,
                        help="подождать N секунд перед съёмкой")
    parser.add_argument("--all-monitors", "--all-screens", dest="all_monitors",
                        action="store_true",
                        help="снимать все мониторы одним изображением")
    parser.add_argument("--monitor", type=int, default=None, metavar="N",
                        help="снять только монитор N (1 — основной), только Windows")
    parser.add_argument("--region", nargs=4, type=int, metavar=("X", "Y", "Ш", "В"),
                        help="прямоугольник области: левый верхний угол и размеры")
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if Image is None:
        print("[ОШИБКА] Не найден Pillow. Установить: py -3 -m pip install pillow",
              file=sys.stderr)
        return 2

    out = args.out or args.path
    target = build_target(out, args.dir, default_name="screen",
                          overwrite=not args.no_overwrite)

    if args.delay > 0:
        print("Пауза %g с — переключитесь на нужное окно…" % args.delay)
        time.sleep(args.delay)

    try:
        if args.monitor is not None:
            screens = monitor_rects()
            index = args.monitor - 1
            if not 0 <= index < len(screens):
                raise RuntimeError("монитора %d нет, доступно: %d" % (args.monitor, len(screens)))
            image = ImageGrab.grab(all_screens=True)
            vx, vy = virtual_origin()
            left, top, right, bottom = screens[index]
            image = image.crop((left - vx, top - vy, right - vx, bottom - vy))
        else:
            bbox = tuple(args.region) if args.region else None
            image = grab_screen(all_screens=args.all_monitors, bbox=bbox)
    except Exception as exc:  # noqa: BLE001 - причина важнее типа
        print("[ОШИБКА] Снимок не удался: %s" % exc, file=sys.stderr)
        print("Подсказка: нужен активный рабочий стол Windows (не сессия службы). "
              "Если мониторов несколько — проверьте номера: --monitor 1, 2, …",
              file=sys.stderr)
        return 1

    out_w, out_h = image.width, image.height
    if args.max_width and out_w > args.max_width:
        out_h = max(1, round(out_h * float(args.max_width) / out_w))
        out_w = args.max_width
    path = save_png(image, target, args.max_width or None)
    size = os.path.getsize(path)
    print("[OK] %s (%dx%d, %d байт)" % (path, out_w, out_h, size))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())