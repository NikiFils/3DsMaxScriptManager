"""Детект 3ds Max: отсев по имени папки/названия и обход дисков (B25, §14). Ядро без Qt.

B25: раньше `EXCLUDE_KEYWORDS` искались подстрокой во **всём пути** — установка Max в
пути со словами `server`, `network`, `manager`, `utility`, `license` молча
пропускалась (например, `C:\\Users\\Server\\...` или `D:\\Manager\\Autodesk\\...`).
Теперь слово-ключ проверяется только в **имени папки установки** (или в `DisplayName`
из Uninstall) и по границе слова: `3ds Max 2024` — не исключается, а
`3ds Max 2024 SDK`, `Autodesk Network License Manager`, `3ds Max 2024 Utility` —
исключаются. Родительские папки пути больше не влияют.

Обход дисков — по-прежнему только при `force_refresh` или пустом списке версий
(`MaxDetector.get_versions`), но теперь логируется: какие папки обошли, что нашли,
сколько это заняло времени (`discover_roots`).

§10 (B16) — универсальный детект, без хардкода годов и количества версий:

* `detect_versions` — реестр (`Autodesk\\3dsMax`, `3dsMaxDesign`, `WOW6432Node`), список
  установленных программ (`Uninstall`), обход дисков (логируемый);
* `MAX-n:409` — подраздел ключа версии со значением `Installdir` (с 3ds Max 9); **до 2013
  в имени подраздела был код языка** (`MAX-1:409` ENU, `MAX-1:407` DEU … — `max_versions`);
* пользовательские папки — перебор кандидатов по факту наличия (`<год> - 64bit`,
  `<год> - 32bit`, `<год>`, `<внутренний>…`), локаль — только три буквы (`ENU`, …;
  «ENU — копия» отсеивается), `usermacros` у старых сборок — `UI\\usermacros`;
* 32-bit — по пути (`Program Files (x86)`, `- 32bit`), локаль — из подраздела реестра,
  если папок локалей нет; пакеты `ApplicationPlugins` — в журнал одним итогом;
* «нестандартные» (папка без `3dsmax.exe`, как `3ds Max 2009` x86) — не установка:
  пропуск со строкой в журнале;
* сортировка — новые сверху; матрица «внутренний номер ↔ год ↔ битность» — `max_versions.py`.
"""
from __future__ import annotations

import ctypes
import os
import re
import time
import winreg
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

from . import max_versions

# Слова-ключи сопровождающих продуктов Autodesk (не сама установка Max)
EXCLUDE_KEYWORDS = ('collector', 'utility', 'sdk', 'server', 'network', 'license',
                    'manager', 'megarender')
EXE_NAME = "3dsmax.exe"
NAME_PREFIXES = ("3ds max", "3dsmax")
_YEAR_RE = re.compile(r"(\d{4})")
_KEYWORD_RE: Dict[str, "re.Pattern[str]"] = {
    keyword: re.compile(rf"(?<![a-z]){re.escape(keyword)}(?![a-z])")
    for keyword in EXCLUDE_KEYWORDS
}


def is_excluded_name(name: str, keywords: Sequence[str] = EXCLUDE_KEYWORDS) -> bool:
    """Имя папки/название содержит слово-ключ по границе слова (не подстрокой пути)."""
    text = str(name or "").lower()
    if not text:
        return False
    for keyword in keywords:
        pattern = _KEYWORD_RE.get(keyword) or re.compile(
            rf"(?<![a-z]){re.escape(str(keyword).lower())}(?![a-z])")
        if pattern.search(text):
            return True
    return False


def is_valid_max_root(max_root: Path) -> bool:
    """Годная установка Max: есть `3dsmax.exe` и имя папки не отсеяно словом-ключом."""
    root = Path(max_root)
    if not (root / EXE_NAME).is_file():
        return False
    return not is_excluded_name(root.name)


def drives() -> List[str]:
    """Логические диски (`GetLogicalDrives`), например `['C:\\\\', 'D:\\\\']`."""
    result: List[str] = []
    try:
        bitmask = ctypes.windll.kernel32.GetLogicalDrives()
    except Exception:
        return result
    for letter in range(26):
        if bitmask & (1 << letter):
            result.append(chr(65 + letter) + ":\\")
    return result


