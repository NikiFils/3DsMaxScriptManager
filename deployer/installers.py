"""Контракт обработчиков установки (§7, B15 / B22 / B24) и удаления (§8).

Ядро без Qt: модуль импортируется и тестируется headless, без PySide6.
Контракт: `can_handle(file) -> float` (0.0 … 1.0 — уверенность),
`install(file, target) -> Report` и `uninstall(record, targets) -> Report` (§8).
Выбор — `max(confidence)` с порогом 0.5, иначе `UnknownInstaller`; при `ok=False`
у лучшего кандидата — fallback-цепочка по остальным кандидатам с
`confidence >= 0.3` (каждый пробуется не больше раза).

§9 (B15): `DluInstaller` — `.dlu/.dlt/.flt`: если рядом есть `PackageContents.xml`,
пакет ставится целиком в `ApplicationPlugins` (ProgramData → Program Files → %APPDATA%
по доступности), иначе — в `plugins` выбранной версии Max.

§23 (B28): к тем же расширениям добавлены `.dlo/.dlr/.dle/.dla/.gup` (плагины MAXtoA,
CivilView, V-Ray; `.gup` — GUP-плагины Max) — обработка та же: пакет с `PackageContents.xml`
→ `ApplicationPlugins`, иначе — `plugins`.

§25 (B27): `.py` по-прежнему копируется в `scripts`, но теперь рядом создаётся `.mcr`-обёртка
в `usermacros`: `macroScript … python.ExecuteFile "<абсолютный путь .py>"`. Запускать `.py`
через `fileIn` нельзя (B24), а `python.ExecuteFile` — штатная команда MAXScript для запуска
Python-файла Python-хостом 3ds Max (есть в Max с Python; 2022/2024 — да). Живьём в 3ds Max
не проверялось (нет лицензии) — см. отчёт §25.

§8: `InstallRecord` (запись реестра в едином виде), `uninstall_file`/`uninstall_record`
(удаление «своего»: файлы, `.mcr`-обёртка, Startup-лаунчеры) и `verify_install`
(техническая проверка после установки без 3ds Max). Удаление — только внутри
стандартных папок 3ds Max: корень Max (`3dsmax.exe`) и чужие пути не трогаются.

Пути, папки и имена — как в `InstallWorker` до §7: поведение для
`.ms/.mse/.py/.mcr/.mzp/.dll/.dlm` не меняется.

§32: `where_to_find` — памятка «где искать в Max» по типу файла (`Customize → Customize User
Interface → Category «AutoDeploy»` для наших `.mcr`-обёрток, `Plug-in Manager` для плагинов);
`build_notification_script`/`write_notification` — плашка `AutoDeploy_Notification_<ts>.ms`
в `Startup` без `local` верхнего уровня (баг «Compile error: no local declarations at top
level»); `is_broken_notification`/`remove_broken_notifications` — убрать сломанные плашки.
"""
from __future__ import annotations

import os
import re
import shutil
import tempfile
import zipfile
import zlib
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from . import registry_store
# §9: манифест пакета (`PackageContents.xml`) — общий разбор с анализом совместимости
from . import compat

# Порог выбора обработчика и порог допуска к повторной попытке (fallback)
CONFIDENCE_THRESHOLD = 0.5
FALLBACK_THRESHOLD = 0.3

# Сколько байт файла читаем для оценки содержимого (macroScript, pymxs, …)
CONTENT_PEEK_BYTES = 64 * 1024


@dataclass(frozen=True)
class Target:
    """Куда ставить: то, что `MaxDetector` отдаёт словарём версии."""
    version: str = ""
    root: Optional[Path] = None
    scripts: Optional[Path] = None
    plugins: Optional[Path] = None
    usermacros: Optional[Path] = None
    startup: Optional[Path] = None
    scripts_user: Optional[Path] = None
    language: str = "ENU"

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Target":
        def as_path(key: str) -> Optional[Path]:
            value = data.get(key)
            return Path(value) if value else None

        return cls(
            version=str(data.get("version") or ""),
            root=as_path("root"),
            scripts=as_path("scripts"),
            plugins=as_path("plugins"),
            usermacros=as_path("usermacros"),
            startup=as_path("startup"),
            scripts_user=as_path("scripts_user"),
            language=str(data.get("language") or "ENU"),
        )


@dataclass(frozen=True)
class Report:
    """Результат установки одного файла."""
    source: Path
    handler: str                    # имя обработчика
    kind: str                       # script | macro | plugin | MZP-архив | unknown
    dest: List[Path] = field(default_factory=list)   # куда реально легло (0..N файлов)
    ok: bool = False
    message: str = ""               # причина ошибки / примечание
    needs_restart: bool = False     # нужен ли перезапуск Max (Startup-скрипт)
    dest_dir: Optional[Path] = None # папка для колонки «Куда установлено»
    registry_type: str = ""         # тип для registry.json: script | macro | plugin | mzp
    registry_path: Optional[Path] = None  # что пишем в поле path реестра
    logs: List[str] = field(default_factory=list)  # строки в «Журнал»


@dataclass(frozen=True)
class InstallRecord:
    """Запись реестра в едином виде: старый формат (`path`) и новый (`paths`, §8)."""
    key: str = ""
    name: str = ""
    type: str = ""
    version: str = ""
    paths: Tuple[Path, ...] = ()
    origin: str = "own"
    date: str = ""

    @classmethod
    def from_registry(cls, key: str, entry: Optional[Dict[str, Any]]) -> "InstallRecord":
        """Собрать запись из `registry.json`: ключ `имя|версия`, `paths` или старый `path`."""
        data = entry if isinstance(entry, dict) else {}
        name = key.split("|")[0] if key else str(data.get("name", "") or "")
        version = str(data.get("version") or (key.split("|", 1)[1] if "|" in key else ""))
        raw_paths = data.get("paths")
        if not isinstance(raw_paths, (list, tuple)) or not raw_paths:
            raw_paths = [data["path"]] if data.get("path") else []
        return cls(key=key, name=name, type=str(data.get("type", "") or ""), version=version,
                   paths=tuple(Path(p) for p in raw_paths if p),
                   origin=str(data.get("origin") or registry_store.OWN_ORIGIN),
                   date=str(data.get("date", "") or ""))


class Installer:
    """Базовый контракт обработчика: `can_handle`, `install` и `uninstall` (§8)."""
    name: str = "Installer"
    kind: str = "unknown"

    def can_handle(self, file: Path) -> float:
        return 0.0

    def install(self, file: Path, target: Target) -> Report:
        raise NotImplementedError

    def uninstall(self, record: InstallRecord, targets: Optional[Sequence[Target]] = None) -> Report:
        """Удалить установленное по записи реестра: пути из `record.paths` (с проверкой)."""
        logs: List[str] = []
        roots = allowed_uninstall_roots(targets)
        removed, failed = _remove_record_paths(record, roots, logs)
        return _removal_report(self, record, removed, failed, logs)


