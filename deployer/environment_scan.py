"""Скан окружения 3ds Max (B19, §11): рендеры, плагины, мосты, софт, патчи. Ядро без Qt.

Это **не** скан установленных скриптов в папках Max (он в `inventory.py`, B17), а обзор
стороннего ПО «вокруг» 3ds Max: рендереров (V-Ray, Corona, Vantage, Arnold/MAXtoA,
Redshift, Octane, FStorm), плагинов и пакетов, мостов (Cosmos, Substance, Quixel, HDR
Light Studio, Revit/Inventor DirectConnect), вспомогательных программ (Chaos License
Server, Vantage, Backburner) и патчей/сервис-паков 3ds Max. Назначение — перенос Max
на другой компьютер и оценка чужого ПК («что у него стоит»).

Источники (все — только чтение, ничего не устанавливается и не меняется):

1. **Список установленных программ** (реестр `Uninstall`, HKLM + WOW6432Node):
   `DisplayName` → классификация, `DisplayVersion` — версия, `InstallLocation` /
   `DisplayIcon` — путь. Отсюда видны, например, `V-Ray for 3dsmax 2024 for x64`,
   `MAXtoA for 3ds Max 2024`, `Adobe Substance 3D for 3ds Max 2022`,
   `Autodesk 3ds Max 2014 SP5` (патч).
2. **Известные папки вендоров** (`VENDOR_DIRS`): `Program Files\\Chaos Group\\V-Ray`,
   `…\\Scatter`, `Program Files\\Chaos\\Vantage`, `ProgramData\\Thinkbox` и т.п. Плюс
   подпапки по версиям Max (`V-Ray\\3ds Max 2024`) — для какой версии стоит продукт.
3. **`ApplicationPlugins`** (`%PROGRAMDATA%`, `Program Files\\Autodesk`, `%APPDATA%`):
   пакеты; имя/версия/серии Max — из `PackageContents.xml` (`compat.read_manifest`).
   Незнакомый пакет из `ApplicationPlugins` показывается как «пакет» (это заведомо
   окружение Max), незнакомое имя из Uninstall/папок — **не** показывается.

Как отличаем «окружение Max» от прочего софта: таблица правил `RULES` (вендор + тип +
продукт) по нормализованному имени; сама установка 3ds Max отсеивается (`BASE_MAX_RE`),
мессенджер «MAX», Photoshop, Maya, Cinema 4D и прочее под правила не попадают (правила
не ищут слово «max» само по себе). Неизвестное не выдумывается.

Один продукт — одна строка (`EnvComponent`): версии, версии Max, пути и источники
объединяются (`_Collector`), строки сортируются по типу и имени.

API:
* `classify(text) -> Match | None` — вендор/тип/продукт или `None` («не окружение Max»);
* `max_years(text) -> tuple[str, ...]` — годы Max из имени;
* `scan_environment(..., max_version="") -> list[EnvComponent]` — сам скан (источники можно
  подменить для headless-тестов: `entries`, `env`, `package_roots`, `vendor_dirs`);
  `max_version` — срез «окружение для 3ds Max <год>» (§20, `matches_max_version`);
* `filter_components` (поиск/тип/версия), `sort_components` (тип/вендор/имя/версия) — §20;
* `summary`/`summary_line`, `format_report` (txt), `to_json`, `write_report`.
"""
from __future__ import annotations

import json
import os
import re
import winreg
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from . import compat
from . import table_sort
from app_meta import APP_AUTHOR, APP_NAME, APP_TITLE, APP_VERSION

# --- Типы компонентов окружения -------------------------------------------------------
KIND_RENDER = "render"
KIND_PLUGIN = "plugin"
KIND_BRIDGE = "bridge"
KIND_SOFTWARE = "software"
KIND_PATCH = "patch"
KIND_PACKAGE = "package"

KIND_ORDER: Tuple[str, ...] = (KIND_RENDER, KIND_PLUGIN, KIND_BRIDGE, KIND_SOFTWARE,
                               KIND_PATCH, KIND_PACKAGE)
KIND_LABELS: Dict[str, str] = {
    KIND_RENDER: "рендер",
    KIND_PLUGIN: "плагин",
    KIND_BRIDGE: "мост",
    KIND_SOFTWARE: "софт",
    KIND_PATCH: "патч",
    KIND_PACKAGE: "пакет",
}

# --- Откуда пришло знание -------------------------------------------------------------
UNINSTALL_SOURCE = "Uninstall (реестр)"
FOLDER_SOURCE = "папка вендора"
PACKAGE_SOURCE = "ApplicationPlugins"

# Список установленных программ Windows
UNINSTALL_KEYS: Tuple[str, ...] = (
    r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
    r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall",
)