def search_roots(drive_list: Optional[Iterable[str]] = None) -> List[Path]:
    """Где искать Max обходом дисков: `<диск>\\Program Files`, `Program Files (x86)`, `Autodesk`."""
    roots: List[Path] = []
    for drive in (drive_list if drive_list is not None else drives()):
        roots.extend([
            Path(drive) / "Program Files",
            Path(drive) / "Program Files (x86)",
            Path(drive) / "Autodesk",
        ])
    return roots


_SOFT_VERSION_RE = re.compile(r"3ds\s*max(?:\s*design)?\s*(\d{1,2})(?:\.\d+)?\b", re.IGNORECASE)


def root_version(root: Path) -> str:
    """Год из имени папки (`3ds Max 2024` → `2024`), для старых (`3ds Max 9` → `9`), иначе `unknown`.

    §10: раньше брались только 4 цифры; у 3ds Max 9 / старых имён года в папке нет —
    внутренний номер переводится по матрице `max_versions`.
    """
    name = Path(root).name
    match = _YEAR_RE.search(name)
    if match:
        return match.group(1)
    soft = _SOFT_VERSION_RE.search(name)
    if soft:
        year = max_versions.internal_to_year(soft.group(1))
        if re.fullmatch(r"\d{4}|\d{1,2}", year):
            return year
    return "unknown"


def discover_roots(roots: Sequence[Path],
                   log: Optional[Callable[[str], None]] = None
                   ) -> List[Tuple[Path, str]]:
    """Обойти папки `roots`: папки «3ds Max…»/«3dsMax…» с `3dsmax.exe` (на уровень вниз).

    Учитывается и реальная раскладка `Program Files\\Autodesk\\3ds Max 20XX` (папка-
    контейнер `Autodesk` на верхнем уровне обхода). Возвращает `[(корень Max, версия), …]`;
    `log` получает итог обхода (сколько папок проверили, сколько исключили по имени,
    сколько установок нашли, сколько времени заняло) и каждое исключение по имени.
    """
    started = time.perf_counter()
    checked_roots: List[str] = []
    excluded = 0
    found: List[Tuple[Path, str]] = []
    seen = set()

    def note_excluded(path: Path) -> None:
        nonlocal excluded
        excluded += 1
        if log:
            log(f"⏭️ Обход дисков: исключена папка «{path.name}» (слово-ключ в имени)")

    def add_found(path: Path) -> None:
        key = os.path.normcase(str(path))
        if key in seen:
            return
        seen.add(key)
        found.append((path, root_version(path)))

    def scan_level(container: Path, allow_autodesk: bool) -> None:
        try:
            items = sorted(container.iterdir(), key=lambda p: p.name.lower())
        except OSError:
            return
        for item in items:
            try:
                if not item.is_dir():
                    continue
            except OSError:
                continue
            lower = item.name.lower()
            if allow_autodesk and lower == "autodesk":
                # реальная раскладка: Program Files\Autodesk\3ds Max 20XX
                scan_level(item, False)
                continue
            if not any(prefix in lower for prefix in NAME_PREFIXES):
                continue
            if is_excluded_name(item.name):
                note_excluded(item)
                continue
            try:
                if (item / EXE_NAME).is_file():
                    add_found(item)
                    continue
                for sub in sorted(item.iterdir(), key=lambda p: p.name.lower()):
                    try:
                        if not sub.is_dir():
                            continue
                    except OSError:
                        continue
                    if is_excluded_name(sub.name):
                        note_excluded(sub)
                        continue
                    if (sub / EXE_NAME).is_file():
                        add_found(sub)
            except OSError:
                continue

    for root_path in roots:
        root_path = Path(root_path)
        try:
            if not root_path.exists():
                continue
        except OSError:
            continue
        checked_roots.append(str(root_path))
        scan_level(root_path, True)

    elapsed = time.perf_counter() - started
    if log:
        log(f"🔎 Обход дисков: папок проверено — {len(checked_roots)}, "
            f"исключено по имени — {excluded}, найдено установок — {len(found)}, "
            f"время — {elapsed:.2f} с")
        if checked_roots:
            log("🔎 Проверенные папки: " + "; ".join(checked_roots))
    return found


# --- §10 (B16): универсальный детект версий 3ds Max ---

# Ветки реестра с установленными версиями Max (64-bit и 32-bit; 3ds Max Design 2010–2015)
AUTODESK_KEYS = (r"SOFTWARE\Autodesk\3dsMax",
                 r"SOFTWARE\WOW6432Node\Autodesk\3dsMax",
                 r"SOFTWARE\Autodesk\3dsMaxDesign",
                 r"SOFTWARE\WOW6432Node\Autodesk\3dsMaxDesign")