def _norm_path(path: Any) -> str:
    """Нормализованный путь для сравнения (регистр и слэши не важны)."""
    return os.path.normcase(os.path.normpath(str(path)))


def _locale_dir_of(target: Target) -> Optional[Path]:
    """Папка языковой локали пользователя (`…\\3dsMax\\2024 - 64bit\\ENU`)."""
    if target.usermacros:
        return Path(target.usermacros).parent
    if target.scripts_user:
        return Path(target.scripts_user).parent
    if target.startup:
        return Path(target.startup).parent.parent
    return None


def allowed_uninstall_roots(targets: Optional[Sequence[Target]] = None) -> List[Path]:
    """Папки, внутри которых программе разрешено удалять: стандартные пути 3ds Max.

    Сам корень Max (`3dsmax.exe`) и пути вне стандартных папок удалять нельзя —
    см. `is_safe_uninstall_path` (в реестре старых версий путь может быть корнем Max).
    """
    roots: List[Path] = []
    local_appdata = os.environ.get("LOCALAPPDATA")
    if local_appdata:
        roots.append(Path(local_appdata) / "Autodesk" / "3dsMax")
    for env_key in ("PROGRAMDATA", "APPDATA"):
        base = os.environ.get(env_key)
        if base:
            roots.append(Path(base) / "Autodesk" / "ApplicationPlugins")
    for target in targets or []:
        if target.root:
            roots.append(Path(target.root))
            roots.append(Path(target.root).parent / "ApplicationPlugins")
        locale_dir = _locale_dir_of(target)
        if locale_dir:
            roots.append(locale_dir)
    unique: Dict[str, Path] = {}
    for root in roots:
        unique.setdefault(_norm_path(root), Path(root))
    return list(unique.values())


def is_safe_uninstall_path(path: Path, roots: Sequence[Path]) -> Tuple[bool, str]:
    """Проверить, что путь можно удалять. Возвращает `(можно, причина отказа)`."""
    candidate = Path(path)
    if not candidate.exists():
        return True, ""
    if candidate.is_dir() and (candidate / "3dsmax.exe").exists():
        return False, "это корень установки 3ds Max — удалять нельзя"
    norm_candidate = _norm_path(candidate)
    for root in roots:
        norm_root = _norm_path(root).rstrip("\\/")
        if norm_candidate.startswith(norm_root + os.sep):
            return True, ""
    return False, "путь вне стандартных папок 3ds Max"


def remove_install_path(path: Path, roots: Sequence[Path], logs: List[str]) -> Tuple[bool, bool]:
    """Удалить один путь (файл или папку) с проверкой безопасности.

    Возвращает `(удалено, была_ошибка)`; причина отказа/ошибки — в `logs`.
    """
    target = Path(path)
    if not target.exists():
        logs.append(f"⏭️ Уже нет: {target}")
        return False, False
    allowed, reason = is_safe_uninstall_path(target, roots)
    if not allowed:
        logs.append(f"⚠️ Не удалено ({reason}): {target}")
        return False, False
    try:
        if target.is_dir():
            shutil.rmtree(target)
        else:
            target.unlink()
    except Exception as e:
        logs.append(f"❌ Не удалось удалить {target}: {e}")
        return False, True
    logs.append(f"🗑 Удалено: {target}")
    return True, False


def _remove_record_paths(record: InstallRecord, roots: Sequence[Path],
                         logs: List[str]) -> Tuple[List[Path], int]:
    """Удалить все пути записи реестра. Возвращает `(удалённые пути, число ошибок)`."""
    removed: List[Path] = []
    failed = 0
    seen = set()
    for path in record.paths:
        if _norm_path(path) in seen:
            continue
        seen.add(_norm_path(path))
        removed_path, had_error = remove_install_path(path, roots, logs)
        if removed_path:
            removed.append(Path(path))
        failed += 1 if had_error else 0
    if not record.paths:
        logs.append(f"ℹ️ В записи «{record.key or record.name}» нет путей — нечего удалять")
    return removed, failed


def _removal_report(installer: "Installer", record: InstallRecord, removed: List[Path],
                    failed: int, logs: List[str]) -> Report:
    """Итог удаления в виде `Report` (тот же тип, что и у установки)."""
    if failed:
        message = f"не удалось удалить: {failed} объект(ов)"
    elif not removed:
        message = "нечего удалять (файлы не найдены или вне стандартных папок)"
    else:
        message = ""
    return Report(source=Path(record.name or record.key or "record"), handler=installer.name,
                  kind=record.type or installer.kind, dest=list(removed), ok=failed == 0,
                  message=message, logs=logs)


def _peek_text(file: Path, limit: int = CONTENT_PEEK_BYTES) -> str:
    """Прочитать начало файла как текст (для оценки содержимого); ошибки чтения — не повод падать."""
    try:
        with open(file, "rb") as f:
            return f.read(limit).decode("utf-8", errors="ignore").lower()
    except OSError:
        return ""


def _write_macro_wrapper(script_name: str, usermacros_dir: Path, logs: List[str]) -> Optional[Path]:
    """`.mcr`-обёртка `macroScript … fileIn` для `.ms`/`.mse` (B24: только для них)."""
    base_name = Path(script_name).stem
    macro_content = f'''macroScript {base_name}
category:"AutoDeploy"
buttonText:"{base_name}"
tooltip:"Запуск скрипта {script_name}"
(
    fileIn (getDir #scripts + "\\\\{script_name}")
)
'''
    usermacros_dir.mkdir(parents=True, exist_ok=True)
    macro_path = usermacros_dir / f"{base_name}.mcr"
    if macro_path.exists():
        logs.append(f"⚠️ Перезаписан существующий макрос: {macro_path}")
    macro_path.write_text(macro_content, encoding='utf-8')
    logs.append(f"✅ Создан макрос для {script_name} -> {macro_path}")
    return macro_path


# §25 (B27): обёртка `.py` — `_py`-суффикс, чтобы не занять `.mcr` одноимённого `.ms`
PY_MACRO_SUFFIX = "_py"


def _py_macro_name(script_name: str) -> str:
    """Имя macroScript (и файла `.mcr`) для `.py`: `<имя>_py`, безопасное для MAXScript.

    MAXScript не принимает в идентификаторе пробелы, дефисы и кириллицу: недопустимые
    символы заменяются на `_`, к изменённому имени добавляется короткий crc32 (стабильный —
    одинаковый при установке и при удалении), имя с цифры получает префикс `py_`.
    """
    stem = Path(str(script_name)).stem
    safe = re.sub(r"[^0-9A-Za-z_]+", "_", stem).strip("_")
    if not safe:
        safe = "script"
    if safe != stem:
        safe = f"{safe}_{zlib.crc32(stem.encode('utf-8')) & 0xFFFF:04x}"
    if not safe[0].isalpha():
        safe = f"py_{safe}"
    return f"{safe}{PY_MACRO_SUFFIX}"


