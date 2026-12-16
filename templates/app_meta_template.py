# -*- coding: utf-8 -*-
"""app_meta_template.py — единственный источник данных о программе.

ЭТО ОБРАЗЕЦ. Cline копирует файл в корень проекта как `app_meta.py` (или
вставляет блок констант в точку входа) и заполняет значения. Сам образец
не правится и не удаляется.

ПРАВИЛА
  * Название, версия, автор, лицензия и ссылки живут ТОЛЬКО здесь. В диалогах,
    docstring, README и сборщике литералов быть не должно — они читают эти
    константы.
  * APP_VERSION МЕНЯЕТ ТОЛЬКО ЗАКАЗЧИК. Cline не поднимает версию никогда:
    нужна новая — рекомендация в отчёт (§5) и в NEXT_ACTION, правку делает
    человек.
  * Автор по умолчанию — NikiFils (`APP_AUTHOR`). Другое имя ставится только по
    прямому указанию Заказчика.
  * Чего не знаешь — оставь пустую строку и допиши имя поля в TODO. Лицензию и
    ссылки не выдумывать.
"""

# ============================================================================
#  ОСНОВНОЕ
# ============================================================================
APP_NAME         = "Название программы"
APP_VERSION      = "1.0"          # ВЕРСИЮ МЕНЯЕТ ТОЛЬКО ЗАКАЗЧИК
APP_VERSION_DATE = ""             # дата версии, ДД.ММ.ГГГГ (пусто — не показывать)
APP_TAGLINE      = "Короткая строка о программе"
APP_DESCRIPTION  = "Одно-два предложения: что делает программа и для кого."

# ============================================================================
#  АВТОР И ПРАВА
# ============================================================================
APP_AUTHOR       = "NikiFils"     # автор по умолчанию
APP_EMAIL        = ""
APP_YEAR         = "2026"         # текущий год
APP_LICENSE      = "MIT"
APP_LICENSE_URL  = ""

# ============================================================================
#  ССЫЛКИ (пустая строка — не показывать)
# ============================================================================
APP_REPO         = ""
APP_ISSUES       = ""
APP_SITE         = ""

# ============================================================================
#  ТРЕБОВАНИЯ И ДАННЫЕ ПОЛЬЗОВАТЕЛЯ
# ============================================================================
APP_PLATFORM      = "Windows 10/11"
APP_REQUIREMENTS  = "Python 3.10+"
APP_DATA_DIR_NOTE = ""            # где настройки и логи, например: %APPDATA%\Имя
APP_START_HINT    = ""            # как запустить, например: "py -3 main.pyw"

# ============================================================================
#  СОДЕРЖИМОЕ ОКОН (списки; пустой список — раздел в окне не показывается)
# ============================================================================
APP_FEATURES = [
    "Что умеет программа — пункт 1",
    "Что умеет программа — пункт 2",
]

# Горячие клавиши: (клавиша, действие)
APP_HOTKEYS = [
    ("F5", "старт обработки"),
]

# Пошаговая инструкция: (шаг, пояснение)
APP_HELP_STEPS = [
    ("1. Первый шаг", "что нажать и что выбрать"),
]


# ============================================================================
#  СЛУЖЕБНОЕ — обычно не правится
# ============================================================================
# Поля, которых Заказчик ещё не дал. Cline дописывает сюда имена, а не выдумывает.
TODO = ["APP_REPO", "APP_DATA_DIR_NOTE"]

# Значения из образца: validate() сообщает о них как о незаполненных.
_PLACEHOLDERS = {
    "",
    "Название программы",
    "Короткая строка о программе",
    "Одно-два предложения: что делает программа и для кого.",
    "Что умеет программа — пункт 1",
    "Что умеет программа — пункт 2",
    "что нажать и что выбрать",
}

__version__ = APP_VERSION
__author__  = APP_AUTHOR
__license__ = APP_LICENSE


def copyright() -> str:
    """Строка копирайта: «© 2026 Автор». Пустые части не подставляются."""
    author = (APP_AUTHOR or "").strip()
    year = (APP_YEAR or "").strip()
    if not author and not year:
        return ""
    if not author:
        return f"© {year}"
    if not year:
        return f"© {author}"
    return f"© {year} {author}"


def version_line() -> str:
    """Версия для окон: «1.0» или «1.0 (11.12.2026)», если дата задана."""
    date = (APP_VERSION_DATE or "").strip()
    return f"{APP_VERSION} ({date})" if date else str(APP_VERSION)


def is_filled(value) -> bool:
    """True, если значение задано и не является заглушкой образца."""
    if value is None:
        return False
    if isinstance(value, (list, tuple)):
        return len(value) > 0
    text = str(value).strip()
    return text not in _PLACEHOLDERS


def validate() -> list[str]:
    """Список проблем в метаданных. Пустой список — всё заполнено.

    Ошибкой считается и незаполненное поле-заглушка, и забытый TODO: окно
    «О программе» с выдуманным автором хуже, чем окно с честным «не указан».
    Одно поле сообщается один раз, даже если оно и пустое, и в TODO.
    """
    problems: list[str] = []
    reported: set[str] = set()

    def bad(field: str, text: str) -> None:
        if field in reported:
            return
        reported.add(field)
        problems.append(text)

    if not is_filled(APP_NAME):
        bad("APP_NAME", "APP_NAME не заполнено")

    version = str(APP_VERSION or "").strip()
    if not version:
        bad("APP_VERSION", "APP_VERSION не заполнено")
    elif not all(part.isdigit() for part in version.split(".") if part != ""):
        bad("APP_VERSION",
            f"APP_VERSION «{version}» не похоже на номер версии (ожидается 1.0 или 1.0.3)")

    for field in ("APP_AUTHOR", "APP_LICENSE"):
        if not is_filled(globals().get(field)):
            bad(field, f"{field} не заполнено")

    for field in TODO:
        bad(field, f"{field} — в TODO, данных от Заказчика нет")

    if not is_filled(APP_FEATURES):
        bad("APP_FEATURES",
            "APP_FEATURES пуст: окно «О программе» останется без списка возможностей")

    return problems


if __name__ == "__main__":
    import sys

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    print(f"{APP_NAME} — {version_line()}")
    print(f"Автор: {APP_AUTHOR or '—'} | Лицензия: {APP_LICENSE or '—'} | "
          f"Копирайт: {copyright() or '—'}")
    problems = validate()
    print("Проблемы метаданных: нет" if not problems
          else "Проблемы метаданных:\n  - " + "\n  - ".join(problems))
