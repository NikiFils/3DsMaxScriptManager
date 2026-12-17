"""Реестр установленного (`registry.json`): чтение, атомарная запись, новый формат (§8, B23-часть).

Модуль без Qt: импортируется и тестируется headless.

Формат записи (`registry.json` — словарь `имя|версия -> запись`):

    {
      "sEdge.mcr|2014": {
        "type": "macro",                       # script | macro | plugin | mzp
        "path": "...\\usermacros\\sEdge.mcr",   # главный путь (как было до §8)
        "paths": ["...\\usermacros\\sEdge.mcr"],  # все установленные пути (§8)
        "version": "2014",
        "date": "2026-04-22 12:05:28",
        "origin": "own"                        # own — установлено программой
      }
    }

Старый формат (без `paths` / `origin`, 15 записей) читается как есть: `normalize_entry`
дополняет запись в памяти, файл при чтении не переписывается. Запись на диск — атомарная:
временный файл рядом + `os.replace`.
"""
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

REGISTRY_FILENAME = "registry.json"
OWN_ORIGIN = "own"
FOREIGN_ORIGIN = "foreign"


def default_registry_file() -> Path:
    """Путь реестра по умолчанию: `%LOCALAPPDATA%\\AutoDeploy\\registry.json` (как в `main.pyw`)."""
    return Path(os.environ["LOCALAPPDATA"]) / "AutoDeploy" / REGISTRY_FILENAME


def _norm(path: Any) -> str:
    """Нормализованный ключ пути для сравнения (регистр/слэши не важны)."""
    return os.path.normcase(os.path.normpath(str(path))) if path else ""


def load(file: Path) -> Dict[str, Any]:
    """Прочитать реестр. Нет файла / битый JSON — пустой словарь (поведение как до §8)."""
    try:
        with open(file, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def save(file: Path, data: Dict[str, Any]) -> bool:
    """Атомарная запись реестра: временный файл в той же папке + `os.replace` (B23-часть)."""
    file = Path(file)
    file.parent.mkdir(parents=True, exist_ok=True)
    tmp = file.with_name(f"{file.name}.{os.getpid()}.tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.flush()
            try:
                os.fsync(f.fileno())
            except OSError:
                pass
        os.replace(tmp, file)
        return True
    except Exception:
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass
        raise


def normalize_entry(entry: Dict[str, Any]) -> Dict[str, Any]:
    """Привести запись реестра к формату §8 (не меняя исходный словарь).

    Старый формат: `type`, `path`, `version`, `date` → `paths = [path]`, `origin = "own"`.
    """
    if not isinstance(entry, dict):
        return {"type": "unknown", "path": "", "paths": [], "version": "", "date": "", "origin": OWN_ORIGIN}
    normalized = dict(entry)
    paths = entry.get("paths")
    if isinstance(paths, (list, tuple)) and paths:
        normalized["paths"] = [str(p) for p in paths if p]
    else:
        single = entry.get("path")
        normalized["paths"] = [str(single)] if single else []
    normalized.setdefault("path", normalized["paths"][0] if normalized["paths"] else "")
    normalized.setdefault("type", "unknown")
    normalized.setdefault("version", "")
    normalized.setdefault("date", "")
    normalized["origin"] = entry.get("origin") or OWN_ORIGIN
    return normalized


def entry_paths(entry: Dict[str, Any]) -> List[Path]:
    """Все пути записи реестра (старый и новый формат) как `Path`."""
    return [Path(p) for p in normalize_entry(entry).get("paths", []) if p]


def registry_paths(registry: Dict[str, Any]) -> set:
    """Множество нормализованных путей всех записей — «своё» для скана (B17)."""
    known = set()
    for entry in registry.values():
        for path in entry_paths(entry):
            known.add(_norm(path))
    return known


def key_for(name: str, version: str) -> str:
    """Ключ реестра: `<имя>|<версия>` (как было до §8)."""
    return f"{name}|{version}"


def add(file: Path, name: str, ftype: str, registry_path: Any, version: str,
        paths: Optional[Iterable[Any]] = None, origin: str = OWN_ORIGIN) -> str:
    """Добавить/обновить запись: главный путь + список установленных путей (§8)."""
    registry = load(file)
    key = key_for(name, version)
    all_paths = [str(p) for p in (paths or []) if p]
    main_path = str(registry_path) if registry_path is not None else (all_paths[0] if all_paths else "")
    if main_path and main_path not in all_paths:
        all_paths.insert(0, main_path)
    registry[key] = {
        "type": ftype,
        "path": main_path,
        "paths": all_paths,
        "version": version,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "origin": origin or OWN_ORIGIN,
    }
    save(file, registry)
    return key


def remove(file: Path, key: str) -> bool:
    """Удалить запись по ключу. `True` — если запись была."""
    registry = load(file)
    if key in registry:
        del registry[key]
        save(file, registry)
        return True
    return False


def is_installed(file: Path, filename: str, version: str) -> bool:
    """Есть ли запись `filename|version` в реестре."""
    return key_for(filename, version) in load(file)


def remove_keys_for_paths(file: Path, paths: Iterable[Any]) -> List[str]:
    """Убрать записи реестра, чьи пути попали в `paths` (удалено при чистке «чужого»)."""
    doomed = {_norm(p) for p in paths if p}
    if not doomed:
        return []
    registry = load(file)
    keys = [key for key, entry in registry.items()
            if any(_norm(p) in doomed for p in entry_paths(entry))]
    for key in keys:
        del registry[key]
    if keys:
        save(file, registry)
    return keys


def has_entry(file: Path, name: str, version: str) -> Tuple[bool, Dict[str, Any]]:
    """Проверка для техпроверки после установки: запись есть + её нормализованный вид."""
    entry = load(file).get(key_for(name, version))
    return (entry is not None), normalize_entry(entry or {})
