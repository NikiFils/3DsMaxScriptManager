"""Оценка системы под 3ds Max и под сцену `.max` (§13, B20). Ядро без Qt.

**Только чтение.** Железо: `psutil` (RAM, диски, ядра), `platform`/`sys`
(ОС и разрядность), реестр Windows (`winreg` — марка CPU и видеокарты).
Требования к 3ds Max — справочник `system_requirements.json` (документация
Autodesk по версиям, пометка «по документации»). Ничего не устанавливается и
не меняется; сеть не используется.

Три вопроса, на которые отвечает модуль:

* `collect_system()` — что за компьютер (ОС, RAM, CPU, GPU, диски);
* `estimate_for_max(version)` — «потянет / на пределе / не потянет / нет
  данных» для выбранной версии 3ds Max + детали «что / требуется / есть»;
* `estimate_for_scene(scene_info)` — оценка нагрузки сцены `.max` по
  результату `scene_analysis` (узлы, классы объектов, недостающие плагины)
  и «справится ли железо»; нет анализа — честно «недостаточно данных».

Что документация, а что оценка:

* требования — из справочника (основание у каждой строки: `документация`);
* порог по числу ядер CPU и запас диска сверх минимума — оценка
  (Autodesk число ядер не задаёт) — помечено `cores_evidence: "оценка"`;
* нагрузка сцены — эвристика по числу узлов и классам объектов (пороги
  `SCENE_NODES_*`, ориентир RAM `SCENE_RAM_GB`), а не замер потребления;
* вердикт — **оценка, не гарантия**: формулировка есть в каждом результате
  (`DISCLAIMER`). Нет данных ни по версии, ни по сцене — так и пишется.
"""
from __future__ import annotations

import json
import os
import platform
import re
import struct
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from . import max_versions
from . import table_sort

DISCLAIMER = ("Оценка по справочнику системных требований Autodesk и данным этого "
              "компьютера — не гарантия работы.")

# --- Вердикт оценки системы -------------------------------------------------------------
VERDICT_OK = "ok"
VERDICT_TIGHT = "tight"
VERDICT_LOW = "low"
VERDICT_UNKNOWN = "unknown"

VERDICT_LABELS: Dict[str, str] = {
    VERDICT_OK: "потянет",
    VERDICT_TIGHT: "на пределе",
    VERDICT_LOW: "не потянет",
    VERDICT_UNKNOWN: "нет данных",
}

# Уровень отдельной проверки (строка таблицы «Параметр / Требуется / Есть / Оценка»)
LEVEL_OK = "ok"
LEVEL_TIGHT = "tight"
LEVEL_LOW = "low"
LEVEL_UNKNOWN = "unknown"

LEVEL_LABELS: Dict[str, str] = {
    LEVEL_OK: "в норме",
    LEVEL_TIGHT: "на пределе",
    LEVEL_LOW: "не хватает",
    LEVEL_UNKNOWN: "нет данных",
}

# --- Оценка сцены ------------------------------------------------------------------------
LOAD_LIGHT = "light"
LOAD_MODERATE = "moderate"
LOAD_HEAVY = "heavy"

LOAD_LABELS: Dict[str, str] = {
    LOAD_LIGHT: "лёгкая",
    LOAD_MODERATE: "средняя",
    LOAD_HEAVY: "тяжёлая",
}

# Ориентир оперативной памяти для сцены класса нагрузки (ГБ) — эвристика, не документация
SCENE_RAM_GB: Dict[str, float] = {
    LOAD_LIGHT: 8.0,
    LOAD_MODERATE: 16.0,
    LOAD_HEAVY: 32.0,
}

SCENE_NODES_MODERATE = 20_000      # узлов: меньше — «лёгкая», от этого — «средняя»
SCENE_NODES_HEAVY = 150_000        # узлов: от этого — «тяжёлая»

# Тяжёлые подсистемы в именах классов объектов из анализа сцены: эвристика по словам
HEAVY_CLASS_RULES: Tuple[Tuple[Tuple[str, ...], str], ...] = (
    (("vray",), "V-Ray"),
    (("corona",), "Corona"),
    (("arnold", "maxtoa"), "Arnold"),
    (("redshift",), "Redshift"),
    (("octane",), "Octane"),
    (("fstorm",), "FStorm"),
    (("tyflow",), "tyFlow"),
    (("forest",), "Forest Pack"),
    (("scatter",), "Chaos Scatter"),
    (("phoenix",), "Phoenix FD"),
    (("fumefx",), "FumeFX"),
    (("krakatoa",), "Krakatoa"),
    (("bifrost",), "Bifrost"),
    (("ornatrix", "hair", "fur"), "Hair/Fur"),
    (("cloth",), "Cloth"),
    (("particle", "thinking"), "частицы"),
    (("substance",), "Substance"),
)

# --- Источники железа (Windows) ----------------------------------------------------------
GPU_CLASS_KEY = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
CPU_NAME_KEY = r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"

# Слова в имени видеокарты, по которым адаптер виртуальный (RDP, зеркало, Basic Display…)
VIRTUAL_GPU_KEYWORDS: Tuple[str, ...] = (
    "remote", "mirror", "basic display", "virtual", "dameware", "parsec",
    "citrix", "vmware", "virtualbox", "hyper-v", "teamviewer", "anydesk", "rdp",
)

