#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
make_screens.py — универсальный драйвер снятия скриншотов окон.

Умеет:
  * брать список снимков из JSON-конфига или из аргументов --shot "Заголовок=файл.png";
  * по желанию запускать приложение (--app "python app.py");
  * ждать появления окна по заголовку до таймаута;
  * снимать окно через screenshot_window.py (PrintWindow, без обоев и чужих окон);
  * закрывать приложение, если запускал его сам (--keep-open — не закрывать);
  * печатать отчёт: что снято, что не найдено (и писать его в JSON через --report).

Папка снимков по умолчанию — `<корень проекта>/screenshots` (корень считается от
расположения скрипта, как в screenshot_window.py). Пути нигде не захардкожены.

Примеры:
    python tools/make_screens.py --config screens.json
    python tools/make_screens.py --app "python app.py" --out-dir screenshots ^
        --shot "Моё приложение=01_main_window.png" ^
        --shot "Настройки=02_settings.png" --timeout 20
    python tools/make_screens.py --shot "Untitled - Notepad=01_notepad.png" --timeout 5

Пример JSON-конфига (screens.json):
    {
      "app": "python app.py",
      "cwd": ".",
      "out_dir": "screenshots",
      "timeout": 20,
      "delay": 0.5,
      "shots": [
        {"title": "Моё приложение", "file": "01_main_window.png"},
        {"title": "Настройки", "file": "02_settings.png", "delay": 1.0},
        {"title": "О программе", "file": "03_about.png", "optional": true},
        {"pid": 1234, "file": "04_report.png", "client": true, "max_width": 1200}
      ]
    }

Коды возврата: 0 — всё снято; 1 — что-то не найдено/с ошибкой; 2 — приложение
не удалось запустить; 4 — не задан список снимков.
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
import time
from dataclasses import dataclass

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import screenshot_window as sw


@dataclass
class Shot:
    """Один снимок: какое окно и в какой файл."""

    file: str
    title: str = ""
    pid: int | None = None
    match: str = "substring"
    client: bool = False
    max_width: int = 0
    delay: float = 0.5
    timeout: float = 20.0
    optional: bool = False
    fallback: str = "bitblt"
    no_overwrite: bool = False


def first_not_none(*values):
    for v in values:
        if v is not None:
            return v
    return None


def split_shot_arg(text: str):
    """'Заголовок=файл.png' или 'Заголовок::файл.png' -> (заголовок, файл)."""
    for sep in ("::", "="):
        if sep in text:
            title, _, file = text.partition(sep)
            return title.strip(), file.strip()
    raise SystemExit("--shot ожидает TITLE=FILE, получено: %r" % text)


def split_command(cmd) -> list:
    """Команда запуска (строка или список) -> список аргументов для Popen."""
    if isinstance(cmd, (list, tuple)):
        return [str(x) for x in cmd]
    parts = shlex.split(str(cmd), posix=False)
    result = []
    for p in parts:
        if len(p) >= 2 and p[0] == p[-1] and p[0] in "\"'":
            p = p[1:-1]
        result.append(p)
    return result


