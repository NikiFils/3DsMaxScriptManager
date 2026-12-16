# -*- coding: utf-8 -*-
"""about_template.py — содержимое окна «О программе» без привязки к GUI.

ЭТО ОБРАЗЕЦ. Cline копирует файл в проект как `ui_about.py` (или вставляет
нужные функции в точку входа) и правит только копию. Образец не меняется.

ТРИ СЛОЯ (данные переносимы, форма показа — нет)
  1. данные — about_sections(), about_features(), about_footer(): только чтение
     из `app_meta`, ни одного литерала названия/версии/автора;
  2. текст  — about_text(width): обычный текст; он же для консоли, буфера обмена
     и для самопроверки без GUI;
  3. показ  — show_about_tk(parent), show_about_flet(page), show_about_cli().

Если проект не GUI (утилита, служба, библиотека, веб-сервис) — берётся только
текстовый слой, а в отчёте §2 пишется, чем именно заменён диалог.

Проверка без GUI:  py -3 about_template.py
"""

from __future__ import annotations

import sys
import textwrap
from pathlib import Path


# ============================================================================
#  ПОИСК ФАЙЛА МЕТАДАННЫХ
# ============================================================================
def _load_meta():
    """Подключить метаданные: `app_meta.py` проекта, иначе — образец рядом.

    Пути ищутся вверх от файла, поэтому модуль работает и из корня проекта, и
    из папки `templates\\` внутри набора (там `app_meta.py` ещё нет).
    """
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


meta = _load_meta()


def _v(name: str) -> str:
    """Значение поля метаданных строкой (нет поля — пусто)."""
    value = getattr(meta, name, "")
    if value is None:
        return ""
    return str(value).strip()


def _list(name: str) -> list:
    """Значение поля метаданных списком (нет поля — пустой список)."""
    value = getattr(meta, name, None)
    if not value:
        return []
    if isinstance(value, (list, tuple)):
        return list(value)
    return [str(value)]


# ============================================================================
#  СЛОЙ 1: ДАННЫЕ
# ============================================================================
def about_sections() -> list[tuple[str, str]]:
    """Блоки «подпись — значение»: версия, автор, права, требования."""
    rows = [
        ("Версия", _version_line()),
        ("Автор", _v("APP_AUTHOR")),
        ("Копирайт", meta.copyright() if hasattr(meta, "copyright") else ""),
        ("Лицензия", self_license()),
        ("Платформа", _v("APP_PLATFORM")),
        ("Требования", _v("APP_REQUIREMENTS")),
    ]
    return [(label, value) for label, value in rows if value]


def _version_line() -> str:
    """Версия строкой: через `version_line()` метаданных, иначе сама версия."""
    if hasattr(meta, "version_line"):
        return str(meta.version_line()).strip()
    return _v("APP_VERSION")


def self_license() -> str:
    """Лицензия с ссылкой, если ссылка задана: «MIT (https://…)»."""
    name = _v("APP_LICENSE")
    url = _v("APP_LICENSE_URL")
    if name and url:
        return f"{name} ({url})"
    return name or url


def about_features() -> list[str]:
    """Список возможностей программы (может быть пустым)."""
    return [str(item) for item in _list("APP_FEATURES")]


def about_footer() -> list[tuple[str, str]]:
    """Ссылки: репозиторий, сайт, сообщения об ошибках, e-mail. Пустые не попадают."""
    rows = [
        ("Репозиторий", _v("APP_REPO")),
        ("Сайт", _v("APP_SITE")),
        ("Ошибки", _v("APP_ISSUES")),
        ("E-mail", _v("APP_EMAIL")),
    ]
    return [(label, value) for label, value in rows if value]


# ============================================================================
#  СЛОЙ 2: ТЕКСТ
# ============================================================================
def _wrap(text: str, width: int, indent: str = "  ") -> list[str]:
    """Разбить текст по словам с отступом; пустой текст — пустой список."""
    lines = []
    for paragraph in str(text or "").splitlines() or [""]:
        chunk = textwrap.wrap(paragraph.strip(), width=max(20, width - len(indent)))
        if not chunk:
            continue
        lines.extend(indent + line for line in chunk)
    return lines


def _rule(char: str = "=", width: int = 72) -> str:
    return char * width