# Правдоподобные годы 3ds Max в именах продуктов (`MAXtoA_2024`, `Retopology3dsMax2024`
# тоже должны давать год, поэтому границы — по цифрам, а не по `\b`: «_» — символ слова)
MAX_YEAR_RANGE = (2009, 2030)
YEAR_RE = re.compile(r"(?<!\d)(20\d{2})(?!\d)")

# Патчи 3ds Max: сервис-пак / hotfix / update в названии
PATCH_HINT_RE = re.compile(r"\b(?:sp\s*\d+|service\s*pack|hotfix|update\s*\d+)\b")
# Сама установка Max (её находит `max_detect`) — это не «окружение»
BASE_MAX_RE = re.compile(r"^(?:autodesk\s+)?3ds\s*max\s+\d{4}(?:\s+\d+\s*bit)?$")


def _rx(pattern: str) -> "re.Pattern[str]":
    return re.compile(pattern, re.IGNORECASE)


@dataclass(frozen=True)
class Match:
    """Результат классификации: вендор, тип (`KIND_*`), каноническое имя продукта."""
    vendor: str
    kind: str
    product: str


@dataclass(frozen=True)
class Rule:
    """Правило «имя похоже на компонент окружения Max» — регулярка + вендор/тип/продукт."""
    pattern: "re.Pattern[str]"
    vendor: str
    kind: str
    product: str


# Порядок важен: специфичные правила идут раньше общих.
# Текст перед проверкой нормализуется: нижний регистр, разделители `\ / - _` → пробел,
# пробелы схлопываются (`_norm_text`), поэтому «V-Ray», «VRay», «v_ray» — одно и то же.
RULES: Tuple[Rule, ...] = (
    # --- рендеры ---
    Rule(_rx(r"\bv\s?ray(?![a-z])"), "Chaos", KIND_RENDER, "V-Ray"),
    Rule(_rx(r"\bcorona(?![a-z])"), "Chaos", KIND_RENDER, "Corona"),
    Rule(_rx(r"\bvantage(?![a-z])"), "Chaos", KIND_RENDER, "Chaos Vantage"),
    Rule(_rx(r"\bmaxtoa(?![a-z])|\barnold(?![a-z])"), "Autodesk", KIND_RENDER,
         "MAXtoA (Arnold)"),
    Rule(_rx(r"\bredshift(?![a-z])"), "Maxon", KIND_RENDER, "Redshift"),
    Rule(_rx(r"\boctane"), "OTOY", KIND_RENDER, "OctaneRender"),
    Rule(_rx(r"\bfstorm(?![a-z])"), "FStorm", KIND_RENDER, "FStorm"),
    # --- мосты / обмен с другими программами ---
    Rule(_rx(r"\bcosmos(?![a-z])"), "Chaos", KIND_BRIDGE, "Chaos Cosmos"),
    Rule(_rx(r"substance.*3ds\s*max"), "Adobe", KIND_BRIDGE,
         "Substance 3D for 3ds Max"),
    Rule(_rx(r"substance.*painter"), "Adobe", KIND_SOFTWARE, "Substance 3D Painter"),
    Rule(_rx(r"\bsubstance(?![a-z])"), "Adobe", KIND_SOFTWARE, "Substance 3D"),
    Rule(_rx(r"\bquixel(?![a-z])"), "Quixel", KIND_BRIDGE, "Quixel Bridge"),
    Rule(_rx(r"hdr\s*light\s*studio|\blightmap(?![a-z])"), "Lightmap", KIND_BRIDGE,
         "HDR Light Studio"),
    Rule(_rx(r"inventor\s+server\s+engine"), "Autodesk", KIND_BRIDGE,
         "Inventor Server Engine"),
    Rule(_rx(r"revit\s+interoperability"), "Autodesk", KIND_BRIDGE,
         "Revit Interoperability"),
    Rule(_rx(r"interoperability\s+engine\s+manager"), "Autodesk", KIND_BRIDGE,
         "Interoperability Engine Manager"),
    Rule(_rx(r"directconnect(?![a-z])"), "Autodesk", KIND_BRIDGE, "DirectConnect"),
    # --- плагины и пакеты ---
    Rule(_rx(r"\bphoenix(?![a-z])"), "Chaos", KIND_PLUGIN, "Phoenix FD"),
    Rule(_rx(r"chaos\s+(?:group\s+)?scatter|scatter\s+for\s+3ds\s*max"),
         "Chaos", KIND_PLUGIN, "Chaos Scatter"),
    Rule(_rx(r"\bforest\s*pack|\brailclone|\bitoo(?![a-z])"), "iToo Software", KIND_PLUGIN,
         "iToo Software (Forest Pack / RailClone)"),
    Rule(_rx(r"\bornatrix|\bephere(?![a-z])"), "Ephere", KIND_PLUGIN, "Ornatrix"),
    Rule(_rx(r"\bdeadline(?![a-z])"), "Thinkbox", KIND_SOFTWARE, "Deadline"),
    Rule(_rx(r"\bthinkbox|\bkrakatoa|\bstoke(?![a-z])"), "Thinkbox", KIND_PLUGIN,
         "Thinkbox (Krakatoa / Frost / Stoke)"),
    Rule(_rx(r"relink\s*bitmaps"), "Colin Senner", KIND_PLUGIN, "Relink Bitmaps"),
    Rule(_rx(r"curlipse"), "Kstudio", KIND_PLUGIN, "Curlipse"),
    Rule(_rx(r"\bnpower|\bpowertranslators"), "nPower Software", KIND_PLUGIN,
         "nPower / PowerTranslators"),
    Rule(_rx(r"polygon\s*cruncher"), "Mootools", KIND_PLUGIN, "Polygon Cruncher"),
    Rule(_rx(r"civilview"), "Autodesk", KIND_PLUGIN, "CivilView"),
    Rule(_rx(r"retopology"), "Autodesk", KIND_PLUGIN, "Retopology Tools"),
    Rule(_rx(r"advanced\s*modeling"), "Autodesk", KIND_PLUGIN,
         "Advanced Modeling Tools"),
    Rule(_rx(r"scene\s*converter"), "Autodesk", KIND_PLUGIN, "Scene Converter"),
    Rule(_rx(r"\bpopulate(?![a-z])"), "Autodesk", KIND_PLUGIN, "Populate Data"),
    Rule(_rx(r"colorcorrect"), "Cuneyt Ozdas", KIND_PLUGIN, "ColorCorrect"),
    # --- вспомогательный софт ---
    Rule(_rx(r"chaos\s+license\s*server|\bvrlservice(?![a-z])"), "Chaos", KIND_SOFTWARE,
         "Chaos License Server"),
    Rule(_rx(r"unified\s*login|unifiedlogin"), "Chaos", KIND_SOFTWARE,
         "Chaos Unified Login"),
    Rule(_rx(r"backburner"), "Autodesk", KIND_SOFTWARE, "Backburner"),
    Rule(_rx(r"megarender"), "MegaRender", KIND_SOFTWARE,
         "Megarender Collector Utility"),
)