def _write_py_macro_wrapper(script_name: str, py_path: Path, usermacros_dir: Path,
                            logs: List[str]) -> Optional[Path]:
    """`.mcr`-обёртка `macroScript … python.ExecuteFile` для `.py` (§25, B27).

    `fileIn` в 3ds Max Python не запускает (B24), а `python.ExecuteFile <путь>` — штатная
    команда MAXScript: Python-хост Max выполняет файл. Путь — абсолютный (та папка `scripts`,
    куда реально легло копирование): так обёртка не зависит от того, что вернёт `getDir #scripts`.
    Ошибка запуска (в т.ч. Max без Python) — понятное сообщение, а не молчание.
    """
    macro_name = _py_macro_name(script_name)
    py_path_text = str(py_path).replace("\\", "\\\\")
    macro_content = f'''macroScript {macro_name}
category:"AutoDeploy"
buttonText:"{macro_name}"
tooltip:"Запуск Python-скрипта {script_name}"
(
    try (
        python.ExecuteFile "{py_path_text}"
    ) catch (
        messageBox "Не удалось запустить Python-скрипт {script_name}. Нужна поддержка Python в 3ds Max (python.ExecuteFile)." title:"AutoDeploy"
    )
)
'''
    usermacros_dir.mkdir(parents=True, exist_ok=True)
    macro_path = usermacros_dir / f"{macro_name}.mcr"
    if macro_path.exists():
        logs.append(f"⚠️ Перезаписан существующий макрос: {macro_path}")
    macro_path.write_text(macro_content, encoding='utf-8')
    logs.append(f"✅ Создан макрос для {script_name} (python.ExecuteFile) -> {macro_path}")
    return macro_path


# --- HANDLERS ---

class MsInstaller(Installer):
    """`.ms`, `.mse` → scripts + `.mcr`-обёртка в usermacros."""
    name = "MsInstaller"
    kind = "SCRIPT"
    EXTENSIONS = (".ms", ".mse")

    def can_handle(self, file: Path) -> float:
        if file.suffix.lower() not in self.EXTENSIONS:
            return 0.0
        score = 0.8
        if "macroscript" in _peek_text(file):
            score += 0.1
        return min(score, 1.0)

    def install(self, file: Path, target: Target) -> Report:
        dest_dir = target.scripts
        if dest_dir is None:
            return Report(source=file, handler=self.name, kind=self.kind,
                          ok=False, message="Не найдена папка scripts для выбранной версии")
        logs: List[str] = []
        try:
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest = dest_dir / file.name
            shutil.copy2(file, dest)
            items = [dest]
            if target.usermacros:
                macro_path = _write_macro_wrapper(file.name, target.usermacros, logs)
                if macro_path:
                    items.append(macro_path)
            logs.append(f"✅ {file.name} -> {dest_dir}")
            return Report(source=file, handler=self.name, kind=self.kind, dest=items, ok=True,
                          dest_dir=dest_dir, registry_type="script", registry_path=dest, logs=logs)
        except Exception as e:
            return Report(source=file, handler=self.name, kind=self.kind, ok=False,
                          message=str(e), dest_dir=dest_dir, logs=logs)

    def uninstall(self, record: InstallRecord, targets: Optional[Sequence[Target]] = None) -> Report:
        """Удалить `.ms/.mse` и его `.mcr`-обёртку (в т.ч. для старых записей без `paths`)."""
        logs: List[str] = []
        roots = allowed_uninstall_roots(targets)
        removed, failed = _remove_record_paths(record, roots, logs)

        wrapper_dirs: List[Path] = [Path(target.usermacros) for target in targets or []
                                    if target.usermacros]
        for path in record.paths:
            if Path(path).parent.name.lower() == "usermacros":
                wrapper_dirs.append(Path(path).parent)
        if record.paths:
            wrapper_name = f"{Path(record.paths[0]).stem}.mcr"
            seen = set()
            for folder in wrapper_dirs:
                wrapper = folder / wrapper_name
                if _norm_path(wrapper) in seen:
                    continue
                seen.add(_norm_path(wrapper))
                if wrapper.exists():
                    wrapper_removed, had_error = remove_install_path(wrapper, roots, logs)
                    if wrapper_removed:
                        removed.append(wrapper)
                    failed += 1 if had_error else 0
        return _removal_report(self, record, removed, failed, logs)


class PyInstallerFile(Installer):
    """`.py` → scripts + `.mcr`-обёртка `python.ExecuteFile` в usermacros (§25, B27).

    `fileIn` в 3ds Max Python не запускает (B24), поэтому обёртка вызывает
    `python.ExecuteFile "<абсолютный путь>"` — штатный запуск Python-файла хостом Max.
    """
    name = "PyInstallerFile"
    kind = "SCRIPT"
    EXTENSIONS = (".py",)

    def can_handle(self, file: Path) -> float:
        if file.suffix.lower() not in self.EXTENSIONS:
            return 0.0
        score = 0.8
        text = _peek_text(file)
        if "pymxs" in text or "maxplus" in text:
            score += 0.1
        return min(score, 1.0)

    def install(self, file: Path, target: Target) -> Report:
        dest_dir = target.scripts
        if dest_dir is None:
            return Report(source=file, handler=self.name, kind=self.kind,
                          ok=False, message="Не найдена папка scripts для выбранной версии")
        logs: List[str] = []
        try:
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest = dest_dir / file.name
            shutil.copy2(file, dest)
            items = [dest]
            if target.usermacros:                       # §25 (B27): макрос-обёртка в usermacros
                wrapper = _write_py_macro_wrapper(file.name, dest, Path(target.usermacros), logs)
                if wrapper:
                    items.append(wrapper)
            logs.append("ℹ️ .py запускается Python-хостом 3ds Max: макрос вызывает python.ExecuteFile")
            logs.append(f"✅ {file.name} -> {dest_dir}")
            return Report(source=file, handler=self.name, kind=self.kind, dest=items, ok=True,
                          dest_dir=dest_dir, registry_type="script", registry_path=dest, logs=logs)
        except Exception as e:
            return Report(source=file, handler=self.name, kind=self.kind, ok=False,
                          message=str(e), dest_dir=dest_dir, logs=logs)

    def uninstall(self, record: InstallRecord, targets: Optional[Sequence[Target]] = None) -> Report:
        """Удалить `.py` из `scripts` и его `.mcr`-обёртку (`python.ExecuteFile`, §25)."""
        logs: List[str] = []
        roots = allowed_uninstall_roots(targets)
        removed, failed = _remove_record_paths(record, roots, logs)

        wrapper_dirs: List[Path] = [Path(target.usermacros) for target in targets or []
                                    if target.usermacros]
        for path in record.paths:
            if Path(path).parent.name.lower() == "usermacros":
                wrapper_dirs.append(Path(path).parent)
        stem = ""
        for path in record.paths:                       # имя .py — по пути .py, иначе по обёртке
            if Path(path).suffix.lower() == ".py":
                stem = Path(path).stem
                break
        if not stem and record.paths:
            stem = Path(record.paths[0]).stem
            if stem.endswith(PY_MACRO_SUFFIX):
                stem = stem[:-len(PY_MACRO_SUFFIX)]
        if stem:
            wrapper_name = f"{_py_macro_name(stem + '.py')}.mcr"
            seen = set()
            for folder in wrapper_dirs:
                wrapper = Path(folder) / wrapper_name
                if _norm_path(wrapper) in seen:
                    continue
                seen.add(_norm_path(wrapper))
                if wrapper.exists():
                    wrapper_removed, had_error = remove_install_path(wrapper, roots, logs)
                    if wrapper_removed:
                        removed.append(wrapper)
                    failed += 1 if had_error else 0
        return _removal_report(self, record, removed, failed, logs)