# Список установленных программ Windows
UNINSTALL_KEYS = (r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
                  r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall")
# Имена значений реестра с папкой установки (в реестре регистр не важен)
_LOCATION_VALUE_NAMES = ("installdir", "location")
_MAX_NAME_RE = re.compile(r"3ds\s*max", re.IGNORECASE)


def _is_dir(path: Any) -> bool:
    """Папка существует (ошибки доступа/пустой путь — False)."""
    try:
        return Path(path).is_dir()
    except (OSError, TypeError, ValueError):
        return False


def _mtime(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0


def _read_values(key) -> Dict[str, str]:
    """Значения ключа реестра в словарь (имена как есть)."""
    values: Dict[str, str] = {}
    try:
        count = winreg.QueryInfoKey(key)[1]
    except OSError:
        return values
    for index in range(count):
        try:
            name = winreg.EnumValue(key, index)[0]
            try:
                values[name] = str(winreg.QueryValueEx(key, name)[0] or "")
            except OSError:
                continue
        except OSError:
            continue
    return values


def _lower_values(values: Optional[Dict[str, str]]) -> Dict[str, str]:
    return {str(name).lower(): str(value or "") for name, value in (values or {}).items()}


def _locale_from_values(values: Dict[str, str]) -> str:
    """Локаль из значений ключа версии: `DefaultLanguage = ENU` (у 26.0 на машине)."""
    for name in ("defaultlanguage", "language"):
        value = str(values.get(name, "") or "").strip()
        if max_versions.is_locale_dir_name(value):
            return value.upper()
    return ""


def pick_location(values: Optional[Dict[str, str]] = None,
                  subkey_values: Sequence[Tuple[str, Dict[str, str]]] = ()) -> Tuple[Optional[str], str]:
    """Путь установки из ключа версии: `(путь, локаль из имени подраздела)`.

    Порядок (машина 17.12.2026 + документация): значения самого ключа версии
    (`Installdir`/`Location` — так у `26.0`) → подразделы со значением `Installdir`
    (`MAX-1:409`; **до 2013 в имени был код языка** — `MAX-1:409` ENU, `MAX-1:407` DEU;
    на машине у `24.0` — заглушка `[ACADVERTICALID]-[ACADPRODUCTID]:[ACADLOCALEID]`).
    Подразделы `MAX-*` проверяются первыми. Ничего не нашли — `(None, '')`.
    """
    lower = _lower_values(values)
    for name in _LOCATION_VALUE_NAMES:
        value = lower.get(name, "")
        if value:
            return value, _locale_from_values(lower)
    fallback_locale = _locale_from_values(lower)
    ordered = sorted(subkey_values or (),
                     key=lambda item: (not str(item[0]).upper().startswith("MAX-"), str(item[0]).lower()))
    for sub_name, sub_values in ordered:
        sub_lower = _lower_values(sub_values)
        for name in _LOCATION_VALUE_NAMES:
            value = sub_lower.get(name, "")
            if value:
                locale = max_versions.locale_from_registry_subkey(sub_name) or fallback_locale
                return value, locale
    return None, ""


def _version_key_snapshot(ver_key) -> Tuple[Dict[str, str], List[Tuple[str, Dict[str, str]]]]:
    """Значения ключа версии и значения его подразделов (для `pick_location`)."""
    values = _read_values(ver_key)
    subkeys: List[Tuple[str, Dict[str, str]]] = []
    try:
        count = winreg.QueryInfoKey(ver_key)[0]
    except OSError:
        count = 0
    for index in range(count):
        try:
            sub_name = winreg.EnumKey(ver_key, index)
            with winreg.OpenKey(ver_key, sub_name) as sub:
                subkeys.append((sub_name, _read_values(sub)))
        except OSError:
            continue
    return values, subkeys


def _location_from_version_key(ver_key) -> Tuple[Optional[str], str]:
    """Путь из ключа версии: сначала `<ver>\\Setup\\Location`, затем `pick_location`."""
    try:
        with winreg.OpenKey(ver_key, "Setup") as setup:
            setup_values = _lower_values(_read_values(setup))
    except OSError:
        setup_values = {}
    values, subkeys = _version_key_snapshot(ver_key)
    if setup_values.get("location"):
        return setup_values["location"], _locale_from_values(_lower_values(values))
    return pick_location(values, [item for item in subkeys if item[0].lower() != "setup"])


def version_from_text(text: Any) -> str:
    """Версия из названия: год (`3ds Max 2024` → `2024`), старое имя → внутренний номер (Max 9)."""
    value = str(text or "")
    match = re.search(r"((?:19|20)\d{2})", value)
    if match:
        return match.group(1)
    match = re.search(r"3ds\s*max(?:\s*design)?\s*(\d{1,2})(?:\.\d+)?", value, re.IGNORECASE)
    if match:
        return max_versions.internal_to_year(match.group(1))
    return ""


def _autodesk_key_candidates(key_path: str,
                             log_error: Optional[Callable[[str], None]] = None
                             ) -> List[Dict[str, Any]]:
    """Кандидаты из ветки `Autodesk\\3dsMax`: подраздел = внутренний номер (`26.0`)."""
    found: List[Dict[str, Any]] = []
    try:
        root = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path)
    except OSError:
        return found                     # ветки нет — это нормально (не установлено / другая разрядность)
    bits_hint = 32 if "wow6432node" in key_path.lower() else None
    with root:
        try:
            count = winreg.QueryInfoKey(root)[0]
        except OSError:
            count = 0
        for index in range(count):
            try:
                internal = winreg.EnumKey(root, index)
            except OSError:
                continue
            try:
                with winreg.OpenKey(root, internal) as ver_key:
                    location, locale = _location_from_version_key(ver_key)
            except OSError as error:
                if log_error:
                    log_error(f"Ошибка чтения реестра для версии {internal}: {error}")
                continue
            if location:
                found.append({"version": internal, "path": location, "locale": locale,
                              "bits": bits_hint, "source": f"реестр HKLM\\{key_path}"})
    return found


def _uninstall_candidates(key_path: str,
                          log_error: Optional[Callable[[str], None]] = None
                          ) -> List[Dict[str, Any]]:
    """Кандидаты из списка установленных программ (`DisplayName` с «3ds Max»)."""
    found: List[Dict[str, Any]] = []
    try:
        root = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path)
    except OSError:
        return found
    bits_hint = 32 if "wow6432node" in key_path.lower() else None
    with root:
        try:
            count = winreg.QueryInfoKey(root)[0]
        except OSError:
            count = 0
        for index in range(count):
            try:
                sub_name = winreg.EnumKey(root, index)
            except OSError:
                continue
            display_name = location = ""
            try:
                with winreg.OpenKey(root, sub_name) as sub:
                    values = _lower_values(_read_values(sub))
                display_name = values.get("displayname", "")
                if not display_name or not _MAX_NAME_RE.search(display_name):
                    continue
                if is_excluded_name(display_name):
                    continue
                location = values.get("installlocation", "")
                if not location:
                    icon = str(values.get("displayicon", "") or "").split(",")[0].strip().strip('"')
                    location = str(Path(icon).parent) if icon else ""
            except OSError as error:
                if log_error:
                    log_error(f"Ошибка чтения Uninstall «{sub_name}»: {error}")
                continue
            if not location:
                continue
            version = version_from_text(display_name) or sub_name
            root_path = Path(location)
            # AdODIS пишет InstallLocation = «C:\Program Files\Autodesk» без папки версии —
            # пробуем «<InstallLocation>\3ds Max <год>» (как в §6)
            if not (root_path / EXE_NAME).is_file() and re.fullmatch(r"\d{4}", str(version)):
                candidate = root_path / f"3ds Max {version}"
                if (candidate / EXE_NAME).is_file():
                    root_path = candidate
            found.append({"version": version, "path": str(root_path), "locale": "",
                          "bits": bits_hint, "source": f"Uninstall ({sub_name})"})
    return found