# Известные папки вендоров: (переменная окружения, относительный путь, разбивать ли по
# подпапкам версий Max). Имя для классификации — сам относительный путь, поэтому папка
# без правила просто пропускается.
VENDOR_DIRS: Tuple[Tuple[str, str, bool], ...] = (
    ("PROGRAMFILES", r"Chaos Group\V-Ray", True),
    ("PROGRAMFILES", r"Chaos Group\Scatter", True),
    ("PROGRAMFILES", r"Chaos Group\Phoenix FD", True),
    ("PROGRAMFILES", r"Chaos Group\Chaos Cosmos", False),
    ("PROGRAMFILES", r"Chaos\Vantage", False),
    ("PROGRAMFILES", r"Chaos\Cosmos", False),
    ("PROGRAMFILES", r"Chaos\Phoenix FD", True),
    ("PROGRAMFILES", r"Chaos\UnifiedLogin", False),
    ("PROGRAMFILES", r"Chaos\VRLService", False),
    ("PROGRAMFILES", r"Redshift", True),
    ("PROGRAMFILES", r"Corona", True),
    ("PROGRAMFILES", r"Thinkbox", False),
    ("PROGRAMFILES", r"iToo Software", False),
    ("PROGRAMFILES", r"Ephere", False),
    ("PROGRAMFILES", r"Adobe\Adobe Substance 3D for 3ds Max", False),
    ("PROGRAMFILES", r"Adobe\Adobe Substance 3D Painter", False),
    ("PROGRAMFILES", r"nPower Software", False),
    ("PROGRAMDATA", r"Corona", False),
    ("PROGRAMDATA", r"Thinkbox", False),
    ("PROGRAMDATA", r"iToo Software", False),
    ("PROGRAMDATA", r"Ephere", False),
    ("PROGRAMDATA", r"Quixel", False),
    ("LOCALAPPDATA", r"Lightmap", False),
    ("APPDATA", r"Quixel", False),
)


# --- Классификация --------------------------------------------------------------------