def about_text(width: int = 72) -> str:
    """Окно «О программе» обычным текстом — для консоли, лога и буфера обмена."""
    name = _v("APP_NAME") or "Программа"
    head = f"  {name}"
    version = _version_line()
    if version:
        head += f" — {version}"
    out = [_rule("=", width), head]
    tagline = _v("APP_TAGLINE")
    if tagline:
        out.append(f"  {tagline}")
    out.append(_rule("=", width))
    out.append("")

    description = _v("APP_DESCRIPTION")
    if description:
        out.append("О программе:")
        out.extend(_wrap(description, width))
        out.append("")

    features = about_features()
    if features:
        out.append("Возможности:")
        out.extend(f"  • {item}" for item in features)
        out.append("")

    sections = about_sections()
    if sections:
        out.append("Подробности:")
        pad = max(len(label) for label, _ in sections)
        out.extend(f"  {label.ljust(pad)} : {value}" for label, value in sections)
        out.append("")

    footer = about_footer()
    if footer:
        out.append("Ссылки:")
        pad = max(len(label) for label, _ in footer)
        out.extend(f"  {label.ljust(pad)} : {value}" for label, value in footer)
        out.append("")

    note = _v("APP_DATA_DIR_NOTE")
    out.append(_rule("-", width))
    if note:
        out.append(f"  Настройки и логи: {note}")
    return "\n".join(out).rstrip() + "\n"


# ============================================================================
#  СЛОЙ 3: ПОКАЗ
# ============================================================================
def _ensure_utf8_stdout() -> None:
    """Кириллица в консоли Windows: переключить потоки в UTF-8, если можем."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def show_about_tk(parent=None):
    """Показать «О программе» окном Tk.

    parent — существующий Tk/Toplevel (окно программы) или None. Если Tk ещё не
    запущен, создаётся своё скрытое окно и закрывается после диалога. Импорт
    tkinter — внутри функции: проект без Tk этим файлом не ломается.
    """
    import tkinter as tk
    from tkinter import scrolledtext, ttk

    own_root = None
    root = parent if parent is not None else getattr(tk, "_default_root", None)
    if root is None:
        own_root = tk.Tk()
        own_root.withdraw()
        root = own_root

    win = tk.Toplevel(root)
    win.title(f"О программе — {_v('APP_NAME') or 'Программа'}")
    win.transient(root)

    text = scrolledtext.ScrolledText(win, width=80, height=26, wrap="word")
    text.insert("1.0", about_text())
    text.configure(state="disabled")
    text.pack(fill="both", expand=True, padx=8, pady=(8, 0))
    ttk.Button(win, text="OK", command=win.destroy).pack(pady=8)

    win.grab_set()
    win.focus_set()
    win.wait_window()

    if own_root is not None:
        own_root.destroy()


def _flet_open(page, dlg) -> None:
    """Показать диалог Flet: 1.x — page.show_dialog(), 0.x — page.dialog + open."""
    show = getattr(page, "show_dialog", None)
    if callable(show):
        try:
            show(dlg)
            return
        except Exception:
            pass
    try:
        page.dialog = dlg
        dlg.open = True
        page.update()
    except Exception:
        pass


def _flet_close(page, dlg) -> None:
    """Закрыть именно переданный диалог (не верхний в стеке)."""
    pop = getattr(page, "pop_dialog", None)
    if callable(pop):
        try:
            pop()
            return
        except Exception:
            pass
    try:
        dlg.open = False
        page.update()
    except Exception:
        pass


def show_about_flet(page):
    """Показать «О программе» диалогом Flet. page — объект страницы Flet.

    Используется минимальный API (AlertDialog, Text, Row, Column, Container):
    остальное дописывается по месту. Импорт flet — внутри функции.
    """
    import flet as ft

    header = ft.Column([
        ft.Text(_v("APP_NAME") or "Программа", size=20, weight=ft.FontWeight.BOLD),
        ft.Text(_version_line(), size=11),
        ft.Text(_v("APP_TAGLINE"), size=12, italic=True) if _v("APP_TAGLINE") else ft.Text(""),
    ], spacing=2, tight=True)

    blocks: list = [header]
    description = _v("APP_DESCRIPTION")
    if description:
        blocks.append(ft.Text(description, size=12, selectable=True))

    features = about_features()
    if features:
        blocks.append(ft.Text("Возможности:", size=12, weight=ft.FontWeight.BOLD))
        for item in features:
            blocks.append(ft.Row([
                ft.Text("•", size=12),
                ft.Text(item, size=12, selectable=True),
            ], spacing=8, tight=True))

    sections = about_sections()
    footer = about_footer()
    for label, value in list(sections) + list(footer):
        blocks.append(ft.Text(f"{label}: {value}", size=11, selectable=True))

    body = ft.Column(blocks, scroll=ft.ScrollMode.AUTO, tight=True, spacing=6)
    dlg = ft.AlertDialog(
        modal=True,
        title=ft.Text("О программе"),
        content=ft.Container(body, width=560, height=440, padding=4),
        actions=[ft.TextButton("OK", on_click=lambda e: _flet_close(page, dlg))],
    )
    _flet_open(page, dlg)


def show_about_cli() -> int:
    """Напечатать «О программе» в стандартный вывод. Для консольных программ."""
    _ensure_utf8_stdout()
    print(about_text(), end="")
    return 0


if __name__ == "__main__":
    sys.exit(show_about_cli())