# Переполнение REG_DWORD в `HardwareInformation.MemorySize`: доверять нельзя
_DWORD_TRUST_LIMIT = 2 ** 31

# --- Справочник требований ---------------------------------------------------------------
def _requirements_dir() -> Path:
    """Где лежит справочник: в собранном `.exe` — папка распаковки `_MEIPASS` (§16),
    в исходниках — корень проекта (на уровень выше пакета `deployer`)."""
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:
        return Path(bundle)
    return Path(__file__).resolve().parent.parent


REQUIREMENTS_FILE = _requirements_dir() / "system_requirements.json"
REQUIREMENTS_SCHEMA = 1


# --- Данные о железе ---------------------------------------------------------------------

@dataclass(frozen=True)
class GpuInfo:
    """Видеокарта: имя, объём VRAM (ГБ) и признак виртуального адаптера."""

    name: str = ""
    vram_gb: float = 0.0
    virtual: bool = False

    def label(self) -> str:
        """Строка для таблицы: «NVIDIA GeForce RTX 4080 SUPER (16.0 ГБ VRAM)»."""
        if self.vram_gb and self.vram_gb > 0:
            return f"{self.name} ({self.vram_gb:.1f} ГБ VRAM)"
        return self.name or "не определена"


@dataclass(frozen=True)
class DiskInfo:
    """Диск/том: буква, файловая система, всего и свободно (ГБ)."""

    device: str = ""
    fstype: str = ""
    total_gb: float = 0.0
    free_gb: float = 0.0


@dataclass(frozen=True)
class SystemInfo:
    """Что за компьютер: ОС, RAM, CPU, видеокарты, диски. Только чтение."""

    os_family: str = ""            # "windows"
    os_name: str = ""              # "Windows 10"
    os_version: str = ""           # "10.0.19045"
    os_build: int = 0              # 19045
    arch: str = ""                 # "64-bit"
    ram_gb: float = 0.0
    ram_available_gb: float = 0.0
    cpu_name: str = ""
    cpu_physical: int = 0
    cpu_logical: int = 0
    gpus: Tuple[GpuInfo, ...] = ()
    disks: Tuple[DiskInfo, ...] = ()
    source: str = "psutil + platform + реестр Windows"

    @property
    def physical_gpus(self) -> Tuple[GpuInfo, ...]:
        """Видеокарты без виртуальных адаптеров (RDP, зеркала, Basic Display)."""
        return tuple(gpu for gpu in self.gpus if not gpu.virtual)

    @property
    def best_gpu(self) -> Optional[GpuInfo]:
        """Лучшая видеокарта: из настоящих — с наибольшей VRAM; нет настоящих — None."""
        real = self.physical_gpus
        if not real:
            return None
        return max(real, key=lambda gpu: gpu.vram_gb)

    @property
    def best_disk(self) -> Optional[DiskInfo]:
        """Диск с наибольшим свободным местом (куда влезет установка)."""
        if not self.disks:
            return None
        return max(self.disks, key=lambda disk: disk.free_gb)

    def summary_line(self) -> str:
        """Короткая сводка о железе для строки вкладки и «Журнала»."""
        parts: List[str] = []
        os_text = self.os_name or self.os_family or "ОС не определена"
        if self.os_version:
            os_text += f" ({self.os_version})"
        if self.arch:
            os_text += f", {self.arch}"
        parts.append(os_text)
        cpu_text = self.cpu_name or "CPU не определён"
        if self.cpu_physical or self.cpu_logical:
            cores = self.cpu_physical or self.cpu_logical
            cpu_text += f" ({cores} ядер"
            if self.cpu_logical and self.cpu_logical != self.cpu_physical:
                cpu_text += f" / {self.cpu_logical} потоков"
            cpu_text += ")"
        parts.append("CPU: " + cpu_text)
        parts.append(f"RAM: {self.ram_gb:.1f} ГБ" if self.ram_gb else "RAM: не определена")
        gpu = self.best_gpu
        parts.append("GPU: " + (gpu.label() if gpu else "не определена"))
        disk = self.best_disk
        if disk:
            parts.append(f"диск {disk.device}: свободно {disk.free_gb:.1f} ГБ "
                         f"из {disk.total_gb:.1f} ГБ")
        else:
            parts.append("диски: не определены")
        return " · ".join(parts)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "os_family": self.os_family, "os_name": self.os_name,
            "os_version": self.os_version, "os_build": self.os_build,
            "arch": self.arch, "ram_gb": self.ram_gb,
            "ram_available_gb": self.ram_available_gb,
            "cpu_name": self.cpu_name, "cpu_physical": self.cpu_physical,
            "cpu_logical": self.cpu_logical,
            "gpus": [{"name": g.name, "vram_gb": g.vram_gb, "virtual": g.virtual}
                     for g in self.gpus],
            "disks": [{"device": d.device, "fstype": d.fstype,
                       "total_gb": d.total_gb, "free_gb": d.free_gb} for d in self.disks],
            "source": self.source,
        }


# --- Результат оценки системы ------------------------------------------------------------

