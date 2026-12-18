"""§33: сортировка таблиц по смыслу — числа, версии, даты, статусы. Ядро без Qt.

Строковая сортировка путает «10» и «2», «6.9» и «6.10», «2026-12-8» и «2026-12-18».
Здесь один ключ `natural_key` разбирает текст на числа и слова: числа сравниваются
как числа, текст — без регистра, поэтому даты `ГГГГ-ММ-ДД ЧЧ:ММ`, версии и имена
с номерами выстраиваются правильно.

API:
* `natural_key(value)` — естественный ключ (числа — числами, текст — без регистра);
* `text_key(value)` — ключ «просто текст без регистра» (имя, тип, вендор);
* `date_key(value)` / `version_key(value)` — числа из строки (даты, версии);

Ключи сравнимы между собой только внутри одного вида ключа — так их и используют.
"""
from __future__ import annotations

import re
from typing import Any, Tuple

_DIGITS_RE = re.compile(r"(\d+)")
_MAX_PARTS = 6


def natural_key(value: Any) -> Tuple[Tuple[int, int, str], ...]:
    """Естественный ключ сортировки: числа — как числа, текст — без регистра.

    `'10' > '2'`, `'6.10' > '6.9'`, `'2026-12-18 10:00' > '2026-12-8 09:00'`;
    пустое значение — `()` (идёт первым при возрастанию).
    """
    text = str(value if value is not None else "").strip().lower()
    if not text:
        return ()
    parts = []
    for chunk in _DIGITS_RE.split(text):
        if not chunk:
            continue
        if chunk.isdigit():
            parts.append((0, int(chunk), ""))
        else:
            parts.append((1, 0, chunk))
    return tuple(parts)


def text_key(value: Any) -> str:
    """Ключ сортировки по тексту без регистра (имя, тип, вендор)."""
    return str(value if value is not None else "").strip().lower()


def numbers_key(value: Any) -> Tuple[int, ...]:
    """Числа из строки по порядку: `'2026-12-18 10:00'` → (2026, 12, 18, 10, 0)."""
    return tuple(int(chunk) for chunk in _DIGITS_RE.findall(str(value or ""))[:_MAX_PARTS])


# Даты и версии — одни и те же числа; отдельные имена нужны для читаемости вызовов.
date_key = numbers_key
version_key = numbers_key