def _norm_text(text: Any) -> str:
    """Нормализация имени: нижний регистр, `\\ / - _` → пробел, пробелы схлопнуты."""
    value = str(text or "").lower()
    for symbol in ("\\", "/", "-", "_"):
        value = value.replace(symbol, " ")
    return " ".join(value.split())


def _display(text: Any) -> str:
    """Имя как есть, только лишние пробелы убраны (для показа в списке/отчёте)."""
    return " ".join(str(text or "").split())


def classify(text: Any) -> Optional[Match]:
    """Отнести имя (DisplayName, папку, имя пакета) к окружению 3ds Max.

    `None` — это не окружение Max: сама установка 3ds Max (её находит `max_detect`),
    посторонний софт (Photoshop, Maya, Cinema 4D, мессенджер «MAX», архиваторы…)
    и всё, что не попало ни под одно правило `RULES`. Неизвестное не выдумываем.
    Патчи (`SP5`, `Service Pack`, `Hotfix`, `Update N`) идут отдельным типом `patch`
    и распознаются раньше правил.
    """
    value = _norm_text(text)
    if not value:
        return None
    if BASE_MAX_RE.match(value):
        return None
    if "3ds max" in value or "3dsmax" in value:
        if PATCH_HINT_RE.search(value):
            return Match("Autodesk", KIND_PATCH, _display(text))
    for rule in RULES:
        if rule.pattern.search(value):
            return Match(rule.vendor, rule.kind, rule.product)
    return None


def max_years(text: Any) -> Tuple[str, ...]:
    """Годы 3ds Max, упомянутые в имени: `V-Ray for 3dsmax 2024` → `('2024',)`.

    Эвристика: берутся годы из правдоподобного диапазона (`MAX_YEAR_RANGE`) — так у
    «V-Ray for 3dsmax 2014 for x64» получается `2014`, у «Chaos Vantage» — ничего.
    """
    low, high = MAX_YEAR_RANGE
    found = {int(match.group(1)) for match in YEAR_RE.finditer(str(text or ""))
             if low <= int(match.group(1)) <= high}
    return tuple(str(year) for year in sorted(found))


# --- Компонент окружения и сборка -----------------------------------------------------

@dataclass(frozen=True)
class EnvComponent:
    """Компонент окружения Max: продукт, вендор, тип, версии, версии Max, пути, источники."""
    name: str
    vendor: str = ""
    kind: str = KIND_PLUGIN
    versions: Tuple[str, ...] = ()        # версии продукта, как в источнике
    max_versions: Tuple[str, ...] = ()    # для каких версий Max стоит (годы)
    paths: Tuple[str, ...] = ()           # папка/файл/пакет
    sources: Tuple[str, ...] = ()         # Uninstall / папка вендора / ApplicationPlugins
    display_names: Tuple[str, ...] = ()   # исходные имена (DisplayName, имя пакета)

    @property
    def kind_label(self) -> str:
        """Подпись типа для таблицы: «рендер», «плагин», «мост», «софт», «патч», «пакет»."""
        return KIND_LABELS.get(self.kind, self.kind)

    @property
    def version(self) -> str:
        """Версии продукта одной строкой (`'6.10.06, 6.10.06.00001'`) или пусто."""
        return ", ".join(self.versions)

    @property
    def max_version(self) -> str:
        """Версии Max одной строкой (`'2014, 2022, 2024'`) или пусто."""
        return ", ".join(self.max_versions)

    @property
    def path(self) -> str:
        """Первый (обычно самый информативный) путь."""
        return self.paths[0] if self.paths else ""

    @property
    def source(self) -> str:
        """Источники одной строкой."""
        return ", ".join(self.sources)

    def to_dict(self) -> Dict[str, Any]:
        """Словарь для JSON-отчёта."""
        return {
            "name": self.name,
            "vendor": self.vendor,
            "kind": self.kind,
            "kind_label": self.kind_label,
            "versions": list(self.versions),
            "max_versions": list(self.max_versions),
            "paths": list(self.paths),
            "sources": list(self.sources),
            "display_names": list(self.display_names),
        }


def _append_unique(items: List[str], value: Any) -> None:
    """Добавить строку в список, если её там ещё нет (пустые не добавляются)."""
    text = str(value or "").strip()
    if text and text not in items:
        items.append(text)