def load_config(path: str) -> dict:
    """Прочитать JSON-конфиг. Допустим и просто список пар {'title': ..., 'file': ...}."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        data = {"shots": data}
    if not isinstance(data, dict):
        raise SystemExit("конфиг %s должен быть JSON-объектом или списком снимков" % path)
    return data


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Драйвер снятия скриншотов окон (PrintWindow).")
    p.add_argument("--config", default=None,
                   help="JSON-конфиг: список снимков и настройки (см. docstring)")
    p.add_argument("--shot", action="append", default=None, metavar="TITLE=FILE",
                   help='снимок: "Заголовок окна=01_main.png" (можно повторять)')
    p.add_argument("--out-dir", "--dir", dest="out_dir", default=None,
                   help="папка для снимков (по умолчанию <корень проекта>/screenshots)")
    p.add_argument("--app", default=None,
                   help='команда запуска приложения: --app "python app.py"')
    p.add_argument("--cwd", default=None, help="рабочая папка для запуска приложения")
    p.add_argument("--timeout", type=float, default=None,
                   help="сколько ждать появления окна, секунд (по умолчанию 20)")
    p.add_argument("--delay", type=float, default=None,
                   help="пауза перед съёмкой после появления окна, секунд (по умолчанию 0.5)")
    p.add_argument("--client", action="store_true",
                   help="снимать только клиентскую область (без рамки и заголовка)")
    p.add_argument("--max-width", type=int, default=None,
                   help="уменьшить снимки до ширины N px")
    p.add_argument("--exact", action="store_true", help="точное совпадение заголовка окна")
    p.add_argument("--match", choices=("substring", "exact", "glob", "regex"), default=None,
                   help="как сравнивать заголовок (по умолчанию substring)")
    p.add_argument("--fallback", choices=("bitblt", "screen", "none"), default=None,
                   help="что делать, если PrintWindow не сработал (по умолчанию bitblt)")
    p.add_argument("--no-overwrite", action="store_true",
                   help="не перезаписывать существующие файлы (добавить _2, _3)")
    p.add_argument("--keep-open", action="store_true",
                   help="не закрывать приложение, запущенное через --app")
    p.add_argument("--close-timeout", type=float, default=None,
                   help="сколько ждать штатного закрытия приложения, секунд (по умолчанию 5)")
    p.add_argument("--report", default=None,
                   help="записать JSON-отчёт в этот файл")
    return p


def build_plan(args) -> dict:
    """Свести конфиг и аргументы CLI в один план (CLI главнее)."""
    data = load_config(args.config) if args.config else {}
    shots_raw = list(data.get("shots") or [])
    for item in (args.shot or []):
        title, file = split_shot_arg(item)
        shots_raw.append({"title": title, "file": file})
    if not shots_raw:
        raise SystemExit("список снимков пуст: укажите --shot TITLE=FILE или --config FILE")

    base_timeout = float(first_not_none(args.timeout, data.get("timeout"), 20.0))
    base_delay = float(first_not_none(args.delay, data.get("delay"), 0.5))
    base_width = int(first_not_none(args.max_width, data.get("max_width"), 0))
    base_client = bool(args.client or data.get("client", False))
    base_match = str(first_not_none(args.match, data.get("match"),
                                    "exact" if (args.exact or data.get("exact")) else "substring"))
    base_fallback = str(first_not_none(args.fallback, data.get("fallback"), "bitblt"))
    base_no_overwrite = bool(args.no_overwrite or data.get("no_overwrite", False))
    out_dir = first_not_none(args.out_dir, data.get("out_dir"))
    close_timeout = float(first_not_none(args.close_timeout,
                                         data.get("close_timeout"), 5.0))

    app = data.get("app")
    app_cwd = data.get("cwd")
    if isinstance(app, dict):
        app_cwd = first_not_none(app.get("cwd"), app_cwd)
        app = app.get("command")
    if args.app:
        app = args.app
    if args.cwd:
        app_cwd = args.cwd

    shots = []
    for raw in shots_raw:
        if not isinstance(raw, dict) or not raw.get("file"):
            raise SystemExit("у каждого снимка должен быть ключ 'file': %r" % (raw,))
        shots.append(Shot(
            file=str(raw["file"]),
            title=str(raw.get("title") or ""),
            pid=int(raw["pid"]) if raw.get("pid") is not None else None,
            match=str(first_not_none(raw.get("match"), base_match)),
            client=bool(raw.get("client", False) or base_client),
            max_width=int(first_not_none(raw.get("max_width"), base_width, 0)),
            delay=float(first_not_none(raw.get("delay"), base_delay)),
            timeout=float(first_not_none(raw.get("timeout"), base_timeout)),
            optional=bool(raw.get("optional", False)),
            fallback=str(first_not_none(raw.get("fallback"), base_fallback)),
            no_overwrite=bool(raw.get("no_overwrite", base_no_overwrite)),
        ))
    return {"app": app, "app_cwd": app_cwd, "out_dir": out_dir,
            "shots": shots, "close_timeout": close_timeout}


def do_shot(shot: Shot, out_dir: str, started_pid=None) -> dict:
    """Дождаться окна и снять его. Возвращает словарь-результат."""
    pid = shot.pid
    if pid is None and not shot.title and started_pid is not None:
        pid = started_pid
    if not shot.title and pid is None:
        return {"file": shot.file, "ok": False, "found": False,
                "wanted": "", "error": "не задан ни title, ни pid",
                "optional": shot.optional}
    win = sw.find_window(title=shot.title or None, pid=pid, match=shot.match,
                         timeout=shot.timeout)
    if win is None:
        return {"file": shot.file, "ok": False, "found": False,
                "wanted": shot.title or ("pid=%d" % pid),
                "error": "окно не найдено за %.1f с" % shot.timeout,
                "optional": shot.optional}
    if shot.delay > 0:
        time.sleep(shot.delay)
    try:
        img = sw.capture_window(win.hwnd, client_only=shot.client,
                                fallback=shot.fallback)
    except Exception as exc:  # noqa: BLE001 - причина важнее типа
        return {"file": shot.file, "ok": False, "found": True,
                "wanted": shot.title, "window": win.title,
                "error": "ошибка съёмки: %s" % exc, "optional": shot.optional}
    blank = sw.is_blank(img)
    out_w, out_h = img.width, img.height
    if shot.max_width and out_w > shot.max_width:
        out_h = max(1, round(out_h * float(shot.max_width) / out_w))
        out_w = shot.max_width
    target = sw.build_target(os.path.join(out_dir, shot.file), None,
                             overwrite=not shot.no_overwrite)
    path = sw.save_png(img, target, shot.max_width or None)
    return {"file": shot.file, "ok": True, "found": True, "path": path,
            "window": win.title, "hwnd": win.hwnd, "pid": win.pid,
            "width": out_w, "height": out_h, "client": shot.client,
            "blank": blank, "optional": shot.optional}


def stop_app(proc: subprocess.Popen, close_timeout: float = 5.0) -> None:
    """Закрыть запущенное нами приложение: WM_CLOSE -> terminate -> taskkill /T /F."""
    pid = proc.pid
    sw.close_windows_of_pid(pid, timeout=min(max(close_timeout, 0.5), 2.0))
    try:
        rc = proc.wait(timeout=close_timeout)
        print("[..] приложение закрыто: pid %d, код %s" % (pid, rc))
        return
    except subprocess.TimeoutExpired:
        pass
    proc.terminate()
    try:
        proc.wait(timeout=2.0)
        print("[..] приложение завершено принудительно: pid %d" % pid)
        return
    except subprocess.TimeoutExpired:
        pass
    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("[..] приложение убито (taskkill /T /F): pid %d" % pid)


def print_report(results: list, out_dir: str):
    """Напечатать отчёт. Возвращает (снято, не найдено, ошибок, одноцветных)."""
    print("")
    print("=== Отчёт make_screens ===")
    ok = not_found = failed = skipped = blank = 0
    for r in results:
        if r.get("ok"):
            ok += 1
            if r.get("blank"):
                blank += 1
            print('[+] %-28s <- "%s" (hwnd 0x%08X, pid %s, %dx%d)%s%s' % (
                r["file"], r.get("window", ""), r.get("hwnd", 0), r.get("pid", 0),
                r.get("width", 0), r.get("height", 0),
                "  [client]" if r.get("client") else "",
                "  [одноцветный!]" if r.get("blank") else ""))
        elif not r.get("found"):
            if r.get("optional"):
                skipped += 1
                print("[~] %-28s окно не найдено (необязательный): %s"
                      % (r["file"], r.get("wanted", "")))
            else:
                not_found += 1
                print("[!] %-28s окно не найдено: %s"
                      % (r["file"], r.get("wanted", "")))
        else:
            failed += 1
            print("[x] %-28s %s" % (r["file"], r.get("error", "ошибка")))
    print("Снято: %d | не найдено: %d | ошибок: %d | пропущено: %d | одноцветных: %d | всего: %d"
          % (ok, not_found, failed, skipped, blank, len(results)))
    print("Папка: %s" % out_dir)
    return ok, not_found, failed, blank


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    plan = build_plan(args)
    sw.enable_dpi_awareness()

    out_dir = sw.resolve_out_dir(plan["out_dir"])
    out_dir = os.path.abspath(str(out_dir))
    os.makedirs(out_dir, exist_ok=True)

    proc = None
    started_pid = None
    if plan["app"]:
        cmd = split_command(plan["app"])
        cwd = plan["app_cwd"] or os.getcwd()
        print("[..] запуск: %s   (cwd=%s)" % (" ".join(cmd), cwd), flush=True)
        try:
            proc = subprocess.Popen(cmd, cwd=cwd)
        except OSError as exc:
            print("[!] не удалось запустить приложение: %s" % exc, file=sys.stderr)
            return 2
        started_pid = proc.pid
        print("[..] pid %d" % started_pid, flush=True)

    results = []
    try:
        for shot in plan["shots"]:
            res = do_shot(shot, out_dir, started_pid)
            results.append(res)
            if res.get("ok"):
                print("[..] снято: %s" % shot.file, flush=True)
            elif res.get("optional") and not res.get("found"):
                print("[..] пропущено (необязательный): %s" % shot.file, flush=True)
            else:
                print("[..] НЕ снято: %s — %s"
                      % (shot.file, res.get("error", "")), flush=True)
    finally:
        if proc is not None and not args.keep_open:
            stop_app(proc, plan["close_timeout"])

    ok, not_found, failed, blank = print_report(results, out_dir)

    if args.report:
        rep_path = os.path.abspath(args.report)
        rep_dir = os.path.dirname(rep_path)
        if rep_dir:
            os.makedirs(rep_dir, exist_ok=True)
        with open(rep_path, "w", encoding="utf-8") as f:
            json.dump({"out_dir": out_dir, "ok": ok, "not_found": not_found,
                       "failed": failed, "blank": blank, "shots": results},
                      f, ensure_ascii=False, indent=2)
        print("[report] %s" % rep_path)

    return 0 if (not_found == 0 and failed == 0) else 1


if __name__ == "__main__":
    raise SystemExit(main())