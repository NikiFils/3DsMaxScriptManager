"""Контракт обработчиков установки (§7, B15 / B22 / B24).

Ядро без Qt: модуль импортируется и тестируется headless, без PySide6.
Контракт: `can_handle(file) -> float` (0.0 … 1.0 — уверенность) и
`install(file, target) -> Report`. Выбор — `max(confidence)` с порогом 0.5,
иначе `UnknownInstaller`; при `ok=False` у лучшего кандидата — fallback-цепочка
по остальным кандидатам с `confidence >= 0.3` (каждый пробуется не больше раза).

Пути, папки и имена — как в `InstallWorker` до §7: поведение для
`.ms/.mse/.py/.mcr/.mzp/.dll/.dlm` не меняется.
"""
from __future__ import annotations

import os
import shutil
import tempfile
import zipfile
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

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


class Installer:
    """Базовый контракт обработчика: `can_handle` + `install`."""
    name: str = "Installer"
    kind: str = "unknown"

    def can_handle(self, file: Path) -> float:
        return 0.0

    def install(self, file: Path, target: Target) -> Report:
        raise NotImplementedError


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


class PyInstallerFile(Installer):
    """`.py` → scripts. Без `.mcr`-обёртки: `fileIn` в 3ds Max не запускает Python (B24)."""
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
            logs.append("ℹ️ Для .py .mcr-обёртка не создаётся (fileIn в 3ds Max не запускает Python-скрипты)")
            logs.append(f"✅ {file.name} -> {dest_dir}")
            return Report(source=file, handler=self.name, kind=self.kind, dest=[dest], ok=True,
                          dest_dir=dest_dir, registry_type="script", registry_path=dest, logs=logs)
        except Exception as e:
            return Report(source=file, handler=self.name, kind=self.kind, ok=False,
                          message=str(e), dest_dir=dest_dir, logs=logs)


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


# Порядок = приоритет при равной уверенности
HANDLERS: List[Installer] = [
    MsInstaller(),
    PyInstallerFile(),
    McrInstaller(),
    MzpInstaller(),
    PluginInstaller(),
    UnknownInstaller(),
]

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