class _Collector:
    """Сборка компонентов: один продукт — одна строка, версии/пути/источники объединены."""

    def __init__(self) -> None:
        self._items: Dict[Tuple[str, str], Dict[str, Any]] = {}

    def add(self, match: Match, *, version: Any = "", max_versions: Sequence[str] = (),
            path: Any = "", source: str = "", display_name: Any = "") -> None:
        """Добавить находку; ключ — (тип, имя продукта), регистр имени не важен."""
        key = (match.kind, match.product.lower())
        entry = self._items.get(key)
        if entry is None:
            entry = {"name": match.product, "vendor": match.vendor, "kind": match.kind,
                     "versions": [], "max_versions": [], "paths": [], "sources": [],
                     "display_names": []}
            self._items[key] = entry
        _append_unique(entry["versions"], version)
        for year in max_versions or ():
            _append_unique(entry["max_versions"], year)
        _append_unique(entry["paths"], path)
        _append_unique(entry["sources"], source)
        _append_unique(entry["display_names"], display_name)

    def components(self) -> List[EnvComponent]:
        """Список компонентов: по типу (`KIND_ORDER`), затем по имени."""
        result: List[EnvComponent] = []
        for entry in self._items.values():
            years = sorted(entry["max_versions"], key=lambda value: (len(value), value))
            result.append(EnvComponent(
                name=entry["name"], vendor=entry["vendor"], kind=entry["kind"],
                versions=tuple(entry["versions"]), max_versions=tuple(years),
                paths=tuple(entry["paths"]), sources=tuple(entry["sources"]),
                display_names=tuple(entry["display_names"])))
        order = {kind: index for index, kind in enumerate(KIND_ORDER)}
        result.sort(key=lambda item: (order.get(item.kind, len(KIND_ORDER)),
                                      item.name.lower()))
        return result


# --- Источник 1: список установленных программ (реестр Uninstall) ----------------------

def _read_values(key) -> Dict[str, str]:
    """Значения ключа реестра в словарь (имена в нижнем регистре)."""
    values: Dict[str, str] = {}
    try:
        count = winreg.QueryInfoKey(key)[1]
    except OSError:
        return values
    for index in range(count):
        try:
            name, value, _kind = winreg.EnumValue(key, index)
        except OSError:
            continue
        values[str(name).lower()] = str(value or "")
    return values


def read_uninstall_entries(keys: Sequence[str] = UNINSTALL_KEYS,
                           log_error: Optional[Callable[[str], None]] = None
                           ) -> List[Dict[str, str]]:
    """Список установленных программ (только чтение): `name`, `publisher`, `version`,
    `location`, `icon`, `key`. Нет ветки/нет доступа — пусто, скан не падает."""
    entries: List[Dict[str, str]] = []
    for key_path in keys:
        try:
            root = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path)
        except OSError:
            continue                       # ветки нет — нормально (например, WOW6432Node)
        with root:
            try:
                count = winreg.QueryInfoKey(root)[0]
            except OSError:
                continue
            for index in range(count):
                try:
                    sub_name = winreg.EnumKey(root, index)
                except OSError:
                    continue
                try:
                    with winreg.OpenKey(root, sub_name) as sub:
                        values = _read_values(sub)
                except OSError as error:
                    if log_error:
                        log_error(f"Ошибка чтения Uninstall «{sub_name}»: {error}")
                    continue
                name = values.get("displayname", "").strip()
                if not name:
                    continue
                entries.append({"key": sub_name, "name": name,
                                "publisher": values.get("publisher", ""),
                                "version": values.get("displayversion", ""),
                                "location": values.get("installlocation", ""),
                                "icon": values.get("displayicon", "")})
    return entries


def _icon_dir(icon: Any) -> str:
    """Папка из `DisplayIcon`: `"C:\\…\\x.exe",0` → `C:\\…`; пусто — если иконки нет
    или она указывает на служебную папку `uninstall` (у V-Ray, Vantage, UnifiedLogin
    `DisplayIcon` = `…\\<версия>\\uninstall\\Uninstall.exe` — это не место установки)."""
    value = str(icon or "").split(",")[0].strip().strip('"')
    if not value:
        return ""
    try:
        parent = Path(value).parent
    except (OSError, ValueError):
        return ""
    if parent.name.lower() == "uninstall":
        return ""
    return str(parent)


def _scan_entries(entries: Sequence[Dict[str, str]], collector: _Collector) -> int:
    """Разобрать записи Uninstall: только знакомые вендоры/продукты, остальное — мимо."""
    added = 0
    for entry in entries:
        name = str(entry.get("name") or entry.get("displayname") or "")
        match = classify(name)
        if match is None:
            continue
        location = str(entry.get("location") or entry.get("installlocation") or "").strip()
        icon = entry.get("icon") or entry.get("displayicon") or ""
        version = str(entry.get("version") or entry.get("displayversion") or "").strip()
        collector.add(match, version=version, max_versions=max_years(name),
                      path=location or _icon_dir(icon), source=UNINSTALL_SOURCE,
                      display_name=_display(name))
        added += 1
    return added


# --- Источник 2: известные папки вендоров ---------------------------------------------