def registry_candidates(autodesk_keys: Sequence[str] = AUTODESK_KEYS,
                        uninstall_keys: Sequence[str] = UNINSTALL_KEYS,
                        log_error: Optional[Callable[[str], None]] = None
                        ) -> List[Dict[str, Any]]:
    """Кандидаты установок Max из реестра: `[{version, path, locale, bits, source}]`.

    Пути ещё не проверены — это делает `detect_versions` (папка, `3dsmax.exe`, отсев).
    """
    found: List[Dict[str, Any]] = []
    for key_path in autodesk_keys:
        found.extend(_autodesk_key_candidates(key_path, log_error=log_error))
    for key_path in uninstall_keys:
        found.extend(_uninstall_candidates(key_path, log_error=log_error))
    return found


# --- Пользовательские папки, словарь версии, детект ---

def user_locale_dir(year: Any, internal: Any = None, bits: Any = None,
                    language_hint: str = "", local_appdata: Any = None
                    ) -> Tuple[Path, str, Optional[int]]:
    """Папка настроек пользователя Max: `(папка локали, язык, битность из имени папки)`.

    Кандидаты баз перебираются по факту наличия (`max_versions.user_folder_names`):
    `<год> - 64bit` → `- 32bit` → `<год>` → `<внутренний>…`; при нескольких — та, где
    есть `3dsmax.ini` (на машине 17.12.2026: 2014/2022/2024 — `… - 64bit`, там же
    `3dsmax.ini`). Локаль — только три буквы (`ENU`, `DEU`, …; «ENU — копия» не подходит):
    приоритет `ENU`, иначе самая свежая; папок локалей нет — язык из реестра
    (`language_hint`) или `ENU`.
    """
    local = str(local_appdata if local_appdata is not None
                else (os.environ.get("LOCALAPPDATA", "") or ""))
    candidates = max_versions.user_base_candidates(local, year, internal=internal, bits=bits)
    existing = [path for path in candidates if _is_dir(path)]
    with_ini = [path for path in existing if (path / "3dsmax.ini").is_file()]
    user_base = (with_ini or existing or [candidates[0]])[0]

    folder_bits = max_versions.bits_from_name(user_base.name)
    locales: List[Path] = []
    try:
        locales = [item for item in user_base.iterdir()
                   if _is_dir(item) and max_versions.is_locale_dir_name(item.name)]
    except OSError:
        locales = []
    if locales:
        enu = [item for item in locales if item.name.upper() == "ENU"]
        chosen = enu[0] if enu else max(locales, key=_mtime)
        language = chosen.name.upper()
    else:
        language = str(language_hint or "").strip().upper()
        if not max_versions.is_locale_dir_name(language):
            language = "ENU"
        chosen = user_base / language
    return chosen, language, folder_bits