@dataclass(frozen=True)
class CheckDetail:
    """Одна проверка: параметр, что требуется, что есть, уровень и примечание."""

    key: str = ""
    title: str = ""
    required: str = "нет данных"
    actual: str = "—"
    level: str = LEVEL_UNKNOWN
    note: str = ""

    @property
    def level_label(self) -> str:
        return LEVEL_LABELS.get(self.level, self.level)


@dataclass(frozen=True)
class SystemEstimate:
    """Вердикт «потянет ли компьютер эту версию 3ds Max» + детали проверок."""

    version: str = ""
    verdict: str = VERDICT_UNKNOWN
    message: str = ""
    details: Tuple[CheckDetail, ...] = ()
    requirements_source: str = ""
    requirements_evidence: str = ""
    system: Optional[SystemInfo] = None
    disclaimer: str = DISCLAIMER

    @property
    def verdict_label(self) -> str:
        return VERDICT_LABELS.get(self.verdict, self.verdict)

    def summary_line(self) -> str:
        """Строка вердикта: «3ds Max 2024: потянет — … (оценка, не гарантия)»."""
        head = f"3ds Max {self.version or '—'}: {self.verdict_label}"
        if self.message:
            head += f" — {self.message}"
        return head + " (оценка, не гарантия)"

    def detail_lines(self) -> List[str]:
        """Строки деталей для «Журнала» и окна."""
        lines = [self.summary_line()]
        if self.requirements_source:
            lines.append(f"Требования: {self.requirements_source}"
                         + (f" [{self.requirements_evidence}]"
                            if self.requirements_evidence else ""))
        for detail in self.details:
            line = (f"  • {detail.title}: {detail.actual} — требуется "
                    f"{detail.required}; {detail.level_label}")
            if detail.note:
                line += f" ({detail.note})"
            lines.append(line)
        lines.append(self.disclaimer)
        return lines


@dataclass(frozen=True)
class SceneEstimate:
    """Оценка нагрузки сцены `.max` и «справится ли железо» (эвристика, не замер)."""

    scene: str = ""
    verdict: str = VERDICT_UNKNOWN
    load_level: str = ""
    message: str = ""
    required_ram_gb: float = 0.0
    system_ram_gb: float = 0.0
    factors: Tuple[str, ...] = ()
    notes: Tuple[str, ...] = ()
    disclaimer: str = DISCLAIMER

    @property
    def verdict_label(self) -> str:
        return VERDICT_LABELS.get(self.verdict, self.verdict)

    @property
    def load_label(self) -> str:
        return LOAD_LABELS.get(self.load_level, "—")

    def summary_line(self) -> str:
        """Строка вердикта для сцены."""
        name = Path(self.scene).name if self.scene else "—"
        head = f"Сцена {name}: {self.verdict_label}"
        if self.message:
            head += f" — {self.message}"
        return head + " (оценка, не гарантия)"

    def detail_lines(self) -> List[str]:
        lines = [self.summary_line()]
        for factor in self.factors:
            lines.append(f"  • {factor}")
        for note in self.notes:
            lines.append(f"  ℹ️ {note}")
        lines.append(self.disclaimer)
        return lines


# --- Чтение железа (только чтение) -------------------------------------------------------

def is_virtual_gpu(name: Any) -> bool:
    """Виртуальный адаптер (RDP, зеркало, Basic Display, гипервизор) — не видеокарта."""
    text = str(name or "").lower()
    return any(keyword in text for keyword in VIRTUAL_GPU_KEYWORDS)


def read_gpu_registry(key_path: str = GPU_CLASS_KEY) -> List[Dict[str, Any]]:
    """Сырые записи о видеокартах из реестра Windows: `desc`, `qw`, `mem` (байты).

    Ключ `HKLM\\SYSTEM\\CurrentControlSet\\Control\\Class\\{4d36e968-…}` — подразделы
    `0000`, `0001`, … (`DriverDesc` — имя, `HardwareInformation.qwMemorySize` —
    VRAM байтами; `MemorySize` — старый REG_DWORD, у больших объёмов переполнен).
    Не Windows / нет ключа — пустой список (не ошибка).
    """
    entries: List[Dict[str, Any]] = []
    if os.name != "nt":
        return entries
    try:
        import winreg
        root = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path)
    except OSError:
        return entries
    try:
        index = 0
        while True:
            try:
                sub = winreg.EnumKey(root, index)
            except OSError:
                break
            index += 1
            if not sub.isdigit():
                continue
            entry: Dict[str, Any] = {"key": sub}
            try:
                key = winreg.OpenKey(root, sub)
            except OSError:
                continue
            try:
                for value_name, field in (("DriverDesc", "desc"),
                                          ("HardwareInformation.qwMemorySize", "qw"),
                                          ("HardwareInformation.MemorySize", "mem")):
                    try:
                        entry[field] = winreg.QueryValueEx(key, value_name)[0]
                    except OSError:
                        continue
            finally:
                try:
                    winreg.CloseKey(key)
                except OSError:
                    pass
            entries.append(entry)
    finally:
        try:
            winreg.CloseKey(root)
        except OSError:
            pass
    return entries