def _scan_vendor_folders(collector: _Collector, environment: Dict[str, str],
                         vendor_dirs: Sequence[Tuple[str, str, bool]]) -> int:
    """Папки вендоров из `VENDOR_DIRS`: есть папка — есть компонент.

    Если `expand=True` и внутри лежат папки версий Max (`V-Ray\\3ds Max 2024`), каждая
    такая подпапка даёт свою версию Max; иначе — одна запись без версии Max.
    """
    added = 0
    for env_var, relative, expand in vendor_dirs:
        base = environment.get(env_var)
        if not base:
            continue
        folder = Path(base) / relative
        try:
            if not folder.is_dir():
                continue
        except OSError:
            continue
        match = classify(relative.replace("\\", " "))
        if match is None:
            continue                    # папка без правила — не выдумываем продукт
        subdirs: List[Tuple[str, Path]] = []
        if expand:
            try:
                for sub in sorted(folder.iterdir(), key=lambda p: p.name.lower()):
                    try:
                        if not sub.is_dir():
                            continue
                    except OSError:
                        continue
                    for year in max_years(sub.name):
                        subdirs.append((year, sub))
            except OSError:
                subdirs = []
        if subdirs:
            for year, sub in subdirs:
                collector.add(match, max_versions=(year,), path=str(sub),
                              source=FOLDER_SOURCE, display_name=folder.name)
        else:
            collector.add(match, path=str(folder), source=FOLDER_SOURCE,
                          display_name=folder.name)
        added += 1
    return added


# --- Источник 3: ApplicationPlugins (пакеты) ------------------------------------------

def package_roots(environment: Optional[Dict[str, str]] = None) -> List[Path]:
    """Существующие папки `ApplicationPlugins`: ProgramData → Program Files → %APPDATA%."""
    env = dict(os.environ) if environment is None else environment
    roots: List[Path] = []
    for env_var in ("PROGRAMDATA", "PROGRAMFILES", "APPDATA"):
        base = env.get(env_var)
        if base:
            roots.append(Path(base) / "Autodesk" / "ApplicationPlugins")
    return [root for root in roots if _is_dir(root)]


def _is_dir(path: Any) -> bool:
    """Папка существует (ошибки доступа/пустой путь — False, скан не падает)."""
    try:
        return Path(path).is_dir()
    except (OSError, TypeError, ValueError):
        return False


def _package_years(manifest: Any, package_name: str) -> Tuple[str, ...]:
    """Версии Max пакета: из манифеста (`SeriesMin`/`SeriesMax`), иначе из имени папки."""
    years: List[int] = []
    if manifest is not None:
        for value in (manifest.series_min, manifest.series_max):
            year = compat.series_year(value)
            if year:
                years.append(year)
        low, high = manifest.min_year, manifest.max_year
        if low and high and 0 < high - low <= 10:
            years.extend(range(low, high + 1))
    if not years:
        return max_years(package_name)
    return tuple(str(year) for year in sorted(set(years)))


def _scan_packages(collector: _Collector, roots: Sequence[Any]) -> int:
    """Пакеты `ApplicationPlugins`. Незнакомый пакет — тип «пакет» (место заведомо
    относится к Max); имя/версия — из `PackageContents.xml`, если он читается."""
    added = 0
    for root in roots:
        if not _is_dir(root):
            continue
        try:
            packages = sorted(Path(root).iterdir(), key=lambda p: p.name.lower())
        except OSError:
            continue
        for package in packages:
            if not _is_dir(package):
                continue
            manifest_path = Path(package) / compat.MANIFEST_NAME
            manifest = (compat.read_manifest(manifest_path)
                        if manifest_path.is_file() else None)
            display = (manifest.name if manifest is not None and manifest.name
                       else package.name)
            match = (classify(display) or classify(package.name)
                     or Match("", KIND_PACKAGE, _display(display)))
            version = manifest.app_version if manifest is not None else ""
            collector.add(match, version=version,
                          max_versions=_package_years(manifest, package.name),
                          path=str(package), source=PACKAGE_SOURCE,
                          display_name=_display(display))
            added += 1
    return added


# --- Сортировка и фильтры (§20 A03) ---------------------------------------------------

# Подпись пункта «вся система» в выпадающем списке версии Max
SYSTEM_VERSION_LABEL = "Вся система"

SORT_KIND = "kind"
SORT_VENDOR = "vendor"
SORT_NAME = "name"
SORT_VERSION = "version"
SORT_MAXVERSION = "max_version"            # §33: сортировка по столбцу «3ds Max»
SORT_KEYS: Tuple[str, ...] = (SORT_KIND, SORT_VENDOR, SORT_NAME, SORT_VERSION,
                              SORT_MAXVERSION)
