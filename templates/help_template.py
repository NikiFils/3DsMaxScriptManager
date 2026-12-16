# -*- coding: utf-8 -*-
"""help_template.py — содержимое окна «Справка» без привязки к GUI.

ЭТО ОБРАЗЕЦ. Cline копирует файл в проект как `ui_help.py` (или вставляет
функции в точку входа) и правит только копию. Образец не меняется.

ТРИ СЛОЯ (как в about_template.py)
  1. данные — help_sections(), help_steps(), hotkeys(): только из `app_meta`;
  2. текст  — help_text(width): консоль, буфер обмена, проверка без GUI;
  3. показ  — show_help_tk(parent), show_help_flet(page), show_help_cli().

Проверка без GUI:  py -3 help_template.py
"""

from __future__ import annotations

import sys
import textwrap
from pathlib import Path


# ============================================================================
#  ПОИСК ФАЙЛА МЕТАДАННЫХ
# ============================================================================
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


meta = _load_meta()


def _v(name: str) -> str:
    """Значение поля метаданных строкой (нет поля — пусто)."""
    value = getattr(meta, name, "")
    if value is None:
        return ""
    return str(value).strip()


def _pairs(name: str) -> list[tuple[str, str]]:
    """Поле метаданных как список пар (подпись, значение)."""
    value = getattr(meta, name, None) or []
    rows = []
    for item in value:
        if isinstance(item, (list, tuple)) and len(item) >= 2:
            rows.append((str(item[0]).strip(), str(item[1]).strip()))
        elif item:
            rows.append((str(item).strip(), ""))
    return rows


# ============================================================================
#  СЛОЙ 1: ДАННЫЕ
# ============================================================================
def help_sections() -> list[tuple[str, str]]:
    """Постоянные блоки справки: что это, как начать, где данные, требования."""
    rows = [
        ("Что делает программа", _v("APP_DESCRIPTION")),
        ("Как запустить", _v("APP_START_HINT")),
        ("Настройки и логи", _v("APP_DATA_DIR_NOTE")),
        ("Платформа", _v("APP_PLATFORM")),
        ("Требования", _v("APP_REQUIREMENTS")),
    ]
    return [(label, value) for label, value in rows if value]


def help_steps() -> list[tuple[str, str]]:
    """Пошаговая инструкция: (шаг, пояснение)."""
    return _pairs("APP_HELP_STEPS")


def hotkeys() -> list[tuple[str, str]]:
    """Горячие клавиши: (клавиша, действие)."""
    return _pairs("APP_HOTKEYS")


def help_links() -> list[tuple[str, str]]:
    """Ссылки в конце справки: репозиторий, сайт, ошибки."""
    rows = [
        ("Репозиторий", _v("APP_REPO")),
        ("Сайт", _v("APP_SITE")),
        ("Ошибки", _v("APP_ISSUES")),
    ]
    return [(label, value) for label, value in rows if value]


# ============================================================================
#  СЛОЙ 2: ТЕКСТ
# ============================================================================
def _wrap(text: str, width: int, indent: str = "  ") -> list[str]:
    """Разбить текст по словам с отступом."""
    lines = []
    for paragraph in str(text or "").splitlines() or [""]:
        chunk = textwrap.wrap(paragraph.strip(), width=max(20, width - len(indent)))
        if not chunk:
            continue
        lines.extend(indent + line for line in chunk)
    return lines


def _rule(char: str = "=", width: int = 72) -> str:
    return char * width


def help_text(width: int = 72) -> str:
    """Окно «Справка» обычным текстом — для консоли, лога и буфера обмена."""
    name = _v("APP_NAME") or "Программа"
    out = [_rule("=", width), f"  {name} — справка", _rule("=", width), ""]

    for label, value in help_sections():
        out.append(f"{label}:")
        out.extend(_wrap(value, width))
        out.append("")

    steps = help_steps()
    if steps:
        out.append("Как пользоваться:")
        pad = max(len(step) for step, _ in steps)
        for step, note in steps:
            head = f"  {step.ljust(pad)}"
            if note:
                out.append(f"{head}  {note}")
            else:
                out.append(head)
        out.append("")

    keys = hotkeys()
    if keys:
        out.append("Горячие клавиши:")
        pad = max(len(key) for key, _ in keys)
        for key, action in keys:
            out.append(f"  {key.ljust(pad)}  {action}")
        out.append("")

    links = help_links()
    if links:
        out.append("Ссылки:")
        pad = max(len(label) for label, _ in links)
        for label, value in links:
            out.append(f"  {label.ljust(pad)} : {value}")
        out.append("")

    version = getattr(meta, "version_line", None)
    version = version() if callable(version) else _v("APP_VERSION")
    out.append(_rule("-", width))
    if version:
        out.append(f"  Версия программы: {version}")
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


def show_help_tk(parent=None):
    """Показать «Справку» окном Tk (тот же приём, что в about_template.py)."""
    import tkinter as tk
    from tkinter import scrolledtext, ttk

    own_root = None
    root = parent if parent is not None else getattr(tk, "_default_root", None)
    if root is None:
        own_root = tk.Tk()
        own_root.withdraw()
        root = own_root

    win = tk.Toplevel(root)
    win.title(f"Справка — {_v('APP_NAME') or 'Программа'}")
    win.transient(root)

    text = scrolledtext.ScrolledText(win, width=84, height=30, wrap="word")
    text.insert("1.0", help_text())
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


def show_help_flet(page):
    """Показать «Справку» диалогом Flet. page — объект страницы Flet.

    Моноширинный текст в прокручиваемом блоке: одинаково выглядит в светлой и
    тёмной теме и не требует вёрстки под каждый проект. Импорт flet — внутри.
    """
    import flet as ft

    body = ft.Column([
        ft.Text(help_text(width=64), size=12, font_family="Consolas",
                selectable=True),
    ], scroll=ft.ScrollMode.AUTO, tight=True)

    dlg = ft.AlertDialog(
        modal=True,
        title=ft.Text("Справка"),
        content=ft.Container(body, width=600, height=480, padding=4),
        actions=[ft.TextButton("OK", on_click=lambda e: _flet_close(page, dlg))],
    )
    _flet_open(page, dlg)


def show_help_cli() -> int:
    """Напечатать справку в стандартный вывод. Для консольных программ."""
    _ensure_utf8_stdout()
    print(help_text(), end="")
    return 0


if __name__ == "__main__":
    sys.exit(show_help_cli())

