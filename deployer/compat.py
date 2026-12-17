"""Анализ совместимости файла с выбранной версией 3ds Max (§9, B15). Ядро без Qt.

Правило Заказчика: **предупреждение — не запрет.** Модуль только сообщает, что файл
заявлен для другой версии 3ds Max; установка при этом не блокируется.

Источники данных (по убыванию надёжности):

* **манифест пакета** — `PackageContents.xml` рядом с файлом (в папке файла или выше,
  до 3 уровней: `…\\<Пакет>\\PackageContents.xml` для `…\\<Пакет>\\Contents\\plugins\\x.dlu`):
  `SeriesMin`/`SeriesMax` из `<RuntimeRequirements>`. На реальных пакетах (16 в
  `ProgramData\\Autodesk\\ApplicationPlugins`, 16.12.2026) значения — обычные годы:
  `SeriesMin="2024" SeriesMax="2024"`;
* **эвристика для `.ms/.mse`**: `maxVersion()` в сравнениях (`maxVersion() >= 24000` →
  внутренний номер 24 → 3ds Max 2022) и упоминание года рядом со словом «max»
  («3ds Max 2024», «Max 2022+»). Это догадка, а не факт — так и пишется в сообщении;
* **плагин без манифеста** (`.dll/.dlm/.dlu/.dlt/.flt`, §23: `.dlo/.dlr/.dle/.dla/.gup`) — общее предупреждение:
  совместимость не заявлена.

Ответ — `CompatVerdict`: `level` (`none` — данных нет / `ok` — совместимость заявлена /
`warning` — предупреждение), `message`, `source` (`manifest` / `heuristic` / `none`),
`series_min`, `series_max` (годы строкой для записи в отчёт).
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Any, List, Optional, Tuple

# Имя файла манифеста пакета Autodesk ApplicationPlugins
MANIFEST_NAME = "PackageContents.xml"
# Расширения плагинов (в т.ч. новые §9: .dlu, .dlt, .flt; §23, B28: .dlo, .dlr, .dle, .dla, .gup)
PLUGIN_EXTS = (".dll", ".dlm", ".dlu", ".dlt", ".flt", ".dlo", ".dlr", ".dle", ".dla", ".gup")
# Скрипты, для которых работает эвристика
SCRIPT_EXTS = (".ms", ".mse")

# Сколько байт .ms/.mse читаем для эвристики
SCRIPT_PEEK_BYTES = 256 * 1024

# Внутренний номер версии ↔ год: 12.0 = 2010, 16.0 = 2014, 24.0 = 2022, 26.0 = 2024
INTERNAL_YEAR_OFFSET = 1998
# maxVersion() возвращает внутренний номер ×1000 (3ds Max 2024 → 26000)
INTERNAL_THRESHOLD = 12000
# Правдоподобные годы для упоминаний в тексте скрипта
YEAR_RANGE = (2009, 2035)

_MAXVERSION_RE = re.compile(r"maxversion\s*\(\s*\)\s*(>=|>|<=|<|==|!=)\s*(\d{3,6})")
_YEAR_MENTION_RE = re.compile(r"(?:3ds\s*max|3dsmax|\bmax)\D{0,8}((?:19|20)\d{2})", re.IGNORECASE)


def series_year(value: Any) -> Optional[int]:
    """`'2024'` / `'R2024'` / `'24'` / `'26000'` → год; непонятное значение → `None`."""
    text = str(value or "").strip().upper()
    if text.startswith("R"):
        text = text[1:]
    if not text.isdigit():
        return None
    number = int(text)
    if number >= INTERNAL_THRESHOLD:      # 26000 → 26.0
        number //= 1000
    if number >= 1998:                    # уже год
        return number
    if 12 <= number <= 99:                # внутренний номер 12…99 → 2010…2097
        return number + INTERNAL_YEAR_OFFSET
    return None


def _maxversion_year(number: str) -> Optional[int]:
    """Число из `maxVersion() >= N`: внутренний номер (24000 → 2022) или год напрямую."""
    value = int(number)
    if value >= INTERNAL_THRESHOLD:
        internal = value // 1000
        return internal + INTERNAL_YEAR_OFFSET if 12 <= internal <= 99 else None
    if value >= 1998:
        return value
    return None


@dataclass(frozen=True)
class PackageManifest:
    """Разобранный `PackageContents.xml`: имя пакета, версия и диапазон серий Max."""
    path: Path
    package_root: Path
    name: str = ""
    app_version: str = ""
    series_min: str = ""      # год строкой; "" — не указан
    series_max: str = ""

    @property
    def min_year(self) -> Optional[int]:
        return series_year(self.series_min)

    @property
    def max_year(self) -> Optional[int]:
        return series_year(self.series_max)

    @property
    def series_label(self) -> str:
        """Человеческое описание диапазона: «2022–2024», «2024» или «не указан»."""
        low, high = self.min_year, self.max_year
        if low and high and low != high:
            return f"{low}–{high}"
        year = high or low
        return str(year) if year else "не указан"


@dataclass(frozen=True)
class CompatVerdict:
    """Итог проверки совместимости: предупреждение (не запрет) или «данных нет»."""
    level: str = "none"          # none | ok | warning
    message: str = ""
    source: str = "none"         # manifest | heuristic | none
    series_min: str = ""
    series_max: str = ""

    @property
    def is_warning(self) -> bool:
        return self.level == "warning"

    def log_line(self, file_name: str = "") -> str:
        """Строка для «Журнала»/«Отчёта установки»; пустая, если сообщать нечего."""
        if not self.message:
            return ""
        mark = "⚠️" if self.is_warning else "ℹ️"
        name = f" {file_name}:" if file_name else ""
        return f"{mark} Совместимость{name} {self.message}"



def find_manifest(file: Path, depth: int = 3) -> Optional[Path]:
    """Найти `PackageContents.xml` рядом с файлом: его папка и до `depth` уровней выше."""
    try:
        current = Path(file).resolve().parent
    except OSError:
        current = Path(file).parent
    for _ in range(max(depth, 1)):
        candidate = current / MANIFEST_NAME
        if candidate.is_file():
            return candidate
        if current.parent == current:
            break
        current = current.parent
    return None


def read_manifest(manifest_path: Path) -> Optional[PackageManifest]:
    """Прочитать `PackageContents.xml`: `SeriesMin`/`SeriesMax` из `<RuntimeRequirements>`.

    Битый/не тот XML — `None` (совместимость просто не будет заявлена, установку не ломаем).
    """
    path = Path(manifest_path)
    try:
        root = ET.parse(str(path)).getroot()
    except (OSError, ET.ParseError):
        return None
    if root is None or root.tag.split("}")[-1] != "ApplicationPackage":
        return None

    mins: List[int] = []
    maxs: List[int] = []
    for element in root.iter():
        if element.tag.split("}")[-1] != "RuntimeRequirements":
            continue
        low = series_year(element.attrib.get("SeriesMin"))
        high = series_year(element.attrib.get("SeriesMax"))
        if low:
            mins.append(low)
        if high:
            maxs.append(high)
    return PackageManifest(path=path, package_root=path.parent,
                           name=str(root.attrib.get("Name") or ""),
                           app_version=str(root.attrib.get("AppVersion") or ""),
                           series_min=str(min(mins)) if mins else "",
                           series_max=str(max(maxs)) if maxs else "")


@dataclass(frozen=True)
class ScriptHint:
    """Догадки по тексту `.ms/.mse`: что скрипт требует (`maxVersion()`) и что упоминает."""
    min_year: Optional[int] = None
    max_year: Optional[int] = None
    uses_maxversion: bool = False
    mentions: Tuple[int, ...] = ()


def script_hint(file: Path, limit: int = SCRIPT_PEEK_BYTES) -> ScriptHint:
    """Эвристика по тексту скрипта: `maxVersion()` в сравнениях и упоминания года Max."""
    try:
        with open(file, "rb") as f:
            text = f.read(limit).decode("utf-8", errors="ignore")
    except OSError:
        return ScriptHint()
    minimum: Optional[int] = None
    maximum: Optional[int] = None
    uses_maxversion = False
    for match in _MAXVERSION_RE.finditer(text.lower()):
        uses_maxversion = True
        year = _maxversion_year(match.group(2))
        if year is None:
            continue
        if match.group(1) in (">=", ">"):
            minimum = year if minimum is None else max(minimum, year)
        else:
            maximum = year if maximum is None else min(maximum, year)

    low, high = YEAR_RANGE
    mentions = sorted({int(m.group(1)) for m in _YEAR_MENTION_RE.finditer(text)
                       if low <= int(m.group(1)) <= high})
    return ScriptHint(min_year=minimum, max_year=maximum, uses_maxversion=uses_maxversion,
                      mentions=tuple(mentions))


def _manifest_verdict(manifest: PackageManifest, max_version: str,
                      target_year: Optional[int]) -> CompatVerdict:
    """Сравнить `SeriesMin`/`SeriesMax` манифеста с выбранной версией Max."""
    label = manifest.series_label
    low, high = manifest.min_year, manifest.max_year
    common = dict(source="manifest", series_min=manifest.series_min,
                  series_max=manifest.series_max)
    if target_year is None:
        return CompatVerdict(level="ok", message=f"пакет заявлен для 3ds Max {label}; выбранная "
                                                 f"версия не распознана — совместимость "
                                                 f"не проверена", **common)
    if low and target_year < low:
        return CompatVerdict(level="warning",
                             message=f"пакет заявлен для 3ds Max {label}, выбрана {max_version} — "
                                     f"может не работать; установка продолжена", **common)
    if high and target_year > high:
        return CompatVerdict(level="warning",
                             message=f"пакет заявлен для 3ds Max {label}, выбрана {max_version} — "
                                     f"может не работать; установка продолжена", **common)
    return CompatVerdict(level="ok", message=f"пакет заявлен для 3ds Max {label}, выбрана "
                                             f"{max_version} — совместимость заявлена", **common)


def _script_verdict(file: Path, max_version: str, target_year: Optional[int]) -> CompatVerdict:
    """Эвристика для `.ms/.mse`: предупреждение, если скрипт явно требует другую версию Max."""
    hint = script_hint(file)
    common = dict(source="heuristic")
    if target_year is None:
        return CompatVerdict()
    if hint.min_year and target_year < hint.min_year:
        return CompatVerdict(level="warning",
                             message=f"скрипт требует 3ds Max {hint.min_year} или новее "
                                     f"(maxVersion()), выбрана {max_version} — может не работать; "
                                     f"установка продолжена", **common)
    if hint.max_year and target_year > hint.max_year:
        return CompatVerdict(level="warning",
                             message=f"скрипт рассчитан на 3ds Max до {hint.max_year} "
                                     f"(maxVersion()), выбрана {max_version} — может не работать; "
                                     f"установка продолжена", **common)
    newest = max(hint.mentions) if hint.mentions else None
    if newest and newest > target_year:
        return CompatVerdict(level="warning",
                             message=f"в скрипте упомянут 3ds Max {newest}, выбрана {max_version} — "
                                     f"может не работать (эвристика); установка продолжена",
                             **common)
    if hint.uses_maxversion:
        return CompatVerdict(level="ok", message="скрипт сам проверяет версию (maxVersion())",
                             **common)
    return CompatVerdict()


def check(file: Path, max_version: str) -> CompatVerdict:
    """Проверить совместимость файла с выбранной версией Max. Ничего не блокирует и не пишет."""
    source = Path(file)
    ext = source.suffix.lower()
    target_year = series_year(max_version)

    manifest_path = find_manifest(source)
    if manifest_path is not None:
        manifest = read_manifest(manifest_path)
        if manifest is not None:
            return _manifest_verdict(manifest, str(max_version or ""), target_year)

    if ext in SCRIPT_EXTS:
        return _script_verdict(source, str(max_version or ""), target_year)
    if ext in PLUGIN_EXTS:
        return CompatVerdict(level="warning", source="none",
                             message=(f"у плагина нет {MANIFEST_NAME} — совместимость не заявлена, "
                                      f"в 3ds Max {max_version or 'выбранной версии'} может "
                                      f"не работать; установка продолжена"))
    return CompatVerdict()