SORT_LABELS: Dict[str, str] = {
    SORT_KIND: "тип → имя",
    SORT_VENDOR: "вендор → имя",
    SORT_NAME: "имя",
    SORT_VERSION: "версия (новее сверху)",
    SORT_MAXVERSION: "версия 3ds Max",
}


def version_key(text: Any) -> Tuple[int, ...]:
    """`'6.10.06'` → (6, 10, 6); нечисловое — пустой кортеж (ключ сортировки по версии)."""
    return tuple(int(chunk) for chunk in re.findall(r"\d+", str(text or ""))[:4])


def matches_max_version(component: EnvComponent, max_version: Any) -> bool:
    """Подходит ли компонент срезу «окружение для 3ds Max <год>».

    Компонент с известными версиями Max остаётся, только если среди них есть выбранная;
    компонент без привязки к версии (Chaos Vantage, Deadline, Cosmos…) — общий для системы
    и остаётся всегда. `max_version` пустая — подходит всё («вся система»).
    """
    year = str(max_version or "").strip()
    if not year:
        return True
    if not component.max_versions:
        return True
    return year in component.max_versions


def filter_components(components: Sequence[EnvComponent], query: Any = "", kind: Any = "",
                      max_version: Any = "") -> List[EnvComponent]:
    """Фильтр «Окружения Max»: поиск (имя/вендор/путь), тип (`KIND_*` или подпись типа) и версия Max."""
    needle = str(query or "").strip().lower()
    wanted_kind = str(kind or "").strip()
    if wanted_kind in ("all", "все"):
        wanted_kind = ""
    result: List[EnvComponent] = []
    for component in components:
        if wanted_kind and wanted_kind not in (component.kind, component.kind_label):
            continue
        if not matches_max_version(component, max_version):
            continue
        if needle:
            haystack = " ".join((component.name, component.vendor, component.kind_label,
                                 component.version, component.max_version, component.path,
                                 " ".join(component.display_names),
                                 " ".join(component.sources))).lower()
            if needle not in haystack:
                continue
        result.append(component)
    return result


def sort_components(components: Sequence[EnvComponent],
                    key: Any = SORT_KIND, reverse: bool = False) -> List[EnvComponent]:
    """Сортировка «Окружения Max»: по типу (`KIND_ORDER`), вендору, имени или версии продукта.

    §33: `reverse=True` — обратный порядок (кнопка направления ↓ / клик по заголовку);
    столбец «3ds Max» — ключ `SORT_MAXVERSION` (версии Max как числа).
    """
    order = {kind: index for index, kind in enumerate(KIND_ORDER)}
    items = list(components)
    if key == SORT_VENDOR:
        items.sort(key=lambda item: (item.vendor.lower(), item.name.lower()),
                   reverse=bool(reverse))
    elif key == SORT_NAME:
        items.sort(key=lambda item: item.name.lower(), reverse=bool(reverse))
    elif key == SORT_VERSION:
        items.sort(key=lambda item: (tuple(-part for part in version_key(item.version)),
                                     item.name.lower()), reverse=bool(reverse))
    elif key == SORT_MAXVERSION:
        items.sort(key=lambda item: (table_sort.natural_key(item.max_version),
                                     item.name.lower()), reverse=bool(reverse))
    else:
        items.sort(key=lambda item: (order.get(item.kind, len(KIND_ORDER)), item.name.lower()),
                   reverse=bool(reverse))
    return items


# --- Скан целиком ---------------------------------------------------------------------

def scan_environment(entries: Optional[Sequence[Dict[str, str]]] = None,
                     env: Optional[Dict[str, str]] = None,
                     package_roots_override: Optional[Sequence[Any]] = None,
                     vendor_dirs: Optional[Sequence[Tuple[str, str, bool]]] = None,
                     log: Optional[Callable[[str], None]] = None,
                     log_error: Optional[Callable[[str], None]] = None,
                     max_version: Any = ""
                     ) -> List[EnvComponent]:
    """Скан окружения 3ds Max: список компонентов (только чтение).

    `entries` — подмена списка установленных программ (по умолчанию читается реестр
    `Uninstall`), `env` — подмена переменных окружения (`PROGRAMFILES`, `PROGRAMDATA`,
    `APPDATA`, `LOCALAPPDATA`), `package_roots_override` — подмена папок
    `ApplicationPlugins`, `vendor_dirs` — подмена `VENDOR_DIRS`. Всё это для
    headless-тестов на temp-дереве; в программе достаточно `scan_environment()`.

    §20 A03: `max_version` — срез «окружение для 3ds Max <год>»: остаются компоненты,
    привязанные к этой версии, и общие для системы (без привязки к версии); пусто —
    вся система (`matches_max_version`).

    Ничего не устанавливает, не удаляет и не пишет: только чтение реестра и папок.
    """
    environment = dict(os.environ) if env is None else dict(env)
    collector = _Collector()
    raw_entries = (list(read_uninstall_entries(log_error=log_error))
                   if entries is None else list(entries))
    _scan_entries(raw_entries, collector)
    _scan_vendor_folders(collector, environment,
                         VENDOR_DIRS if vendor_dirs is None else vendor_dirs)
    roots = (package_roots(environment) if package_roots_override is None
             else [Path(root) for root in package_roots_override])
    _scan_packages(collector, roots)
    components = collector.components()
    if str(max_version or "").strip():
        components = filter_components(components, max_version=max_version)
    if log:
        log(f"🔎 Окружение 3ds Max: {summary_line(components)}")
    return components


