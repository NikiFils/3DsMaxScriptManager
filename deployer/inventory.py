"""Скан установленного в 3ds Max (B17) и удаление «чужого» (§8). Ядро без Qt.

Что сканируется — только верхний уровень стандартных папок (файлы и папки-компоненты):

* системные: `<корень Max>\\scripts`, `\\plugins`, `\\macroScripts` (стоковые `Macro_*.mcr`
  пропускаются — их по 90–103 в каждой версии);
* пользовательские: `%LOCALAPPDATA%\\Autodesk\\3dsMax\\<год> - 64bit\\<язык>` →
  `scripts`, `usermacros`, `Scripts\\Startup`; плюс старая папка `<год>\\<язык>`
  (до 2013/легаси), если она есть и отличается от выбранной локали;
* пакеты: `ApplicationPlugins` в `%PROGRAMDATA%`, `%APPDATA%` и `Program Files\\Autodesk`.

Пометка «своё / чужое»: путь есть в `registry.json` (`paths` или старый `path`) или имя
наше (`_AutoDeploy_*`, `AutoDeploy_Notification*`) → `origin="own"`, остальное — `foreign`
(«вне программы (вручную)»). Скан ничего не меняет на диске.

Удаление «чужого» (`remove_foreign`): сам путь + найденное по имени в стандартных папках
(обёртка `<stem>.mcr`, `_AutoDeploy_*`, одноимённые файлы), с той же защитой, что и у
`uninstall` (`installers.is_safe_uninstall_path`): корень Max и пути вне стандартных папок
не трогаются, всё удалённое пишется в журнал.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from . import installers
from . import registry_store
from . import table_sort
from .installers import Target

# Подписи видов компонентов для таблицы «Установленные»
KIND_LABELS = {
    "scripts": "скрипт",
    "plugins": "плагин",
    "macroscripts": "макрос",
    "usermacros": "макрос",
    "startup": "Startup",
    "package": "пакет",
}

# Что не считаем компонентом (конфиги, логи, картинки, кэши)
SKIP_DIR_NAMES = {"__pycache__", ".git"}
SKIP_EXTS = {".ini", ".txt", ".log", ".pdf", ".chm", ".htm", ".html", ".xml", ".json",
             ".db", ".dsx", ".dsk", ".bak", ".pyc", ".pyo", ".png", ".jpg", ".jpeg",
             ".ico", ".bmp", ".tif", ".tiff", ".dat", ".lnk", ".tmp"}

# Стоковые макросы Autodesk в <корень Max>\macroScripts
STOCK_MACRO_PREFIX = "macro_"
# Наши служебные файлы в Startup — «установлено программой»
OUR_NAME_PREFIXES = ("_autodeploy_", "autodeploy_notification")
# Расширения, по которым ищем «одноимённое» при удалении «чужого» (§23, B28: + .dlo/.dle/.dla/.dlu/.flt)
FIND_NAME_EXTS = (".ms", ".mse", ".mcr", ".py", ".dll", ".dlm", ".dlt", ".dlu", ".flt", ".flr",
                  ".dlr", ".dlo", ".dle", ".dla", ".bmi", ".gup")
PACKAGE_YEAR_RE = re.compile(r"(20\d\d)")


def _norm(path: Any) -> str:
    """Нормализованный путь для сравнения (регистр и слэши не важны)."""
    return os.path.normcase(os.path.normpath(str(path)))


@dataclass(frozen=True)
class Component:
    """Найденный компонент 3ds Max: файл, папка-скрипт или пакет ApplicationPlugins."""
    name: str
    path: Path
    kind: str                 # scripts | plugins | macroscripts | usermacros | startup | package
    version: str = ""         # версия Max (год) или "" — пакет без версии в имени
    origin: str = "foreign"   # own — установлено программой, foreign — вне программы
    is_dir: bool = False
    size: int = 0
    mtime: str = ""


@dataclass
class RemovalResult:
    """Итог удаления «чужого»: что удалено, пропущено, не удалось."""
    name: str = ""
    ok: bool = True
    removed: List[Path] = field(default_factory=list)
    skipped: List[Path] = field(default_factory=list)
    failed: List[Tuple[Path, str]] = field(default_factory=list)
    registry_keys_removed: List[str] = field(default_factory=list)
    logs: List[str] = field(default_factory=list)


# --- СКАН (B17) ---

def _stat_info(item: Path) -> Tuple[bool, int, str]:
    """(это_папка, размер_файла, дата изменения) — ошибки доступа не роняют скан."""
    try:
        is_dir = item.is_dir()
        st = item.stat()
    except OSError:
        return False, 0, ""
    size = 0 if is_dir else st.st_size
    try:
        mtime = datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M")
    except (OSError, OverflowError, ValueError):
        mtime = ""
    return is_dir, size, mtime


def locale_dir_of(target: Target) -> Optional[Path]:
    """Папка языковой локали пользователя (`…\\3dsMax\\2024 - 64bit\\ENU`).

    §10: порядок — `startup` → `scripts_user` → `usermacros`: у старых сборок `usermacros`
    может лежать в `<язык>\\UI\\usermacros`, и `usermacros.parent` дал бы `…\\ENU\\UI`.
    """
    if target.startup:
        return Path(target.startup).parent.parent
    if target.scripts_user:
        return Path(target.scripts_user).parent
    if target.usermacros:
        return Path(target.usermacros).parent
    return None


def legacy_user_dir(target: Target) -> Optional[Path]:
    """Старая пользовательская папка `<год>\\<язык>` (без « - 64bit»), если она есть."""
    local = os.environ.get("LOCALAPPDATA")
    if not local or not target.version:
        return None
    language = target.language or "ENU"
    legacy = Path(local) / "Autodesk" / "3dsMax" / str(target.version) / language
    return legacy if legacy.is_dir() else None


def _script_folder(base: Path) -> Path:
    """`scripts` или `Scripts` — как реально называется папка (регистр Windows)."""
    for name in ("scripts", "Scripts"):
        candidate = base / name
        if candidate.is_dir():
            return candidate
    return base / "scripts"


def target_locations(target: Target) -> List[Tuple[Path, str, bool]]:
    """Стандартные папки одной версии Max: `(папка, вид, пропускать_стоковые)`."""
    locations: List[Tuple[Path, str, bool]] = []
    if target.root:
        root = Path(target.root)
        locations.append((root / "scripts", "scripts", False))
        locations.append((root / "plugins", "plugins", False))
        locations.append((root / "macroScripts", "macroscripts", True))
    locale_dir = locale_dir_of(target)
    if locale_dir:
        startup = Path(target.startup) if target.startup else locale_dir / "Scripts" / "Startup"
        # §10: `usermacros` — по фактическому пути из детекта (старые сборки — `UI\usermacros`)
        macros_dir = Path(target.usermacros) if target.usermacros else locale_dir / "usermacros"
        locations.append((locale_dir / "scripts", "scripts", False))
        locations.append((macros_dir, "usermacros", False))
        locations.append((startup, "startup", False))
    legacy = legacy_user_dir(target)
    if legacy and (not locale_dir or _norm(legacy) != _norm(locale_dir)):
        locations.append((_script_folder(legacy), "scripts", False))
        locations.append((legacy / "usermacros", "usermacros", False))
        locations.append((_script_folder(legacy) / "Startup", "startup", False))
    return locations


def _collect(folder: Path, kind: str, version: str, own_paths: Set[str],
             into: List[Component], skip_stock: bool = False,
             seen: Optional[Set[str]] = None) -> None:
    """Собрать верхний уровень одной папки в `into` (с пометкой «своё/чужое»)."""
    if not folder.is_dir():
        return
    try:
        entries = sorted(folder.iterdir(), key=lambda p: p.name.lower())
    except OSError:
        return
    for item in entries:
        lower = item.name.lower()
        if lower in SKIP_DIR_NAMES:
            continue
        if skip_stock and lower.startswith(STOCK_MACRO_PREFIX):
            continue
        is_dir, size, mtime = _stat_info(item)
        if not is_dir and item.suffix.lower() in SKIP_EXTS:
            continue
        norm = _norm(item)
        if seen is not None:
            if norm in seen:
                continue
            seen.add(norm)
        own = norm in own_paths or lower.startswith(OUR_NAME_PREFIXES)
        into.append(Component(name=item.name, path=item, kind=kind, version=version,
                              origin="own" if own else "foreign", is_dir=is_dir,
                              size=size, mtime=mtime))


def package_roots(targets: Sequence[Target] = ()) -> List[Path]:
    """Папки ApplicationPlugins: ProgramData, %APPDATA%, `Program Files\\Autodesk` у целей."""
    roots: List[Path] = []
    for env_key in ("PROGRAMDATA", "APPDATA"):
        base = os.environ.get(env_key)
        if base:
            roots.append(Path(base) / "Autodesk" / "ApplicationPlugins")
    for target in targets:
        if target.root:
            roots.append(Path(target.root).parent / "ApplicationPlugins")
    unique: Set[str] = set()
    result: List[Path] = []
    for root in roots:
        norm = _norm(root)
        if norm not in unique:
            unique.add(norm)
            result.append(root)
    return result


def scan_packages(targets: Sequence[Target], own_paths: Set[str]) -> List[Component]:
    """Пакеты ApplicationPlugins один раз: версия — из года в имени пакета (если известна)."""
    known_years = {str(t.version) for t in targets if t.version}
    components: List[Component] = []
    seen: Set[str] = set()
    for root in package_roots(targets):
        if not root.is_dir():
            continue
        try:
            packages = sorted(root.iterdir(), key=lambda p: p.name.lower())
        except OSError:
            continue
        for package in packages:
            if not package.is_dir():
                continue
            norm = _norm(package)
            if norm in seen:
                continue
            seen.add(norm)
            match = PACKAGE_YEAR_RE.search(package.name)
            version = match.group(1) if match and match.group(1) in known_years else ""
            _is_dir, _size, mtime = _stat_info(package)
            components.append(Component(name=package.name, path=package, kind="package",
                                        version=version,
                                        origin="own" if norm in own_paths else "foreign",
                                        is_dir=True, size=0, mtime=mtime))
    return components


def scan_target(target: Target, own_paths: Optional[Set[str]] = None,
                seen: Optional[Set[str]] = None) -> List[Component]:
    """Скан стандартных папок одной версии Max (верхний уровень)."""
    own = own_paths or set()
    components: List[Component] = []
    for folder, kind, skip_stock in target_locations(target):
        _collect(Path(folder), kind, str(target.version), own, components, skip_stock, seen)
    return components


def scan_installed(targets: Sequence[Target],
                   registry: Optional[Dict[str, Any]] = None) -> List[Component]:
    """Скан всех версий Max + ApplicationPlugins: свои и чужие компоненты с пометкой origin."""
    own_paths = registry_store.registry_paths(registry or {})
    seen: Set[str] = set()
    components: List[Component] = []
    for target in targets:
        components.extend(scan_target(target, own_paths, seen))
    components.extend(scan_packages(targets, own_paths))
    return components


# --- УДАЛЕНИЕ «ЧУЖОГО» (§8) ---

def _search_dirs(targets: Sequence[Target] = ()) -> List[Path]:
    """Где искать «одноимённое»: все стандартные папки целей + ApplicationPlugins."""
    dirs: List[Path] = []
    for target in targets:
        for folder, _kind, _skip in target_locations(target):
            dirs.append(Path(folder))
    dirs.extend(package_roots(targets))
    unique: Set[str] = set()
    result: List[Path] = []
    for folder in dirs:
        norm = _norm(folder)
        if norm not in unique:
            unique.add(norm)
            result.append(folder)
    return result


def _stem_of(name: str) -> str:
    """Имя без расширения, если расширение — из известных (иначе имя как есть)."""
    base = Path(str(name))
    if base.suffix.lower() in FIND_NAME_EXTS:
        return base.stem
    return str(name)


def find_by_name(name: str, targets: Sequence[Target] = ()) -> List[Path]:
    """Найти файлы/папки с тем же именем (или обёртку/лаунчер по stem) в стандартных папках."""
    if not name:
        return []
    stem = _stem_of(name)
    wanted = {
        str(name).lower(),
        f"{stem}.mcr".lower(),
        f"{stem}.ms".lower(),
        f"_autodeploy_run_{stem}.ms".lower(),
        f"_autodeploy_install_{stem}.ms".lower(),
    }
    found: List[Path] = []
    seen: Set[str] = set()
    for folder in _search_dirs(targets):
        if not folder.is_dir():
            continue
        try:
            entries = list(folder.iterdir())
        except OSError:
            continue
        for item in entries:
            lower = item.name.lower()
            is_file = False
            try:
                is_file = item.is_file()
            except OSError:
                pass
            if lower in wanted or (is_file and item.stem.lower() == stem.lower()):
                norm = _norm(item)
                if norm not in seen:
                    seen.add(norm)
                    found.append(item)
    return found


def remove_foreign(component: Component, targets: Sequence[Target] = (),
                   registry_file: Optional[Path] = None) -> RemovalResult:
    """Попытка полностью удалить «чужое»: сам путь + найденное по имени в стандартных папках.

    Удаление — только внутри стандартных папок Max (та же защита, что у `uninstall`):
    корень Max (`3dsmax.exe`) и пути вне стандартных папок — пропуск с записью в журнал.
    `registry_file` (если задан) — из реестра убираются записи, чьи пути удалены.
    """
    result = RemovalResult(name=component.name)
    roots = installers.allowed_uninstall_roots(targets)

    candidates: List[Path] = [Path(component.path)]
    known = {_norm(component.path)}
    for item in find_by_name(component.name, targets):
        norm = _norm(item)
        if norm not in known:
            known.add(norm)
            candidates.append(item)
    result.logs.append(f"🔎 «{component.name}»: найдено путей — {len(candidates)}")

    for path in candidates:
        if not path.exists():
            result.logs.append(f"⏭️ Уже нет: {path}")
            continue
        allowed, reason = installers.is_safe_uninstall_path(path, roots)
        if not allowed:
            result.skipped.append(path)
            result.logs.append(f"⚠️ Не удалено ({reason}): {path}")
            continue
        removed, had_error = installers.remove_install_path(path, roots, result.logs)
        if removed:
            result.removed.append(path)
        elif had_error:
            result.failed.append((path, "ошибка удаления"))

    result.ok = not result.failed
    if registry_file is not None and result.removed:
        for key in registry_store.remove_keys_for_paths(Path(registry_file), result.removed):
            result.registry_keys_removed.append(key)
            result.logs.append(f"🧹 Убрана запись реестра: {key}")
    if not result.removed:
        result.logs.append("ℹ️ Ничего не удалено — файлы не найдены или вне стандартных папок Max")
    return result


# --- §32: строки таблицы «Удаление» — фильтры и сортировка ------------------------------

SORT_NAME = "name"
SORT_KIND = "kind"
SORT_VERSION = "version"
SORT_DATE = "date"
SORT_ORIGIN = "origin"
SORT_KEYS = (SORT_NAME, SORT_KIND, SORT_VERSION, SORT_DATE, SORT_ORIGIN)
SORT_LABELS = {
    SORT_NAME: "имя",
    SORT_KIND: "тип",
    SORT_VERSION: "версия 3ds Max",
    SORT_DATE: "дата",
    SORT_ORIGIN: "источник",
}

ORIGIN_OWN = "own"
ORIGIN_FOREIGN = "foreign"
ORIGIN_OWN_LABEL = "установлено программой"
ORIGIN_FOREIGN_LABEL = "вне программы (вручную)"


@dataclass(frozen=True)
class InstalledRow:
    """§32: строка таблицы «Удаление» — запись реестра программы или найденное сканом «чужое»."""

    name: str
    kind: str                       # подпись типа для фильтра («скрипт», «плагин»…)
    kind_display: str               # как показать в таблице («плагин (папка)»)
    version: str = ""
    path: str = ""
    date: str = ""
    origin: str = ORIGIN_OWN_LABEL  # подпись источника для таблицы
    origin_key: str = ORIGIN_OWN    # own | foreign
    meta: Dict[str, Any] = field(default_factory=dict)


def installed_rows(registry: Optional[Dict[str, Any]],
                   targets: Sequence[Target]) -> List[InstalledRow]:
    """§32: собрать строки «Установленные скрипты»: реестр программы + скан «чужого».

    `meta` — то, что таблица кладёт в `Qt.UserRole`: `{"kind": "registry", "key": …}`
    для своих записей и `{"kind": "foreign", "component": …}` для найденного сканом.
    """
    reg = registry or {}
    rows: List[InstalledRow] = []
    for key, entry in reg.items():
        info = registry_store.normalize_entry(entry)
        ftype = str(info.get("type", "unknown") or "unknown")
        rows.append(InstalledRow(
            name=key.split("|")[0], kind=ftype, kind_display=ftype,
            version=str(info.get("version", "") or ""), path=str(info.get("path", "") or ""),
            date=str(info.get("date", "") or ""), origin=ORIGIN_OWN_LABEL,
            origin_key=ORIGIN_OWN, meta={"kind": "registry", "key": key}))
    foreign = [c for c in scan_installed(targets, reg) if c.origin != "own"]
    foreign.sort(key=lambda c: (c.version, c.kind, c.name.lower()))
    for component in foreign:
        label = KIND_LABELS.get(component.kind, component.kind)
        display = label + (" (папка)" if component.is_dir else "")
        rows.append(InstalledRow(
            name=component.name, kind=label, kind_display=display,
            version=component.version or "—", path=str(component.path),
            date=component.mtime, origin=ORIGIN_FOREIGN_LABEL,
            origin_key=ORIGIN_FOREIGN,
            meta={"kind": "foreign", "component": component}))
    return rows


def filter_installed(rows: Sequence[InstalledRow], query: str = "", version: str = "",
                     origin: str = "", kind: str = "") -> List[InstalledRow]:
    """§32: фильтр таблицы «Удаление»: поиск (имя/путь), версия Max, своё/чужое, тип."""
    needle = str(query or "").strip().lower()
    want_version = str(version or "").strip()
    want_origin = str(origin or "").strip()
    want_kind = str(kind or "").strip()
    result: List[InstalledRow] = []
    for row in rows:
        if needle and needle not in row.name.lower() and needle not in row.path.lower():
            continue
        if want_version and row.version != want_version:
            continue
        if want_origin and row.origin_key != want_origin:
            continue
        if want_kind and row.kind != want_kind:
            continue
        result.append(row)
    return result


def _row_sort_key(row: InstalledRow, key: str) -> Tuple[Any, ...]:
    """Ключ сортировки строки: главное поле + имя как второй ключ (стабильный порядок).

    §33: версия и дата сравниваются по смыслу (`table_sort`), а не строкой — «6.10» после
    «6.9», «2026-12-18» после «2026-12-8».
    """
    if key == SORT_KIND:
        return (row.kind.lower(), row.name.lower())
    if key == SORT_VERSION:
        return (table_sort.version_key(row.version), row.name.lower())
    if key == SORT_DATE:
        return (table_sort.date_key(row.date), row.name.lower())
    if key == SORT_ORIGIN:
        return (row.origin_key, row.name.lower())
    return (row.name.lower(),)


def sort_installed(rows: Sequence[InstalledRow], key: str = SORT_NAME,
                   reverse: bool = False) -> List[InstalledRow]:
    """§32: сортировка таблицы «Удаление» по имени/типу/версии/дате/источнику.

    §33: `reverse=True` — обратный порядок (кнопка направления ↓ / клик по заголовку).
    """
    chosen = str(key or SORT_NAME)
    if chosen not in SORT_KEYS:
        chosen = SORT_NAME
    return sorted(rows, key=lambda row: _row_sort_key(row, chosen), reverse=bool(reverse))


def installed_versions(rows: Sequence[InstalledRow]) -> List[str]:
    """§32: значения фильтра «Версия Max» — годы из строк (новые сверху), затем прочие."""
    values = {row.version for row in rows if row.version}
    years = sorted((value for value in values if value.isdigit()), key=int, reverse=True)
    rest = sorted(value for value in values if not value.isdigit())
    return years + rest


def installed_kinds(rows: Sequence[InstalledRow]) -> List[str]:
    """§32: значения фильтра «Тип» — подписи типов из строк."""
    return sorted({row.kind for row in rows if row.kind})