def gpus_from_entries(entries: Sequence[Dict[str, Any]]) -> Tuple[GpuInfo, ...]:
    """Разобрать сырые записи реестра в `GpuInfo`: имя, VRAM, признак виртуального.

    Объём: `qw` (`qwMemorySize`, точный) важнее `mem` (`MemorySize`; значение
    ≥ 2 ГБ в старом REG_DWORD переполнено — не используется). Дубли имён
    (несколько одинаковых адаптеров) схлопываются.
    """
    result: List[GpuInfo] = []
    seen = set()
    for entry in entries or ():
        if not isinstance(entry, dict):
            continue
        name = " ".join(str(entry.get("desc") or entry.get("name") or "").split())
        if not name:
            continue
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)
        vram_bytes = 0
        for field in ("qw", "qwMemorySize", "memory_bytes", "mem", "MemorySize"):
            raw = entry.get(field)
            if isinstance(raw, bool) or not isinstance(raw, int) or raw <= 0:
                continue
            if field in ("mem", "MemorySize") and raw >= _DWORD_TRUST_LIMIT:
                continue                    # REG_DWORD переполнен — объёму не верим
            vram_bytes = raw
            break
        result.append(GpuInfo(
            name=name,
            vram_gb=round(vram_bytes / 1024 ** 3, 1) if vram_bytes else 0.0,
            virtual=is_virtual_gpu(name)))
    return tuple(result)


def _cpu_name() -> str:
    """Марка процессора: реестр Windows (`ProcessorNameString`), иначе `platform`."""
    if os.name == "nt":
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, CPU_NAME_KEY)
            try:
                value = winreg.QueryValueEx(key, "ProcessorNameString")[0]
            finally:
                try:
                    winreg.CloseKey(key)
                except OSError:
                    pass
            text = " ".join(str(value).split())
            if text:
                return text
        except OSError:
            pass
    return platform.processor() or platform.machine() or ""


def _os_info() -> Dict[str, Any]:
    """ОС и разрядность: `platform`/`sys` (Windows 10 19045 → «Windows 10»)."""
    system = platform.system() or ""
    family = system.lower()
    version = platform.version() or ""
    major = minor = build = 0
    if os.name == "nt":
        try:
            info = sys.getwindowsversion()
            major, minor, build = int(info.major), int(info.minor), int(info.build)
        except Exception:
            major = minor = build = 0
    if family == "windows" and not build and version:
        parts = re.findall(r"\d+", version)
        if len(parts) >= 3:
            major, minor, build = int(parts[0]), int(parts[1]), int(parts[2])
    name = system
    if family == "windows":
        if major >= 10 and build >= 22000:
            name = "Windows 11"
        elif major >= 10:
            name = "Windows 10"
        elif (major, minor) == (6, 3):
            name = "Windows 8.1"
        elif (major, minor) == (6, 2):
            name = "Windows 8"
        elif (major, minor) == (6, 1):
            name = "Windows 7"
        elif (major, minor) == (6, 0):
            name = "Windows Vista"
    return {
        "os_family": family,
        "os_name": name,
        "os_version": version,
        "os_build": build,
        "arch": f"{struct.calcsize('P') * 8}-bit",
    }


def _collect_disks() -> Tuple[DiskInfo, ...]:
    """Локальные диски: всего/свободно (ГБ). CD-ROM и недоступные тома пропускаются."""
    try:
        import psutil
    except ImportError:
        return ()
    try:
        partitions = list(psutil.disk_partitions())
    except OSError:
        return ()
    disks: List[DiskInfo] = []
    for part in partitions:
        opts = str(getattr(part, "opts", "") or "").lower()
        fstype = str(getattr(part, "fstype", "") or "")
        if "cdrom" in opts or not fstype:
            continue
        try:
            usage = psutil.disk_usage(part.mountpoint)
        except (OSError, PermissionError):
            continue
        disks.append(DiskInfo(device=part.device, fstype=fstype,
                              total_gb=round(usage.total / 1024 ** 3, 1),
                              free_gb=round(usage.free / 1024 ** 3, 1)))
    return tuple(disks)


def collect_system(*, gpu_entries: Optional[Sequence[Dict[str, Any]]] = None,
                   disks: Optional[Sequence[DiskInfo]] = None,
                   memory: Any = None) -> SystemInfo:
    """Собрать сведения о компьютере (только чтение); не бросает исключений.

    Подмена источников для headless-тестов: `gpu_entries` — сырые записи
    реестра (см. `gpus_from_entries`), `disks` — готовые `DiskInfo`, `memory` —
    объект с `total`/`available` в байтах (как у `psutil.virtual_memory()`).
    """
    os_details = _os_info()
    ram_gb = ram_available_gb = 0.0
    if memory is None:
        try:
            import psutil
            memory = psutil.virtual_memory()
        except Exception:
            memory = None
    if memory is not None:
        try:
            ram_gb = round(float(memory.total) / 1024 ** 3, 1)
            ram_available_gb = round(float(memory.available) / 1024 ** 3, 1)
        except (AttributeError, TypeError, ValueError):
            pass
    cpu_physical = cpu_logical = 0
    try:
        import psutil
        cpu_physical = int(psutil.cpu_count(logical=False) or 0)
        cpu_logical = int(psutil.cpu_count(logical=True) or 0)
    except Exception:
        pass
    if gpu_entries is None:
        gpu_entries = read_gpu_registry()
    gpus = gpus_from_entries(gpu_entries)
    disk_list = tuple(disks) if disks is not None else _collect_disks()
    return SystemInfo(
        os_family=os_details.get("os_family", ""),
        os_name=os_details.get("os_name", ""),
        os_version=os_details.get("os_version", ""),
        os_build=int(os_details.get("os_build") or 0),
        arch=os_details.get("arch", ""),
        ram_gb=ram_gb,
        ram_available_gb=ram_available_gb,
        cpu_name=_cpu_name(),
        cpu_physical=cpu_physical,
        cpu_logical=cpu_logical,
        gpus=gpus,
        disks=disk_list,
        source="psutil (RAM, диски, ядра) + platform (ОС) + реестр Windows (CPU, GPU)",
    )