# --- MCR / PLUGIN ---

class McrInstaller(Installer):
    """`.mcr` → usermacros."""
    name = "McrInstaller"
    kind = "MACRO"
    EXTENSIONS = (".mcr",)

    def can_handle(self, file: Path) -> float:
        if file.suffix.lower() not in self.EXTENSIONS:
            return 0.0
        score = 0.8
        if "macroscript" in _peek_text(file):
            score += 0.1
        return min(score, 1.0)

    def install(self, file: Path, target: Target) -> Report:
        dest_dir = target.usermacros
        if dest_dir is None and target.scripts is not None:
            dest_dir = target.scripts.parent / "usermacros"
        if dest_dir is None:
            return Report(source=file, handler=self.name, kind=self.kind,
                          ok=False, message="Не найдена папка usermacros для выбранной версии")
        logs: List[str] = []
        try:
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest = dest_dir / file.name
            if dest.exists():
                logs.append(f"⚠️ Перезаписан существующий макрос: {dest}")
            shutil.copy2(file, dest)
            logs.append(f"✅ {file.name} -> {dest_dir}")
            return Report(source=file, handler=self.name, kind=self.kind, dest=[dest], ok=True,
                          dest_dir=dest_dir, registry_type="macro", registry_path=dest, logs=logs)
        except Exception as e:
            return Report(source=file, handler=self.name, kind=self.kind, ok=False,
                          message=str(e), dest_dir=dest_dir, logs=logs)

    def uninstall(self, record: InstallRecord, targets: Optional[Sequence[Target]] = None) -> Report:
        """Удалить `.mcr` из `usermacros`."""
        return super().uninstall(record, targets)


class PluginInstaller(Installer):
    """`.dll`, `.dlm` → plugins."""
    name = "PluginInstaller"
    kind = "PLUGIN"
    EXTENSIONS = (".dll", ".dlm")

    def can_handle(self, file: Path) -> float:
        if file.suffix.lower() not in self.EXTENSIONS:
            return 0.0
        score = 0.8
        try:
            with open(file, "rb") as f:
                if f.read(2) == b"MZ":
                    score += 0.1
        except OSError:
            pass
        return min(score, 1.0)

    def install(self, file: Path, target: Target) -> Report:
        dest_dir = target.plugins or target.scripts
        if dest_dir is None:
            return Report(source=file, handler=self.name, kind=self.kind,
                          ok=False, message="Не найдена папка plugins для выбранной версии")
        logs: List[str] = []
        try:
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest = dest_dir / file.name
            shutil.copy2(file, dest)
            logs.append(f"✅ {file.name} -> {dest_dir}")
            return Report(source=file, handler=self.name, kind=self.kind, dest=[dest], ok=True,
                          dest_dir=dest_dir, registry_type="plugin", registry_path=dest, logs=logs)
        except Exception as e:
            return Report(source=file, handler=self.name, kind=self.kind, ok=False,
                          message=str(e), dest_dir=dest_dir, logs=logs)

    def uninstall(self, record: InstallRecord, targets: Optional[Sequence[Target]] = None) -> Report:
        """Удалить `.dll/.dlm` из `plugins`."""
        return super().uninstall(record, targets)


# --- ПЛАГИНЫ .dlu/.dlt/.flt и пакеты ApplicationPlugins (§9, B15; §23, B28: + .dlo/.dlr/.dle/.dla/.gup) ---

def package_install_roots(target: Optional[Target] = None) -> List[Tuple[Path, str]]:
    """Куда можно поставить пакет `ApplicationPlugins` — в порядке предпочтения.

    `%PROGRAMDATA%\\Autodesk\\ApplicationPlugins` → `Program Files\\Autodesk\\ApplicationPlugins`
    (рядом с выбранной версией Max) → `%APPDATA%\\Autodesk\\ApplicationPlugins`.
    Наличие пути не проверяется — доступность для записи смотрит `choose_package_root`.
    """
    candidates: List[Tuple[Path, str]] = []
    program_data = os.environ.get("PROGRAMDATA")
    if program_data:
        candidates.append((Path(program_data) / "Autodesk" / "ApplicationPlugins", "ProgramData"))
    if target is not None and target.root:
        candidates.append((Path(target.root).parent / "ApplicationPlugins", "Program Files"))
    app_data = os.environ.get("APPDATA")
    if app_data:
        candidates.append((Path(app_data) / "Autodesk" / "ApplicationPlugins", "%APPDATA%"))
    unique: Dict[str, Tuple[Path, str]] = {}
    for folder, label in candidates:
        unique.setdefault(_norm_path(folder), (Path(folder), label))
    return list(unique.values())


def _is_writable_dir(folder: Path) -> bool:
    """Можно ли писать в папку: создать её, записать пробный файл и сразу удалить."""
    try:
        folder.mkdir(parents=True, exist_ok=True)
        probe = folder / f".autodeploy_probe_{os.getpid()}.tmp"
        probe.write_text("", encoding="utf-8")
        probe.unlink()
        return True
    except OSError:
        return False


def choose_package_root(target: Optional[Target] = None,
                        roots: Optional[Sequence[Tuple[Path, str]]] = None
                        ) -> Tuple[Optional[Path], str]:
    """Первая доступная для записи папка ApplicationPlugins: `(путь, подпись)` или `(None, "")`."""
    for folder, label in (roots if roots is not None else package_install_roots(target)):
        if _is_writable_dir(Path(folder)):
            return Path(folder), label
    return None, ""