def user_subpaths(locale_dir: Path) -> Dict[str, Path]:
    """Папки пользователя Max: `scripts`, `usermacros`, `startup`.

    `usermacros` у части старых сборок — `<язык>\\UI\\usermacros` / `UI\\MacroScripts`: что
    реально есть на диске, то и берём; иначе — современная `usermacros`.
    """
    locale_dir = Path(locale_dir)
    usermacros = locale_dir / "usermacros"
    if not _is_dir(usermacros):
        for legacy in (locale_dir / "UI" / "usermacros",
                       locale_dir / "UI" / "MacroScripts",
                       locale_dir / "MacroScripts"):
            if _is_dir(legacy):
                usermacros = legacy
                break
    return {"scripts": locale_dir / "scripts",
            "usermacros": usermacros,
            "startup": locale_dir / "scripts" / "Startup"}


def build_version_entry(max_root: Path, ver: Any, *, internal: str = "",
                        bits: Optional[int] = None, language_hint: str = "",
                        local_appdata: Any = None, source: str = "") -> Dict[str, Any]:
    """Словарь версии для UI/установки: форма `MaxDetector` до §10 + `bits`/`internal`/`source`."""
    root = Path(max_root)
    try:
        root = root.resolve()
    except OSError:
        pass
    year = max_versions.internal_to_year(ver)
    info = max_versions.version_info(ver) or max_versions.version_info(year)
    internal_text = internal or (info.internal if info else "")
    bits_value = bits or max_versions.bits_from_paths(str(root))
    locale_dir, language, folder_bits = user_locale_dir(
        year, internal=internal_text or None, bits=bits_value,
        language_hint=language_hint, local_appdata=local_appdata)
    if folder_bits:
        bits_value = folder_bits
    subpaths = user_subpaths(locale_dir)
    return {
        "version": year,
        "path": str(root),
        "type": "system",
        "scripts": root / "scripts",
        "plugins": root / "plugins",
        "usermacros": subpaths["usermacros"],
        "scripts_user": subpaths["scripts"],
        "startup": subpaths["startup"],
        "root": root,
        "language": language,
        "bits": bits_value,
        "internal": internal_text,
        "source": source,
    }


