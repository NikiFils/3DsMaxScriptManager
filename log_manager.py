"""Логи программы: дописывание без потери истории и ротация по размеру (B23-остаток, §14).

Ядро без Qt.

Каталог данных — `%LOCALAPPDATA%\\AutoDeploy`: это профиль пользователя
(`C:\\Users\\<пользователь>\\AppData\\Local`), там же лежат `registry.json` и папка
`DropToMax` (§8/§9), поэтому имя «AutoDeploy» оставлено ради совместимости; каталог
переопределяется переменной окружения `3DSM_DATA_DIR` (перенос/тесты).

Логи вынесены в подпапку `logs` рядом с данными: `%LOCALAPPDATA%\\AutoDeploy\\logs`.

Вместо `clear_logs()` (усечение при каждом старте) — `append_marker`: новая сессия
дописывается разделителем, старые записи остаются. Ротация по размеру: файл
≥ `MAX_LOG_BYTES` (1 МиБ) → `install_log.txt` → `install_log.txt.1` → … →
`install_log.txt.<LOG_BACKUPS>` (3 копии), самый старый удаляется.
"""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import Optional

DATA_DIR_ENV = "3DSM_DATA_DIR"
DATA_DIR_NAME = "AutoDeploy"
LOGS_SUBDIR = "logs"
MAX_LOG_BYTES = 1024 * 1024
LOG_BACKUPS = 3


def data_dir() -> Path:
    """Каталог данных и логов: `3DSM_DATA_DIR` или `%LOCALAPPDATA%\\AutoDeploy`."""
    override = os.environ.get(DATA_DIR_ENV)
    if override:
        return Path(override)
    local = os.environ.get("LOCALAPPDATA")
    base = Path(local) if local else Path.home() / "AppData" / "Local"
    return base / DATA_DIR_NAME


def log_dir() -> Path:
    """Каталог логов: подпапка `logs` каталога данных (профиль пользователя)."""
    return data_dir() / LOGS_SUBDIR


def _size(path: Path) -> int:
    try:
        return path.stat().st_size
    except OSError:
        return 0


def rotate(path: Path, max_bytes: int = MAX_LOG_BYTES,
           backups: int = LOG_BACKUPS) -> Optional[Path]:
    """Прокрутить файл, если он ≥ `max_bytes`. Возвращает архив (`.1`) или `None`."""
    path = Path(path)
    if backups <= 0 or _size(path) < max_bytes:
        return None
    oldest = path.with_name(f"{path.name}.{backups}")
    try:
        if oldest.exists():
            oldest.unlink()
        for index in range(backups - 1, 0, -1):
            source = path.with_name(f"{path.name}.{index}")
            if source.exists():
                os.replace(source, path.with_name(f"{path.name}.{index + 1}"))
        archive = path.with_name(f"{path.name}.1")
        os.replace(path, archive)
        return archive
    except OSError:
        return None


def append(path: Path, text: str, max_bytes: int = MAX_LOG_BYTES,
           backups: int = LOG_BACKUPS) -> bool:
    """Дописать в лог, не стирая старое; при переполнении — ротация. Ошибки не роняют программу."""
    path = Path(path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        rotate(path, max_bytes, backups)
        with open(path, "a", encoding="utf-8") as f:
            f.write(text)
        return True
    except OSError:
        return False


def session_marker(title: str = "НОВАЯ СЕССИЯ",
                   when: Optional[datetime] = None) -> str:
    """Разделитель сессии (как старый заголовок `clear_logs`, но без усечения файла)."""
    ts = (when or datetime.now()).strftime("%Y-%m-%d %H:%M:%S")
    return f"=== {title}: {ts} ===\n{'=' * 60}\n"


def append_marker(path: Path, title: str = "НОВАЯ СЕССИЯ",
                  when: Optional[datetime] = None,
                  max_bytes: int = MAX_LOG_BYTES, backups: int = LOG_BACKUPS) -> bool:
    """Дописать разделитель новой сессии; если файл не пуст — сначала пустая строка."""
    path = Path(path)
    marker = session_marker(title, when)
    if _size(path) > 0:
        marker = "\n" + marker
    return append(path, marker, max_bytes, backups)
