"""Настройки интерфейса программы (§29): подсказки (tooltip) и ширины колонок. Ядро без Qt.

Файл — `<каталог данных>\\ui_settings.json`; каталог данных тот же, что у
`registry.json` (`%LOCALAPPDATA%\\AutoDeploy`, переопределяется `3DSM_DATA_DIR`),
поэтому настройка переживает перезапуск и переносится вместе с данными.

Формат (один файл на всё):

    {"tooltips": true, "columns": {"report": [220, 100, 380, 280], ...},
     "sort": {"report": {"key": "name", "descending": false}, ...}}

`sort` (§33) — выбранная сортировка таблицы: ключ и направление (↑/↓).

Тот же файл читает лаунчер (`launcher.pyw`) — у него свой мини-читатель (лаунчер
работает без `deployer\\`, только stdlib + tkinter), поэтому имена ключей и
таблиц общие: `report`, `installed`, `env`, `scene`, `health`, `estimate`,
`launcher_packages`.

Ничего не бросает наружу: нет файла / битый JSON / нет прав — значения по
умолчанию (`DEFAULT_TOOLTIPS`, пустой список ширин).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from . import log_manager

SETTINGS_NAME = "ui_settings.json"
KEY_TOOLTIPS = "tooltips"
KEY_COLUMNS = "columns"
KEY_SORT = "sort"                        # §33: выбранная сортировка таблиц
DEFAULT_TOOLTIPS = True
# Разумный предел ширины колонки (защита от мусора в файле настроек)
MAX_WIDTH = 4000
# Имена таблиц (общие с лаунчером)
TABLE_REPORT = "report"
TABLE_INSTALLED = "installed"
TABLE_ENV = "env"
TABLE_SCENE = "scene"
TABLE_HEALTH = "health"
TABLE_ESTIMATE = "estimate"
TABLE_LAUNCHER = "launcher_packages"


def settings_path(data_dir: Any = None) -> Path:
    """Путь к `ui_settings.json` (`data_dir` — подмена каталога данных в тестах)."""
    base = Path(data_dir) if data_dir is not None else log_manager.data_dir()
    return base / SETTINGS_NAME


def load(path: Any = None) -> Dict[str, Any]:
    """Прочитать настройки интерфейса (нет файла / битый JSON — пустой словарь)."""
    file_path = Path(path) if path is not None else settings_path()
    try:
        data = json.loads(file_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save(data: Dict[str, Any], path: Any = None) -> bool:
    """Записать настройки интерфейса целиком (ошибка записи — False, не исключение)."""
    file_path = Path(path) if path is not None else settings_path()
    try:
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                             encoding="utf-8")
        return True
    except OSError:
        return False


def tooltips_enabled(path: Any = None) -> bool:
    """Показывать подсказки? По умолчанию — да."""
    value = load(path).get(KEY_TOOLTIPS, DEFAULT_TOOLTIPS)
    return bool(value) if isinstance(value, (bool, int)) else DEFAULT_TOOLTIPS


def set_tooltips(enabled: bool, path: Any = None) -> bool:
    """Запомнить «Показывать подсказки» (остальные ключи файла сохраняются)."""
    file_path = Path(path) if path is not None else settings_path()
    data = load(file_path)
    data[KEY_TOOLTIPS] = bool(enabled)
    return save(data, file_path)


def normalize_widths(widths: Any) -> List[int]:
    """Ширины колонок → список целых в разумных пределах (0 и мусор отбрасываются)."""
    out: List[int] = []
    if not isinstance(widths, (list, tuple)):
        return out
    for value in widths:
        try:
            width = int(value)
        except (TypeError, ValueError):
            width = 0
        out.append(width if 0 < width <= MAX_WIDTH else 0)
    return out


def column_widths(key: str, path: Any = None) -> List[int]:
    """Сохранённые ширины колонок таблицы `key` (пусто — брать значения по умолчанию)."""
    columns = load(path).get(KEY_COLUMNS)
    if not isinstance(columns, dict):
        return []
    return normalize_widths(columns.get(str(key)))


def set_column_widths(key: str, widths: Sequence[int], path: Any = None) -> bool:
    """Запомнить ширины колонок таблицы `key` (остальные таблицы и ключи не трогаются)."""
    file_path = Path(path) if path is not None else settings_path()
    data = load(file_path)
    columns = data.get(KEY_COLUMNS)
    if not isinstance(columns, dict):
        columns = {}
    columns[str(key)] = normalize_widths(list(widths))
    data[KEY_COLUMNS] = columns
    return save(data, file_path)


def table_sort(key: str, path: Any = None) -> Dict[str, Any]:
    """§33: выбранная сортировка таблицы — `{"key": "name", "descending": false}` или `{}`."""
    sort = load(path).get(KEY_SORT)
    if not isinstance(sort, dict):
        return {}
    entry = sort.get(str(key))
    if not isinstance(entry, dict):
        return {}
    result: Dict[str, Any] = {}
    if isinstance(entry.get("key"), str):
        result["key"] = entry["key"]
    if isinstance(entry.get("descending"), (bool, int)):
        result["descending"] = bool(entry["descending"])
    return result


def set_table_sort(key: str, sort_key: Any, descending: bool = False,
                   path: Any = None) -> bool:
    """§33: запомнить сортировку таблицы `key` (остальные таблицы и ключи не трогаются)."""
    file_path = Path(path) if path is not None else settings_path()
    data = load(file_path)
    sort = data.get(KEY_SORT)
    if not isinstance(sort, dict):
        sort = {}
    sort[str(key)] = {"key": str(sort_key or ""), "descending": bool(descending)}
    data[KEY_SORT] = sort
    return save(data, file_path)