def app_plugin_packages(roots: Optional[Sequence[Any]] = None) -> List[Path]:
    """Существующие папки пакетов `ApplicationPlugins`: ProgramData → Program Files → %APPDATA%."""
    if roots is None:
        bases: List[Path] = []
        for env_name in ("PROGRAMDATA", "PROGRAMFILES", "APPDATA"):
            value = os.environ.get(env_name)
            if value:
                bases.append(Path(value) / "Autodesk" / "ApplicationPlugins")
        roots = bases
    return [Path(root) for root in roots if _is_dir(root)]


def _package_count(root: Path) -> int:
    """Сколько папок-пакетов лежит в `ApplicationPlugins` (для строки журнала)."""
    try:
        return sum(1 for item in root.iterdir() if _is_dir(item))
    except OSError:
        return 0


def _version_sort_number(version: Any) -> int:
    digits = re.sub(r"\D", "", str(version or ""))
    return int(digits) if digits else 0


def detect_versions(force_refresh: bool = False,
                    log: Optional[Callable[[str], None]] = None,
                    log_error: Optional[Callable[[str], None]] = None,
                    candidates: Optional[Sequence[Dict[str, Any]]] = None,
                    search_dirs: Optional[Sequence[Any]] = None,
                    local_appdata: Any = None,
                    plugin_roots: Optional[Sequence[Any]] = None
                    ) -> List[Dict[str, Any]]:
    """Универсальный детект 3ds Max — любое количество версий, сортировка новые сверху.

    Источники: реестр (`registry_candidates`: `Autodesk\\3dsMax`, `3dsMaxDesign`,
    `WOW6432Node`, `Uninstall`) → обход дисков (`discover_roots`), если реестр ничего
    не дал или `force_refresh`. `candidates`/`search_dirs`/`local_appdata`/`plugin_roots` —
    подмена источников для headless-тестов. «Нестандартные» папки (нет `3dsmax.exe`,
    как `3ds Max 2009` x86) — не установка: пропуск со строкой в журнал.
    """
    versions: List[Dict[str, Any]] = []
    found_paths = set()

    def note(text: str) -> None:
        if log:
            log(text)

    def add(candidate: Dict[str, Any], source_default: str = "") -> None:
        raw_path = candidate.get("path")
        if not raw_path:
            return
        root = Path(str(raw_path))
        if not _is_dir(root):
            return
        if not (root / EXE_NAME).is_file():
            note(f"⏭️ Пропущена нестандартная установка (нет {EXE_NAME}): {root}")
            return
        if is_excluded_name(root.name):
            note(f"⏭️ Пропущена папка «{root.name}» (слово-ключ в имени)")
            return
        key = os.path.normcase(str(root))
        if key in found_paths:
            return
        found_paths.add(key)
        entry = build_version_entry(
            root, candidate.get("version") or root_version(root),
            bits=candidate.get("bits"), language_hint=str(candidate.get("locale") or ""),
            local_appdata=local_appdata, source=str(candidate.get("source") or source_default))
        versions.append(entry)
        note(f"✅ Найдена версия {entry['version']}: {root} "
             f"({entry['language']}, {entry['bits']}-bit)")

    for candidate in (list(candidates) if candidates is not None
                      else registry_candidates(log_error=log_error)):
        add(candidate, "реестр")

    if not versions or force_refresh:
        roots = list(search_dirs) if search_dirs is not None else search_roots(drives())
        for found_root, ver in discover_roots(roots, log=log):
            add({"version": ver, "path": str(found_root), "source": "обход дисков"})

    if log:
        packages = app_plugin_packages(plugin_roots)
        if packages:
            for packages_root in packages:
                log(f"📦 Пакеты ApplicationPlugins: {packages_root} — "
                    f"{_package_count(packages_root)}")
        else:
            log("📦 Пакеты ApplicationPlugins: папок не найдено")

    versions.sort(key=lambda item: (-_version_sort_number(item.get("version")),
                                    str(item.get("path", "")).lower()))
    if log:
        names = ", ".join(str(item.get("version")) for item in versions) or "нет"
        log(f"🎯 Детект 3ds Max: версий — {len(versions)} ({names})")
    return versions


# Короткая ссылка для `main.pyw` (матрица — в `max_versions`)
internal_to_year = max_versions.internal_to_year