class DluInstaller(Installer):
    """Плагины 3ds Max (`.dlu`, `.dlt`, `.flt` — §9; `.dlo`, `.dlr`, `.dle`, `.dla`, `.gup` —
    §23, B28): пакет с `PackageContents.xml` → `ApplicationPlugins`, иначе — `plugins`
    выбранной версии Max (§9, B15).

    `.gup` — GUP-плагины (Global Utility Plugins) 3ds Max, `.dlo/.dlr/.dle/.dla` — плагины
    MAXtoA, CivilView, V-Ray и т.п.: по обработке ничем не отличаются от `.dlu/.dlt/.flt`.

    Пакет определяется по `PackageContents.xml` в папке файла или выше (до 3 уровней:
    `…\\<Пакет>\\Contents\\plugins\\x.dlu` → `…\\<Пакет>\\PackageContents.xml`).
    Копируется вся папка пакета в `ApplicationPlugins\\<имя пакета>`.
    """
    name = "DluInstaller"
    kind = "PLUGIN"
    # §23 (B28): .dlo/.dlr/.dle/.dla/.gup — те же плагины Max, что .dlu/.dlt/.flt
    EXTENSIONS = (".dlu", ".dlt", ".flt", ".dlo", ".dlr", ".dle", ".dla", ".gup")

    def can_handle(self, file: Path) -> float:
        if file.suffix.lower() not in self.EXTENSIONS:
            return 0.0
        score = 0.8
        try:
            with open(file, "rb") as f:
                if f.read(2) == b"MZ":
                    score += 0.1
        except OSError:
            pass
        if compat.find_manifest(file) is not None:
            score += 0.1
        return min(score, 1.0)

    def install(self, file: Path, target: Target) -> Report:
        logs: List[str] = []
        manifest_path = compat.find_manifest(file)
        if manifest_path is not None:
            return self._install_package(file, manifest_path, target, logs)
        return self._install_plugin(file, target, logs)

    def _install_plugin(self, file: Path, target: Target, logs: List[str]) -> Report:
        """Одиночный плагин → `plugins` выбранной версии Max."""
        dest_dir = target.plugins
        if dest_dir is None:
            return Report(source=file, handler=self.name, kind=self.kind, ok=False,
                          message="Не найдена папка plugins для выбранной версии")
        try:
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest = dest_dir / file.name
            shutil.copy2(file, dest)
            logs.append(f"✅ {file.name} -> {dest_dir}")
            return Report(source=file, handler=self.name, kind=self.kind, dest=[dest], ok=True,
                          dest_dir=dest_dir, registry_type="plugin", registry_path=dest, logs=logs)
        except Exception as e:
            return Report(source=file, handler=self.name, kind=self.kind, ok=False,
                          message=str(e), dest_dir=dest_dir, logs=logs)

    def _install_package(self, file: Path, manifest_path: Path, target: Target,
                         logs: List[str]) -> Report:
        """Пакет целиком → `ApplicationPlugins\\<имя пакета>` (первая доступная папка)."""
        package_root = Path(manifest_path).parent
        root_dir, label = choose_package_root(target)
        if root_dir is None:
            return Report(source=file, handler=self.name, kind=self.kind, ok=False,
                          message="Нет доступной для записи папки ApplicationPlugins "
                                  "(ProgramData / Program Files / AppData)")
        dest = root_dir / package_root.name
        try:
            if _norm_path(package_root) == _norm_path(dest):
                logs.append(f"ℹ️ Пакет уже лежит в ApplicationPlugins: {dest}")
            else:
                dest.mkdir(parents=True, exist_ok=True)
                shutil.copytree(package_root, dest, dirs_exist_ok=True)
                logs.append(f"📦 Пакет скопирован в ApplicationPlugins ({label}): {dest}")
        except Exception as e:
            return Report(source=file, handler=self.name, kind=self.kind, ok=False,
                          message=str(e), dest_dir=dest, logs=logs)
        manifest = compat.read_manifest(manifest_path)
        package_name = manifest.name if manifest and manifest.name else package_root.name
        if manifest is not None and manifest.series_label != "не указан":
            logs.append(f"ℹ️ Пакет «{package_name}» заявлен для 3ds Max {manifest.series_label}")
        logs.append(f"✅ {package_name} -> {dest}")
        return Report(source=file, handler=self.name, kind=self.kind, dest=[dest], ok=True,
                      dest_dir=dest, registry_type="package", registry_path=dest, logs=logs)

    def uninstall(self, record: InstallRecord, targets: Optional[Sequence[Target]] = None) -> Report:
        """Удалить плагин из `plugins` или папку пакета из `ApplicationPlugins` (с проверкой пути)."""
        return super().uninstall(record, targets)


# --- MZP ---

def _safe_extract(zip_ref: zipfile.ZipFile, temp_dir: Path) -> None:
    """Распаковать архив, отклонив zip-slip: путь за пределами `temp_dir` — ошибка (B22)."""
    temp_root = temp_dir.resolve()
    for member in zip_ref.infolist():
        raw_name = member.filename
        candidate = (temp_root / raw_name.replace("\\", "/")).resolve()
        if candidate != temp_root and temp_root not in candidate.parents:
            raise ValueError(f"Архив содержит недопустимый путь (zip-slip): {raw_name}")
    zip_ref.extractall(temp_root)