# --- Справочник требований ---------------------------------------------------------------

def _normalize_version(version: Any) -> str:
    """`'2024'`, `'3ds Max 2024'`, `'26.0'` → `'2024'` (год); пустое → `''`."""
    text = str(version or "").strip()
    if not text:
        return ""
    match = re.search(r"\b(\d{4})\b", text)
    if match:
        return match.group(1)
    year = max_versions.internal_to_year(text)
    return str(year or text)


def load_requirements(path: Any = None) -> Dict[str, Any]:
    """Прочитать `system_requirements.json`; ошибка чтения/формата — пустой справочник с `error`."""
    target = Path(str(path)) if path else REQUIREMENTS_FILE
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return {"versions": {}, "source": "", "error": f"справочник не прочитан: {error}",
                "path": str(target)}
    if not isinstance(data, dict) or not isinstance(data.get("versions"), dict):
        return {"versions": {}, "source": "", "error": "справочник требований: неверный формат",
                "path": str(target)}
    data.setdefault("source", "")
    data["path"] = str(target)
    return data


def available_versions(requirements: Optional[Dict[str, Any]] = None) -> List[str]:
    """Годы версий, для которых в справочнике есть требования (новые сверху)."""
    data = requirements if isinstance(requirements, dict) else load_requirements()
    years = {_normalize_version(key) for key in (data.get("versions") or {})}
    years.discard("")
    return sorted(years, key=lambda year: int(year) if year.isdigit() else 0, reverse=True)