# --- Сводка и отчёты ------------------------------------------------------------------

def summary(components: Sequence[EnvComponent]) -> Dict[str, int]:
    """Сколько компонентов каждого типа (ключи — `KIND_ORDER`, нули тоже есть)."""
    counts = {kind: 0 for kind in KIND_ORDER}
    for component in components:
        counts[component.kind] = counts.get(component.kind, 0) + 1
    return counts


def summary_line(components: Sequence[EnvComponent]) -> str:
    """Короткая сводка: `Компонентов: 18 (рендер: 4, плагин: 9, …)`."""
    counts = summary(components)
    parts = [f"{KIND_LABELS.get(kind, kind)}: {counts[kind]}"
             for kind in KIND_ORDER if counts.get(kind)]
    tail = f" ({', '.join(parts)})" if parts else ""
    return f"Компонентов: {len(components)}{tail}"


def _component_line(component: EnvComponent) -> str:
    """Строка компонента для текстового отчёта (с путём и источниками)."""
    parts = [component.name]
    if component.vendor:
        parts.append(f"[{component.vendor}]")
    if component.versions:
        parts.append("версия: " + ", ".join(component.versions))
    if component.max_versions:
        parts.append("3ds Max: " + ", ".join(component.max_versions))
    line = " ".join(parts)
    tail: List[str] = []
    if component.paths:
        extra = f" (+{len(component.paths) - 1})" if len(component.paths) > 1 else ""
        tail.append(f"путь: {component.paths[0]}{extra}")
    if component.sources:
        tail.append("источник: " + ", ".join(component.sources))
    if tail:
        line += "\n    " + "; ".join(tail)
    return line


def format_report(components: Sequence[EnvComponent],
                  when: Optional[datetime] = None) -> str:
    """Текстовый отчёт «Окружение Max» — для переноса на другой ПК и оценки чужого ПК."""
    stamp = (when or datetime.now()).strftime("%d.%m.%Y %H:%M")
    lines = [
        f"Окружение 3ds Max — отчёт {APP_TITLE} {APP_VERSION} ({APP_AUTHOR})",
        f"Дата: {stamp}",
        f"Компьютер: {os.environ.get('COMPUTERNAME', '') or '—'}",
        summary_line(components),
        "",
    ]
    for kind in KIND_ORDER:
        group = [item for item in components if item.kind == kind]
        if not group:
            continue
        lines.append(f"== {KIND_LABELS.get(kind, kind).upper()} ({len(group)}) ==")
        lines.extend("* " + _component_line(item) for item in group)
        lines.append("")
    if not components:
        lines.append("Ничего не найдено: окружение 3ds Max на этом компьютере не обнаружено.")
    return "\n".join(lines).rstrip() + "\n"


def to_json(components: Sequence[EnvComponent], when: Optional[datetime] = None) -> str:
    """Тот же отчёт в JSON: `app`, `computer`, `generated`, `counts`, `components`."""
    payload = {
        "generated": (when or datetime.now()).isoformat(timespec="seconds"),
        "app": {"code": APP_NAME, "title": APP_TITLE, "version": APP_VERSION,
                "author": APP_AUTHOR},
        "computer": os.environ.get("COMPUTERNAME", ""),
        "counts": summary(components),
        "components": [item.to_dict() for item in components],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def write_report(components: Sequence[EnvComponent], path: Any,
                 fmt: str = "") -> Path:
    """Записать отчёт в файл: `txt` или `json` (по `fmt` или расширению файла)."""
    target = Path(path)
    kind = (fmt or target.suffix.lstrip(".") or "txt").lower()
    if kind not in ("txt", "json"):
        kind = "txt"
    text = to_json(components) if kind == "json" else format_report(components)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target
