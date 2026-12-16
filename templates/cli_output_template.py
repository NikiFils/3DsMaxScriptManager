# -*- coding: utf-8 -*-
"""cli_output_template.py — `--version` / `--about` / `--help` для консоли.

ЭТО ОБРАЗЕЦ для программ без окон (утилита, служба, скрипт):
там, где GUI-диалог некуда показать, те же данные печатаются в stdout.

Скопировать в проект как `cli_output.py` (или взять отсюда функцию `main()`) и
вызвать из точки входа:

    from cli_output import main
    if __name__ == "__main__":
        raise SystemExit(main())

Проверка:            py -3 cli_output_template.py --version
                     py -3 cli_output_template.py --about
                     py -3 cli_output_template.py --help

ГЛАВНОЕ: версия и название берутся из `app_meta`, а не пишутся здесь.
"""

from __future__ import annotations

import argparse
import importlib
import importlib.util
import sys
from pathlib import Path


def _load_meta():
    """Подключить метаданные: `app_meta.py` проекта, иначе — образец рядом."""
    here = Path(__file__).resolve().parent
    for folder in (here, here.parent, here.parent.parent):
        path = str(folder)
        if path not in sys.path:
            sys.path.insert(0, path)
    try:
        import app_meta as module
    except ImportError:
        import app_meta_template as module
    return module


def _load_optional(*names: str):
    """Первый существующий модуль из перечисленных (`ui_about` → `about_template`).

    Возвращает None, если ни одного нет: CLI-вывод должен работать и тогда,
    когда окна в проекте не нужны вовсе.
    """
    for name in names:
        try:
            if importlib.util.find_spec(name) is None:
                continue
        except (ImportError, ValueError):
            continue
        return importlib.import_module(name)
    return None


meta = _load_meta()
about = _load_optional("ui_about", "about_template")
help_mod = _load_optional("ui_help", "help_template")


def version_string() -> str:
    """«Имя 1.0» — формат ответа на `--version`."""
    name = str(getattr(meta, "APP_NAME", "") or "").strip() or "Программа"
    version = getattr(meta, "version_line", None)
    version = version() if callable(version) else str(getattr(meta, "APP_VERSION", "")).strip()
    return f"{name} {version}".strip()


def build_parser(prog: str | None = None) -> argparse.ArgumentParser:
    """Парсер ключей. `-h` занят справкой программы, поэтому help выключен."""
    parser = argparse.ArgumentParser(
        prog=prog,
        add_help=False,
        description=str(getattr(meta, "APP_DESCRIPTION", "") or "").strip() or None,
    )
    parser.add_argument("-V", "--version", action="store_true",
                        help="показать версию и выйти")
    parser.add_argument("--about", action="store_true",
                        help="показать «О программе» текстом")
    parser.add_argument("-h", "--help", dest="help_", action="store_true",
                        help="показать справку")
    return parser


def _print(text_module, function_name: str, fallback: str) -> None:
    """Напечатать текст окна; нет модуля — напечатать запасной вариант."""
    function = getattr(text_module, function_name, None) if text_module else None
    if callable(function):
        print(str(function()).rstrip())
    else:
        print(fallback)


def main(argv: list[str] | None = None) -> int:
    """Точка входа CLI-режима. Возвращает код возврата процесса."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.version:
        print(version_string())
        return 0

    if args.about:
        _print(about, "about_text", version_string())
        return 0

    if args.help_:
        _print(help_mod, "help_text", version_string())
        return 0

    parser.print_usage()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