class MzpInstaller(Installer):
    """`.mzp` — zip-архив: распаковка по папкам, `.mcr` корня → usermacros,
    `install.ms`/`setup.ms` → Startup-лаунчер, прочие файлы корня → scripts (B22)."""
    name = "MzpInstaller"
    kind = "MZP-архив"
    EXTENSIONS = (".mzp",)
    FOLDERS = ("scripts", "plugins", "macroscripts", "ui", "startup", "help", "icons")
    INSTALL_SCRIPTS = ("install.ms", "setup.ms")

    def can_handle(self, file: Path) -> float:
        if file.suffix.lower() not in self.EXTENSIONS:
            return 0.0
        score = 0.8
        try:
            if zipfile.is_zipfile(file):
                score += 0.1
                with zipfile.ZipFile(file) as zip_ref:
                    names = [n.replace("\\", "/").lower() for n in zip_ref.namelist()]
                has_folder = any(n.startswith(f"{folder}/") for n in names for folder in self.FOLDERS)
                has_install = any(Path(n).name in self.INSTALL_SCRIPTS for n in names)
                if has_folder or has_install:
                    score += 0.1
        except (OSError, zipfile.BadZipFile):
            pass
        return min(score, 1.0)

    def install(self, file: Path, target: Target) -> Report:
        if target.root is None:
            return Report(source=file, handler=self.name, kind=self.kind,
                          ok=False, message="Нет корневого пути для установки MZP")
        logs: List[str] = []
        try:
            with tempfile.TemporaryDirectory(prefix="mzp_") as temp_dir_str:
                temp_dir = Path(temp_dir_str)
                with zipfile.ZipFile(file, "r") as zip_ref:
                    _safe_extract(zip_ref, temp_dir)
                installed, needs_restart = self._deploy(file, temp_dir, target, logs)
        except Exception as e:
            return Report(source=file, handler=self.name, kind=self.kind, ok=False,
                          message=str(e), dest_dir=target.root, logs=logs)
        logs.append(f"✅ Установлен {file.name}")
        return Report(source=file, handler=self.name, kind=self.kind, dest=installed, ok=True,
                      needs_restart=needs_restart, dest_dir=target.root,
                      registry_type="mzp", registry_path=target.root, logs=logs)

    def uninstall(self, record: InstallRecord, targets: Optional[Sequence[Target]] = None) -> Report:
        """Удалить всё, что принёс `.mzp`: пути записи + Startup-лаунчеры `_AutoDeploy_*`."""
        logs: List[str] = []
        roots = allowed_uninstall_roots(targets)
        removed, failed = _remove_record_paths(record, roots, logs)

        stems = set()
        for path in record.paths:
            stem = Path(path).stem
            stems.add(stem)
            for prefix in ("_AutoDeploy_Install_", "_AutoDeploy_Run_"):
                if stem.lower().startswith(prefix.lower()):
                    stems.add(stem[len(prefix):])
        startup_dirs: List[Path] = [Path(t.startup) for t in targets or [] if t.startup]
        for path in record.paths:
            if Path(path).parent.name.lower() == "startup":
                startup_dirs.append(Path(path).parent)
        seen = set()
        for folder in startup_dirs:
            for stem in sorted(stems):
                for name in (f"_AutoDeploy_Run_{stem}.ms", f"_AutoDeploy_Install_{stem}.ms"):
                    candidate = folder / name
                    if _norm_path(candidate) in seen:
                        continue
                    seen.add(_norm_path(candidate))
                    if candidate.exists():
                        launcher_removed, had_error = remove_install_path(candidate, roots, logs)
                        if launcher_removed:
                            removed.append(candidate)
                        failed += 1 if had_error else 0
        return _removal_report(self, record, removed, failed, logs)

    def _deploy(self, src: Path, temp_dir: Path, target: Target,
                logs: List[str]) -> Tuple[List[Path], bool]:
        root = target.root
        usermacros = target.usermacros or (root / "usermacros")
        scripts_dir = target.scripts or (root / "scripts")
        startup_dir = scripts_dir / "Startup"
        folders_map = {
            "scripts": scripts_dir,
            "plugins": target.plugins or (root / "plugins"),
            "macroscripts": usermacros,
            "ui": root / "ui",
            "startup": startup_dir,
            "help": root / "help",
            "icons": root / "icons",
        }

        installed: List[Path] = []
        for folder_name, dest_folder in folders_map.items():
            src_folder = temp_dir / folder_name
            if src_folder.exists() and src_folder.is_dir():
                dest_folder.mkdir(parents=True, exist_ok=True)
                for item in src_folder.iterdir():
                    dest_item = dest_folder / item.name
                    if item.is_dir():
                        shutil.copytree(item, dest_item, dirs_exist_ok=True)
                    else:
                        shutil.copy2(item, dest_item)
                    installed.append(dest_item)
                logs.append(f"📁 Содержимое папки '{folder_name}' скопировано в {dest_folder}")

        for item in temp_dir.iterdir():
            if item.is_file() and item.suffix.lower() == ".mcr":
                dest_folder = usermacros
                dest_folder.mkdir(parents=True, exist_ok=True)
                dest = dest_folder / item.name
                if dest.exists():
                    logs.append(f"⚠️ Перезаписан существующий макрос: {dest}")
                shutil.copy2(item, dest)
                installed.append(dest)
                logs.append(f"📄 Макрос {item.name} скопирован в usermacros")

        install_script = None
        for walk_root, _dirs, files in os.walk(temp_dir):
            for name in files:
                if name.lower() in self.INSTALL_SCRIPTS:
                    install_script = Path(walk_root) / name
                    break
            if install_script:
                break

        needs_restart = False
        if install_script:
            startup_dir.mkdir(parents=True, exist_ok=True)
            dest_install = startup_dir / f"_AutoDeploy_Install_{src.stem}.ms"
            shutil.copy2(install_script, dest_install)
            launcher = startup_dir / f"_AutoDeploy_Run_{src.stem}.ms"
            launcher_content = f'''-- AutoDeploy launcher for {src.name}
fileIn @"{dest_install.resolve()}"
deleteFile @"{dest_install.resolve()}"
deleteFile (getThisScriptFilename())
'''
            launcher.write_text(launcher_content, encoding='utf-8')
            installed.append(dest_install)
            installed.append(launcher)  # §8: лаунчер — тоже установленный путь (нужен для uninstall)
            needs_restart = True
            logs.append(f"📝 Установочный скрипт {install_script.name} будет выполнен при следующем запуске 3ds Max")
        else:
            # B22: файлы корня архива без install.ms/setup.ms — в scripts, не в корень Max
            for item in temp_dir.iterdir():
                if item.is_file() and item.suffix.lower() not in (".mcr", ".txt", ".pdf"):
                    scripts_dir.mkdir(parents=True, exist_ok=True)
                    dest = scripts_dir / item.name
                    shutil.copy2(item, dest)
                    installed.append(dest)
                    logs.append(f"📄 Файл корня архива {item.name} скопирован в {scripts_dir}")

        return installed, needs_restart


# --- REGISTRY ---

class UnknownInstaller(Installer):
    """Fallback: файл не для этой программы — ничего не пишет, честный отказ."""
    name = "UnknownInstaller"
    kind = "unknown"

    def can_handle(self, file: Path) -> float:
        return 0.0

    def install(self, file: Path, target: Target) -> Report:
        ext = file.suffix.lower()
        if ext:
            message = f"Нет обработчика для формата «{ext}» — файл не установлен"
        else:
            message = "Нет обработчика для файла без расширения — файл не установлен"
        return Report(source=file, handler=self.name, kind=self.kind, ok=False, message=message)

    def uninstall(self, record: InstallRecord, targets: Optional[Sequence[Target]] = None) -> Report:
        """Отказ: файлы неизвестного типа не трогаем (UI удалит только запись реестра)."""
        return Report(source=Path(record.name or record.key or "record"), handler=self.name,
                      kind=record.type or self.kind, ok=False,
                      message="Нет обработчика удаления для этого типа — файлы не тронуты")


# Экземпляры обработчиков (один набор на модуль: install, uninstall, реестр HANDLERS)
MS = MsInstaller()
PY = PyInstallerFile()
MCR = McrInstaller()
MZP = MzpInstaller()
PLUGIN = PluginInstaller()
# §9 + §23: `.dlu/.dlt/.flt/.dlo/.dlr/.dle/.dla/.gup` — плагин в `plugins` или пакет в `ApplicationPlugins`
DLU = DluInstaller()

# Порядок = приоритет при равной уверенности
HANDLERS: List[Installer] = [MS, PY, MCR, MZP, PLUGIN, DLU, UnknownInstaller()]

# Отдельная ссылка — отказ по умолчанию
UNKNOWN = HANDLERS[-1]


def handler_scores(file: Path, handlers: Optional[Sequence[Installer]] = None
                   ) -> List[Tuple[float, Installer]]:
    """Все обработчики с их уверенностью, по убыванию (при равенстве — порядок реестра)."""
    registry = list(HANDLERS if handlers is None else handlers)
    scored = [(float(handler.can_handle(file)), index, handler)
              for index, handler in enumerate(registry)]
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [(score, handler) for score, _index, handler in scored]


def installer_for(file: Path, handlers: Optional[Sequence[Installer]] = None) -> Installer:
    """Обработчик с максимальной уверенностью (порог 0.5), иначе `UnknownInstaller`."""
    scored = handler_scores(file, handlers)
    if scored and scored[0][0] >= CONFIDENCE_THRESHOLD:
        return scored[0][1]
    return UNKNOWN