def requirements_for(version: Any,
                     requirements: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    """Требования к 3ds Max `version` (год или внутренний номер) или `None`, если данных нет."""
    data = requirements if isinstance(requirements, dict) else load_requirements()
    versions = data.get("versions") or {}
    year = _normalize_version(version)
    if not year:
        return None
    entry = versions.get(year)
    if isinstance(entry, dict):
        return entry
    for key, value in versions.items():
        if isinstance(value, dict) and _normalize_version(key) == year:
            return value
    return None


# --- Проверки «требуется / есть» ----------------------------------------------------------

def _num(value: Any) -> Optional[float]:
    """Число из JSON/железа; `None`/пустое/не число → `None` («нет данных»)."""
    if value is None or isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _level_against(value: Optional[float], minimum: Optional[float],
                   recommended: Optional[float]) -> str:
    """Уровень по порогам: ниже минимума — «не хватает», ниже рекомендуемого — «на пределе»."""
    if value is None or (minimum is None and recommended is None):
        return LEVEL_UNKNOWN
    if minimum is not None and value < minimum:
        return LEVEL_LOW
    if recommended is not None and value < recommended:
        return LEVEL_TIGHT
    return LEVEL_OK


def _requirement_text(unit: str, minimum: Optional[float],
                      recommended: Optional[float]) -> str:
    """«не менее 8 ГБ (рекомендуется 16 ГБ)»; нет чисел — «нет данных»."""
    if minimum is None and recommended is None:
        return "нет данных"
    if minimum is None:
        return f"рекомендуется {recommended:g} {unit}".strip()
    text = f"не менее {minimum:g} {unit}".strip()
    if recommended is not None and recommended > minimum:
        short_unit = unit.split()[0]
        text += f" (рекомендуется {recommended:g} {short_unit})"
    return text


def _check_os(system: SystemInfo, spec: Any) -> CheckDetail:
    """ОС: семейство Windows + сборка не ниже минимальной из справочника."""
    spec = spec if isinstance(spec, dict) else {}
    title = "Операционная система"
    minimum_build = _num(spec.get("min_build"))
    required = str(spec.get("min_name") or "нет данных")
    actual = system.os_name or system.os_family or "—"
    if system.os_version:
        actual += f" ({system.os_version})"
    if system.arch:
        actual += f", {system.arch}"
    note = str(spec.get("note") or "")
    if system.os_family and system.os_family != "windows":
        note = (note + " " if note else "") + "3ds Max работает только в Windows."
        return CheckDetail("os", title, required, actual, LEVEL_LOW, note)
    if minimum_build is None or not system.os_build:
        return CheckDetail("os", title, required, actual, LEVEL_UNKNOWN, note)
    level = LEVEL_OK if system.os_build >= int(minimum_build) else LEVEL_LOW
    return CheckDetail("os", title, required, actual, level, note)


def _check_ram(system: SystemInfo, spec: Any) -> CheckDetail:
    """Оперативная память: всего ГБ против минимума/рекомендуемого."""
    spec = spec if isinstance(spec, dict) else {}
    minimum, recommended = _num(spec.get("min")), _num(spec.get("recommended"))
    required = _requirement_text("ГБ", minimum, recommended)
    value = system.ram_gb if system.ram_gb and system.ram_gb > 0 else None
    actual = f"{system.ram_gb:.1f} ГБ" if value else "не определена"
    return CheckDetail("ram", "Оперативная память", required, actual,
                       _level_against(value, minimum, recommended),
                       str(spec.get("note") or ""))


def _check_cpu(system: SystemInfo, spec: Any) -> CheckDetail:
    """Процессор: физические ядра (иначе потоки) против порогов (порог — оценка)."""
    spec = spec if isinstance(spec, dict) else {}
    minimum, recommended = _num(spec.get("min_cores")), _num(spec.get("recommended_cores"))
    cores = system.cpu_physical or system.cpu_logical
    required = _requirement_text("ядер", minimum, recommended)
    actual = system.cpu_name or "не определён"
    if cores:
        actual += f" ({cores} ядер"
        if system.cpu_logical and system.cpu_logical != system.cpu_physical:
            actual += f" / {system.cpu_logical} потоков"
        actual += ")"
    note = str(spec.get("note") or "")
    if str(spec.get("cores_evidence") or "") == "оценка":
        note = ((note + " ") if note else "") + \
            "Порог по числу ядер — оценка (Autodesk число ядер не задаёт)."
    return CheckDetail("cpu", "Процессор", required, actual,
                       _level_against(float(cores) if cores else None, minimum, recommended),
                       note)


def _check_gpu(system: SystemInfo, spec: Any) -> CheckDetail:
    """Видеокарта: VRAM лучшей настоящей видеокарты (виртуальные адаптеры — мимо)."""
    spec = spec if isinstance(spec, dict) else {}
    minimum, recommended = _num(spec.get("min_vram_gb")), _num(spec.get("recommended_vram_gb"))
    required = _requirement_text("ГБ VRAM", minimum, recommended)
    notes: List[str] = []
    if spec.get("api"):
        notes.append(f"Нужен GPU с {spec['api']} (не проверяется).")
    if spec.get("note"):
        notes.append(str(spec["note"]))
    gpu = system.best_gpu
    if gpu is None:
        if system.gpus:
            notes.append("Найдены только виртуальные адаптеры: "
                         + ", ".join(item.name for item in system.gpus) + ".")
        return CheckDetail("gpu", "Видеокарта", required, "не определена",
                           LEVEL_UNKNOWN, " ".join(notes))
    if gpu.vram_gb and gpu.vram_gb > 0:
        level = _level_against(gpu.vram_gb, minimum, recommended)
    else:
        level = LEVEL_UNKNOWN
        notes.append("Объём VRAM не определён.")
    return CheckDetail("gpu", "Видеокарта", required, gpu.label(), level, " ".join(notes))


def _check_disk(system: SystemInfo, spec: Any) -> CheckDetail:
    """Диск: свободное место на самом свободном диске против минимума."""
    spec = spec if isinstance(spec, dict) else {}
    minimum, recommended = _num(spec.get("min")), _num(spec.get("recommended"))
    required = _requirement_text("ГБ свободно", minimum, recommended)
    note = str(spec.get("note") or "")
    disk = system.best_disk
    if disk is None:
        return CheckDetail("disk", "Свободное место на диске", required,
                           "диски не определены", LEVEL_UNKNOWN, note)
    actual = f"{disk.device} — свободно {disk.free_gb:.1f} ГБ из {disk.total_gb:.1f} ГБ"
    return CheckDetail("disk", "Свободное место на диске", required, actual,
                       _level_against(disk.free_gb, minimum, recommended), note)


# --- Оценка под версию 3ds Max -----------------------------------------------------------

def estimate_for_max(version: Any, system: Optional[SystemInfo] = None,
                     requirements: Optional[Dict[str, Any]] = None) -> SystemEstimate:
    """Оценка «потянет ли компьютер 3ds Max `version`» (год или внутренний номер).

    Нет требований для версии — вердикт `unknown` («нет данных»), без выдумок.
    `system=None` — этот компьютер (`collect_system()`); `requirements` — подмена
    справочника для тестов. Исключений не бросает.
    """
    data = requirements if isinstance(requirements, dict) else load_requirements()
    year = _normalize_version(version) or str(version or "")
    entry = requirements_for(version, data)
    if entry is None:
        error = str(data.get("error") or "")
        message = (f"нет данных по версии {year or '—'}: в справочнике системных "
                   "требований этой версии нет" + (f" ({error})" if error else ""))
        return SystemEstimate(version=year, verdict=VERDICT_UNKNOWN, message=message,
                              requirements_source=str(data.get("source") or ""),
                              requirements_evidence="нет данных", system=system)
    info = system if system is not None else collect_system()
    details = (
        _check_os(info, entry.get("os")),
        _check_ram(info, entry.get("ram_gb")),
        _check_cpu(info, entry.get("cpu")),
        _check_gpu(info, entry.get("gpu")),
        _check_disk(info, entry.get("disk_gb")),
    )
    levels = [detail.level for detail in details]
    if all(level == LEVEL_UNKNOWN for level in levels):
        verdict = VERDICT_UNKNOWN
    elif LEVEL_LOW in levels:
        verdict = VERDICT_LOW
    elif LEVEL_TIGHT in levels:
        verdict = VERDICT_TIGHT
    else:
        verdict = VERDICT_OK
    problems = [detail.title for detail in details if detail.level == LEVEL_LOW]
    tight = [detail.title for detail in details if detail.level == LEVEL_TIGHT]
    unknown = [detail.title for detail in details if detail.level == LEVEL_UNKNOWN]
    if verdict == VERDICT_LOW:
        message = "не хватает: " + ", ".join(problems)
        if tight:
            message += "; на пределе: " + ", ".join(tight)
    elif verdict == VERDICT_TIGHT:
        message = "на пределе: " + ", ".join(tight)
    elif verdict == VERDICT_OK:
        message = "все проверенные параметры в норме"
        if unknown:
            message += " (не проверено: " + ", ".join(unknown) + ")"
    else:
        message = "недостаточно данных о компьютере"
    return SystemEstimate(
        version=year, verdict=verdict, message=message, details=details,
        requirements_source=str(entry.get("source") or data.get("source") or ""),
        requirements_evidence=str(entry.get("evidence") or data.get("evidence") or ""),
        system=info)


# --- Оценка под сцену .max ----------------------------------------------------------------

def _scene_fields(scene_info: Any) -> Dict[str, Any]:
    """Поля результата анализа сцены: `SceneAnalysisResult`, словарь или пусто."""
    if scene_info is None:
        return {}
    if isinstance(scene_info, dict):
        return dict(scene_info)
    fields: Dict[str, Any] = {}
    for name in ("scene", "status", "message", "nodes", "classes", "missing",
                 "max_version", "loaded"):
        if hasattr(scene_info, name):
            fields[name] = getattr(scene_info, name)
    ok = getattr(scene_info, "ok", None)
    if isinstance(ok, bool):
        fields["ok"] = ok
    return fields


def heavy_subsystems(classes: Iterable[Any]) -> List[str]:
    """Тяжёлые подсистемы (рендеры, симуляции, инстансеры) по именам классов объектов."""
    names = [str(item or "").lower() for item in (classes or ())]
    found: List[str] = []
    for keywords, label in HEAVY_CLASS_RULES:
        if label in found:
            continue
        if any(keyword in name for name in names for keyword in keywords):
            found.append(label)
    return found


def _scene_missing_stats(missing: Any) -> Tuple[int, int]:
    """(всего недостающих плагинов, из них «не хватает» — продукта нет в системе)."""
    items = list(missing or ())
    absent = 0
    for item in items:
        verdict = (item.get("verdict", "") if isinstance(item, dict)
                   else getattr(item, "verdict", ""))
        if str(verdict or "") == "missing":
            absent += 1
    return len(items), absent


def _scene_load_level(nodes: int, classes: Sequence[str]) -> Tuple[str, List[str]]:
    """Класс нагрузки сцены: по числу узлов, тяжёлые подсистемы поднимают до «средней»."""
    if nodes >= SCENE_NODES_HEAVY:
        level = LOAD_HEAVY
    elif nodes >= SCENE_NODES_MODERATE:
        level = LOAD_MODERATE
    else:
        level = LOAD_LIGHT
    heavy = heavy_subsystems(classes)
    if heavy and level == LOAD_LIGHT:
        level = LOAD_MODERATE
    return level, heavy


def estimate_for_scene(scene_info: Any, system: Optional[SystemInfo] = None) -> SceneEstimate:
    """Оценка нагрузки сцены `.max` и «справится ли железо» (эвристика, не замер памяти).

    `scene_info` — результат `scene_analysis.analyze_scene` (`SceneAnalysisResult`)
    или словарь с теми же полями (`status`/`ok`, `nodes`, `classes`, `missing`,
    `scene`). Нет анализа / анализ не удался / нет данных о содержимом — вердикт
    `unknown` и честное «недостаточно данных». Исключений не бросает.
    """
    fields = _scene_fields(scene_info)
    if not fields:
        return SceneEstimate(scene="", verdict=VERDICT_UNKNOWN,
                             message="недостаточно данных: анализ сцены не выполнялся "
                                     "(вкладка «Анализ сцены»)")
    scene = str(fields.get("scene") or "")
    ok = fields.get("ok")
    status = str(fields.get("status") or "").strip().lower()
    if ok is None:
        ok = (status == "ok") if status else bool(fields.get("loaded"))
    if not ok:
        reason = str(fields.get("message") or status or "анализ не выполнен").strip()
        return SceneEstimate(scene=scene, verdict=VERDICT_UNKNOWN,
                             message=f"недостаточно данных: {reason}")
    try:
        nodes = int(fields.get("nodes") or 0)
    except (TypeError, ValueError):
        nodes = 0
    classes = [str(item) for item in (fields.get("classes") or ()) if str(item or "").strip()]
    if nodes <= 0 and not classes:
        return SceneEstimate(scene=scene, verdict=VERDICT_UNKNOWN,
                             message="недостаточно данных: анализ не дал сведений о "
                                     "содержимом сцены (узлов 0, классов объектов 0)")
    level, heavy = _scene_load_level(nodes, classes)
    required_ram = SCENE_RAM_GB[level]
    info = system if system is not None else collect_system()
    ram = info.ram_gb if (info is not None and info.ram_gb and info.ram_gb > 0) else 0.0
    missing_total, missing_absent = _scene_missing_stats(fields.get("missing"))

    factors: List[str] = [
        f"узлов в сцене: {nodes}",
        f"классов объектов: {len(classes)}",
        f"класс нагрузки: {LOAD_LABELS[level]} (пороги: до {SCENE_NODES_MODERATE} узлов — "
        f"лёгкая, от {SCENE_NODES_HEAVY} — тяжёлая; эвристика)",
    ]
    if heavy:
        factors.append("тяжёлые подсистемы: " + ", ".join(heavy))
    if missing_total:
        factors.append(f"не хватает плагинов: {missing_total} "
                       f"(нет в системе: {missing_absent})")
    notes: List[str] = [
        "Оценка ориентировочная: по числу узлов и классам объектов из анализа сцены; "
        "реальное потребление зависит от геометрии, текстур, модификаторов и рендера.",
    ]
    if missing_total:
        notes.append("Сцена не откроется полностью: не хватает плагинов — "
                     f"{missing_total}; подробности — вкладка «Анализ сцены».")
    if not ram:
        verdict = VERDICT_UNKNOWN
        message = "недостаточно данных о железе (RAM не определена)"
        notes.append(f"Ориентир по RAM для такой сцены: {required_ram:.0f} ГБ.")
    elif ram >= required_ram:
        verdict = VERDICT_OK
        message = (f"{LOAD_LABELS[level]} сцена, железо справится "
                   f"(ориентир RAM {required_ram:.0f} ГБ, есть {ram:.1f} ГБ)")
    elif ram >= required_ram * 0.75:
        verdict = VERDICT_TIGHT
        message = (f"{LOAD_LABELS[level]} сцена, на пределе: RAM {ram:.1f} ГБ "
                   f"при ориентире {required_ram:.0f} ГБ")
    else:
        verdict = VERDICT_LOW
        message = (f"{LOAD_LABELS[level]} сцена, может не справиться: RAM {ram:.1f} ГБ "
                   f"при ориентире {required_ram:.0f} ГБ")
    return SceneEstimate(scene=scene, verdict=verdict, load_level=level, message=message,
                         required_ram_gb=required_ram, system_ram_gb=ram,
                         factors=tuple(factors), notes=tuple(notes))


# --- Текстовые отчёты (для «Журнала» и логов) --------------------------------------------

def format_system_estimate(estimate: SystemEstimate) -> str:
    """Текст отчёта оценки системы: компьютер, вердикт, проверки, оговорка."""
    lines = estimate.detail_lines()
    if estimate.system is not None:
        lines.insert(1, "Компьютер: " + estimate.system.summary_line())
    return "\n".join(lines)


def format_scene_estimate(estimate: SceneEstimate) -> str:
    """Текст отчёта оценки сцены: вердикт, факторы нагрузки, примечания, оговорка."""
    return "\n".join(estimate.detail_lines())


# --- §33: фильтры и сортировка таблицы «Оценка системы» ----------------------------------

DETAIL_SORT_PARAM = "param"     # столбец «Параметр»
DETAIL_SORT_LEVEL = "level"     # столбец «Оценка»
DETAIL_SORT_KEYS: Tuple[str, ...] = (DETAIL_SORT_PARAM, DETAIL_SORT_LEVEL)
DETAIL_SORT_LABELS: Dict[str, str] = {
    DETAIL_SORT_PARAM: "параметр",
    DETAIL_SORT_LEVEL: "оценка",
}
#: Порядок уровней при сортировке по столбцу «Оценка»: сначала то, что не в норме
LEVEL_ORDER: Dict[str, int] = {
    LEVEL_LOW: 0,
    LEVEL_TIGHT: 1,
    LEVEL_OK: 2,
    LEVEL_UNKNOWN: 3,
}


def detail_levels(details: Sequence[CheckDetail]) -> List[str]:
    """§33: значения фильтра «Оценка» — подписи уровней из строк (по важности)."""
    seen = {detail.level for detail in details}
    return [LEVEL_LABELS[level] for level in sorted(seen, key=lambda value: LEVEL_ORDER.get(
        value, 99))]


def filter_details(details: Sequence[CheckDetail], query: Any = "",
                   level: Any = "") -> List[CheckDetail]:
    """§33: фильтр таблицы «Оценка системы» — поиск (параметр/значения/примечание) и оценка."""
    needle = str(query or "").strip().lower()
    wanted_level = str(level or "").strip()
    result: List[CheckDetail] = []
    for detail in details:
        if wanted_level and wanted_level not in (detail.level, detail.level_label):
            continue
        if needle:
            haystack = " ".join((detail.title, detail.required, detail.actual,
                                 detail.level_label, detail.note)).lower()
            if needle not in haystack:
                continue
        result.append(detail)
    return result


def sort_details(details: Sequence[CheckDetail], key: Any = DETAIL_SORT_PARAM,
                 reverse: bool = False) -> List[CheckDetail]:
    """§33: сортировка таблицы «Оценка системы» — по параметру или по оценке."""
    chosen = str(key or DETAIL_SORT_PARAM)
    items = list(details)
    if chosen == DETAIL_SORT_LEVEL:
        items.sort(key=lambda d: (LEVEL_ORDER.get(d.level, 99),
                                  table_sort.natural_key(d.title)), reverse=bool(reverse))
    else:
        items.sort(key=lambda d: table_sort.natural_key(d.title), reverse=bool(reverse))
    return items