def install_file(file: Path, target: Target, handlers: Optional[Sequence[Installer]] = None) -> Report:
    """Установить файл: лучший по confidence, при `ok=False` — fallback-цепочка.

    Fallback: следующие кандидаты с `confidence >= 0.3`, каждый — не больше одного раза.
    В текущем наборе обработчиков на каждый формат есть ровно один кандидат выше порога,
    поэтому цепочка срабатывает только при добавлении новых обработчиков (§8).
    """
    scored = handler_scores(file, handlers)
    if not scored or scored[0][0] < CONFIDENCE_THRESHOLD:
        return UNKNOWN.install(file, target)

    candidates = [handler for score, handler in scored if score >= FALLBACK_THRESHOLD]
    first_report: Optional[Report] = None
    collected_logs: List[str] = []
    for handler in candidates:
        report = handler.install(file, target)
        if first_report is None:
            first_report = report
        if report.ok:
            return replace(report, logs=collected_logs + list(report.logs))
        collected_logs.extend(report.logs)
    return replace(first_report, logs=collected_logs)


# --- УДАЛЕНИЕ (§8) ---

def _uninstall_handler_for(record: InstallRecord) -> Installer:
    """Обработчик удаления: по типу записи (`mzp`, `package`) или расширению первого пути."""
    record_type = (record.type or "").lower()
    if "mzp" in record_type:
        return MZP
    if "package" in record_type:          # §9: пакет ApplicationPlugins (путь — папка)
        return DLU
    suffix = Path(record.paths[0]).suffix.lower() if record.paths else ""
    if not suffix and record.name:
        suffix = Path(record.name).suffix.lower()
    if suffix in MsInstaller.EXTENSIONS:
        return MS
    if suffix in PyInstallerFile.EXTENSIONS:
        return PY
    if suffix in McrInstaller.EXTENSIONS:
        return MCR
    if suffix in PluginInstaller.EXTENSIONS:
        return PLUGIN
    if suffix in DluInstaller.EXTENSIONS:  # §9 + §23: .dlu/.dlt/.flt/.dlo/.dlr/.dle/.dla/.gup
        return DLU
    return UNKNOWN


def uninstall_file(record: InstallRecord, targets: Optional[Sequence[Target]] = None) -> Report:
    """Удалить «своё» по записи реестра: выбрать обработчик и вызвать `uninstall`."""
    return _uninstall_handler_for(record).uninstall(record, targets)


def uninstall_record(key: str, entry: Optional[Dict[str, Any]],
                     targets: Optional[Sequence[Target]] = None) -> Report:
    """`uninstall_file` для записи `registry.json` (старый и новый формат)."""
    return uninstall_file(InstallRecord.from_registry(key, entry), targets)


# --- ТЕХПРОВЕРКА ПОСЛЕ УСТАНОВКИ (§8) ---

def verify_install(report: Report, target: Target,
                   registry_file: Optional[Path] = None) -> Tuple[bool, List[str]]:
    """Техническая проверка после установки (без 3ds Max).

    Проверяет: файлы на месте и не пусты (размер совпадает с исходником), `.mcr`-обёртка
    (если должна быть), Startup-лаунчер `.mzp`, запись в `registry.json` (если файл задан).
    Возвращает `(успех, список проблем)` — проблемы идут в «Отчёт установки»/«Журнал».
    """
    problems: List[str] = []
    if not report.ok:
        return False, [report.message or "установка не выполнена"]
    if not report.dest:
        problems.append("не записано ни одного файла")
    for raw_path in report.dest:
        path = Path(raw_path)
        if not path.exists():
            problems.append(f"нет файла: {path}")
            continue
        if path.is_dir():
            continue
        try:
            size = path.stat().st_size
        except OSError as e:
            problems.append(f"не читается размер {path}: {e}")
            continue
        if size == 0:
            problems.append(f"файл пуст: {path}")
        elif path.name == report.source.name and Path(report.source).is_file():
            source_size = Path(report.source).stat().st_size
            if size != source_size:
                problems.append(f"размер не совпадает: {path.name} ({size} ≠ {source_size})")
    if report.handler == MsInstaller.name and target.usermacros:
        wrapper = Path(target.usermacros) / f"{Path(report.source.name).stem}.mcr"
        if not wrapper.exists():
            problems.append(f"нет .mcr-обёртки: {wrapper}")
    if report.handler == PyInstallerFile.name and target.usermacros:   # §25 (B27)
        wrapper = Path(target.usermacros) / f"{_py_macro_name(report.source.name)}.mcr"
        if not wrapper.exists():
            problems.append(f"нет .mcr-обёртки: {wrapper}")
    if report.handler == MzpInstaller.name:
        names = {Path(p).name for p in report.dest}
        for name in sorted(names):
            if name.startswith("_AutoDeploy_Install_"):
                expected = name.replace("_AutoDeploy_Install_", "_AutoDeploy_Run_", 1)
                if expected not in names:
                    problems.append(f"нет Startup-лаунчера: {expected}")
    if report.registry_type == "package":       # §9: пакет обязан принести свой манифест
        for raw_path in report.dest:
            package_dir = Path(raw_path)
            if package_dir.is_dir() and not (package_dir / compat.MANIFEST_NAME).is_file():
                problems.append(f"нет {compat.MANIFEST_NAME} в пакете: {package_dir}")
    if registry_file is not None:
        present, _entry = registry_store.has_entry(Path(registry_file),
                                                   Path(report.source).name, target.version)
        if not present:
            problems.append(f"нет записи в реестре: {Path(report.source).name}|{target.version}")
    return not problems, problems


# --- §32: памятка «где искать в Max» и плашка AutoDeploy_Notification --------------------

# Категория наших .mcr-обёрток (`_write_macro_wrapper` / `_write_py_macro_wrapper`)
HINT_CATEGORY = "AutoDeploy"
HINT_CUI = "Customize → Customize User Interface"
HINT_PLUGIN_MANAGER = "Customize → Plug-in Manager (или Utilities)"
NOTIFICATION_PREFIX = "AutoDeploy_Notification"
NOTIFICATION_TITLE = "AutoDeploy"

# Расширения плагинов Max (dlu/dlt/flt/... → Plug-in Manager)
_PLUGIN_HINT_EXTS = (".dll", ".dlm", ".dlt", ".dlu", ".dlo", ".dlr", ".dle", ".dla", ".flt",
                     ".flr", ".gup", ".bmi", ".bms", ".dlh", ".dlk", ".dlc")
_MCR_CATEGORY_RE = re.compile(r'category\s*:\s*"([^"]*)"', re.IGNORECASE)


def _read_head(path: Path, limit: int = 4096) -> str:
    """Начало файла как текст (регистр не меняем — категория `.mcr` важна как в файле)."""
    try:
        with open(path, "rb") as handle:
            return handle.read(limit).decode("utf-8", "ignore")
    except OSError:
        return ""


def macro_category(text: Any, default: str = "") -> str:
    """Категория `macroScript` из текста `.mcr` (`category:"…"`); пусто — не нашли."""
    match = _MCR_CATEGORY_RE.search(str(text or ""))
    return match.group(1).strip() if match else default


def where_to_find(name_or_path: Any, content: Any = None) -> str:
    """§32: памятка «где искать в Max» по типу установленного файла.

    * `.ms`, `.mse`, `.py` → `Customize → Customize User Interface → Category «AutoDeploy» →
      <имя>` (наша `.mcr`-обёртка в `usermacros`);
    * `.mcr` → категория из самого файла (`category:"…"`), иначе та же памятка;
    * `.dlu/.dlt/.flt/.dlo/.dlr/.dle/.dla/.gup/.dll/.dlm` → `Customize → Plug-in Manager
      (или Utilities)`;
    * `.mzp` → что создал установщик (макросы — Category, плагины — Plug-in Manager).
    """
    text = str(name_or_path or "").strip()
    path = Path(text)
    suffix = path.suffix.lower()
    name = path.name
    if suffix in (".ms", ".mse", ".py"):
        return (f"{HINT_CUI} → Category «{HINT_CATEGORY}» → {name} "
                "(наша .mcr-обёртка в usermacros)")
    if suffix == ".mcr":
        category = macro_category(content if content is not None else _read_head(path))
        return f"{HINT_CUI} → Category «{category or HINT_CATEGORY}» → {name}"
    if suffix in _PLUGIN_HINT_EXTS:
        return (f"{HINT_PLUGIN_MANAGER}: {name} — плагин (.dlu/.flt — в Utilities, "
                "если это utility-плагин)")
    if suffix == ".mzp":
        return ("что создал установщик: макросы — Customize → Customize User Interface → "
                "Category, плагины — Customize → Plug-in Manager")
    return (f"{HINT_PLUGIN_MANAGER} (если плагин) или {HINT_CUI} → "
            f"Category «{HINT_CATEGORY}»")


def _hint_short(name: Any) -> str:
    """Короткая подсказка «где искать» для плашки: Category AutoDeploy или Plug-in Manager."""
    suffix = Path(str(name)).suffix.lower()
    if suffix in (".ms", ".mse", ".py", ".mcr"):
        return f"{HINT_CUI} → Category {HINT_CATEGORY}"
    if suffix in _PLUGIN_HINT_EXTS:
        return "Customize → Plug-in Manager"
    if suffix == ".mzp":
        return f"Customize → Category {HINT_CATEGORY} / Plug-in Manager"
    return f"Customize → Category {HINT_CATEGORY}"


def _ms_string(value: Any) -> str:
    """Строковый литерал MAXScript для плашки (слэши и кавычки экранируются)."""
    text = str(value).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{text}"'


def build_notification_script(installed_files: Sequence[Any], timestamp: str = "") -> str:
    """§32: текст плашки `AutoDeploy_Notification_<ts>.ms` (компилируется в 3ds Max).

    Баг прежней версии — `local installedFiles` на верхнем уровне файла:
    `Compile error: no local declarations at top level: installedFiles`. Теперь весь код
    в блоке `( … )`, а `local` объявлены внутри него. Текст короткий: «Установлен:
    `<имя>` — искать в Customize → Customize User Interface → Category AutoDeploy» (для
    плагинов — Plug-in Manager), после показа файл удаляет себя.
    """
    names = [str(name) for name in (installed_files or []) if str(name or "").strip()]
    if not names:
        names = ["(файлы)"]
    stamp = str(timestamp or "")
    head = NOTIFICATION_TITLE + (f" Notification {stamp}" if stamp else " Notification")
    lines: List[str] = [
        f"-- {head}",
        "-- 3ds Max Script Manager: плашка после установки (файл удаляет себя сам).",
        "(",
        "    local installedFiles = #(" + ", ".join(_ms_string(name) for name in names) + ")",
        "    local hints = #(" + ", ".join(_ms_string(_hint_short(name)) for name in names) + ")",
        '    local msg = ""',
        "    if installedFiles.count == 1 then",
        "    (",
        '        msg = "Установлен / обновлён: " + installedFiles[1] + "\\n\\n"',
        '        msg += "Искать в Max: " + hints[1]',
        "    )",
        "    else",
        "    (",
        '        msg = "Установлены / обновлены:\\n"',
        "        for i = 1 to installedFiles.count do",
        "        (",
        '            msg += "\\n- " + installedFiles[i] + " — " + hints[i]',
        "        )",
        "    )",
        '    try ( messageBox msg title:"' + NOTIFICATION_TITLE + '" icon:#information ) catch ()',
        "    -- Файл больше не нужен: удаляем себя после показа",
        "    try ( deleteFile (getThisScriptFilename()) ) catch ()",
        ")",
        "",
    ]
    return "\n".join(lines)


def write_notification(startup_dir: Any, installed_files: Sequence[Any],
                       timestamp: str = "") -> Optional[Path]:
    """§32: записать плашку `AutoDeploy_Notification_<ts>.ms` в `Startup` (None — не вышло)."""
    folder = Path(str(startup_dir))
    stamp = str(timestamp or datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    try:
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{NOTIFICATION_PREFIX}_{stamp}.ms"
        path.write_text(build_notification_script(installed_files, stamp), encoding="utf-8")
    except OSError:
        return None
    return path


# `local` в нулевой колонке — это и есть «top level» (ошибка компиляции MAXScript)
TOP_LEVEL_LOCAL_RE = re.compile(r"^local\b", re.MULTILINE)


def is_broken_notification(text: Any) -> bool:
    """§32: сломанный `.ms` плашки — `local` верхнего уровня (не компилируется в Max)."""
    return bool(TOP_LEVEL_LOCAL_RE.search(str(text or "")))


def remove_broken_notifications(targets: Sequence[Target] = ()) -> List[Path]:
    """§32: удалить из `Startup` сломанные плашки `AutoDeploy_Notification*.ms`.

    Трогаются только наши файлы (`AutoDeploy_Notification*.ms`) в папках `Startup`
    переданных целей — и только те, что не компилируются из-за `local` верхнего уровня
    (их создала прежняя версия программы). Возвращает список удалённых путей.
    """
    removed: List[Path] = []
    seen = set()
    for target in targets or ():
        folder_text = str(getattr(target, "startup", "") or "")
        if not folder_text:
            continue
        folder = Path(folder_text)
        try:
            if not folder.is_dir():
                continue
            entries = list(folder.iterdir())
        except OSError:
            continue
        for entry in entries:
            try:
                if not entry.is_file():
                    continue
                if not entry.name.lower().startswith(NOTIFICATION_PREFIX.lower()):
                    continue
                if entry.suffix.lower() != ".ms":
                    continue
                key = str(entry).lower()
                if key in seen:
                    continue
                seen.add(key)
                if not is_broken_notification(_read_head(entry, 8192)):
                    continue
                entry.unlink()
                removed.append(entry)
            except OSError:
                continue
    return removed
