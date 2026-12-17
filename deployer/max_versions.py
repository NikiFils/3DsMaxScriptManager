"""Матрица версий 3ds Max и схемы путей (§10, B16). Ядро без Qt.

Матрица — не «список поддерживаемых лет», а таблица соответствий:
внутренний номер (`maxVersion()` / ключ реестра `Autodesk\\3dsMax`, например `26.0`)
↔ год релиза (`2024`) ↔ битность (32/64) ↔ схема путей (установка и пользовательские
папки). Детект (`max_detect.detect_versions`), установка (`installers`) и UI
(`main.pyw`) берут соответствия отсюда: годовых ограничений в коде нет, неизвестная
версия обрабатывается безопасным fallback (год из имени папки/`DisplayName`, пути —
современная схема).

Что проверено фактом, а что — по документации и формуле (`evidence` строки матрицы):

* ``машина`` — проверено на машине Заказчика (17.12.2026): `16.0` ↔ 2014,
  `24.0` ↔ 2022, `26.0` ↔ 2024; пользовательские папки
  `%LOCALAPPDATA%\\Autodesk\\3dsMax\\<год> - 64bit\\<язык>`; `Program Files\\Autodesk\\3ds Max <год>`;
* ``документация`` — документация Autodesk и её выдержки в открытых источниках:
  `12.0` = 2010 … `15.0` = 2013, `27.0` = 2025, `28.0` = 2026; последняя сборка с 32-bit —
  2013 (`15.0`), 2014+ — только 64-bit; ключ `MAX-1:409\\Installdir` — с 3ds Max 9, причём
  **до 2013 в ключ входил код языка** (`:409` ENU, `:407` DEU, …); у 2012 бывает
  пользовательская папка `2012 - 32bit\\enu` (32-bit сборка);
* ``формула`` — внутренний номер + 1998 для номеров ≥ 12 (2010+): строки без отдельной
  проверки (2015–2021, 2023) и будущие (2027 = 29.0) — расчёт, фактом не проверялись.

`usermacros` у части старых сборок встречается как `<язык>\\UI\\usermacros` — кандидаты
путей перебираются по факту наличия папки (`max_detect.user_subpaths`), по умолчанию —
современная схема. Чего нет в матрице — не выдумывается: см. `internal_to_year`.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

# Внутренний номер ↔ год: 12.0 = 2010, 16.0 = 2014, 24.0 = 2022, 26.0 = 2024
INTERNAL_YEAR_OFFSET = 1998
# С какого внутреннего номера работает смещение (+1998): 12.0 → 2010
FORMULA_FIRST_INTERNAL = 12
# Последняя версия с 32-bit сборкой (15.0); с 2014 — только 64-bit
LAST_32BIT_YEAR = "2013"

# Основание строки матрицы (попадает в отчёт и проверяется тестом)
EVIDENCE_MACHINE = "машина"
EVIDENCE_DOCS = "документация"
EVIDENCE_FORMULA = "формула"

# Настоящие папки локалей — три буквы (ENU, DEU, FRA, JPN, KOR, CHS, …).
# Старые сборки пишут их и строчными (`enu`), поэтому регистр не важен;
# «ENU — копия», «SME», «temp» и прочее не подходят (длина/символы).
LOCALE_RE = re.compile(r"^[A-Za-z]{3}$")

# Коды локалей 3ds Max ↔ LCID (шестнадцатеричный, из ключа `MAX-1:<LCID>` до 2013)
LCID_LOCALES: Dict[str, str] = {
    "409": "ENU",  # en-US
    "407": "DEU",  # de-DE
    "40C": "FRA",  # fr-FR
    "411": "JPN",  # ja-JP
    "412": "KOR",  # ko-KR
    "804": "CHS",  # zh-CN
    "404": "CHT",  # zh-TW
    "416": "PTB",  # pt-BR
    "40A": "ESN",  # es-ES
    "410": "ITA",  # it-IT
    "415": "POL",  # pl-PL
    "419": "RUS",  # ru-RU
    "405": "CSY",  # cs-CZ
    "40E": "HUN",  # hu-HU
    "41F": "TUR",  # tr-TR
    "413": "NLD",  # nl-NL
    "41D": "SVE",  # sv-SE
}

_LCID_RE = re.compile(r":([0-9A-Fa-f]{3,4})$")


@dataclass(frozen=True)
class VersionInfo:
    """Строка матрицы: внутренний номер ↔ год ↔ битность ↔ основание записи."""
    internal: str                      # "26.0" — как в реестре `Autodesk\3dsMax`
    year: str                          # "2024" (у 3ds Max 9 — "9")
    bits: Tuple[int, ...] = (64,)      # какие сборки выпускались
    evidence: str = EVIDENCE_FORMULA   # машина / документация / формула


# Матрица соответствий. Порядок — по возрастанию версии.
KNOWN_VERSIONS: Tuple[VersionInfo, ...] = (
    VersionInfo("9.0", "9", (32, 64), EVIDENCE_DOCS),
    VersionInfo("10.0", "2008", (32, 64), EVIDENCE_DOCS),
    VersionInfo("11.0", "2009", (32, 64), EVIDENCE_DOCS),
    VersionInfo("12.0", "2010", (32, 64), EVIDENCE_DOCS),
    VersionInfo("13.0", "2011", (32, 64), EVIDENCE_DOCS),
    VersionInfo("14.0", "2012", (32, 64), EVIDENCE_DOCS),
    VersionInfo("15.0", "2013", (32, 64), EVIDENCE_DOCS),
    VersionInfo("16.0", "2014", (64,), EVIDENCE_MACHINE),
    VersionInfo("17.0", "2015", (64,), EVIDENCE_FORMULA),
    VersionInfo("18.0", "2016", (64,), EVIDENCE_FORMULA),
    VersionInfo("19.0", "2017", (64,), EVIDENCE_FORMULA),
    VersionInfo("20.0", "2018", (64,), EVIDENCE_FORMULA),
    VersionInfo("21.0", "2019", (64,), EVIDENCE_FORMULA),
    VersionInfo("22.0", "2020", (64,), EVIDENCE_FORMULA),
    VersionInfo("23.0", "2021", (64,), EVIDENCE_FORMULA),
    VersionInfo("24.0", "2022", (64,), EVIDENCE_MACHINE),
    VersionInfo("25.0", "2023", (64,), EVIDENCE_FORMULA),
    VersionInfo("26.0", "2024", (64,), EVIDENCE_MACHINE),
    VersionInfo("27.0", "2025", (64,), EVIDENCE_DOCS),
    VersionInfo("28.0", "2026", (64,), EVIDENCE_DOCS),
    VersionInfo("29.0", "2027", (64,), EVIDENCE_FORMULA),
)

_BY_INTERNAL: Dict[str, VersionInfo] = {info.internal: info for info in KNOWN_VERSIONS}
_BY_YEAR: Dict[str, VersionInfo] = {info.year: info for info in KNOWN_VERSIONS}


def _norm_internal(text: Any) -> str:
    """`'26'` → `'26.0'`, `'26.0'` → `'26.0'`; не число — как есть."""
    value = str(text or "").strip()
    match = re.fullmatch(r"(\d+)(?:\.(\d+))?", value)
    if not match:
        return value
    return f"{match.group(1)}.{match.group(2) or '0'}"


def version_info(ver: Any) -> Optional[VersionInfo]:
    """Строка матрицы по внутреннему номеру (`26.0`, `26`) или по году (`2024`)."""
    text = str(ver or "").strip()
    if not text:
        return None
    if text in _BY_YEAR:
        return _BY_YEAR[text]
    return _BY_INTERNAL.get(_norm_internal(text))


def internal_to_year(ver: Any) -> str:
    """`'26.0'` → `'2024'` (внутренний номер), `'2024'` → `'2024'` (год), `'9.0'` → `'9'`.

    Неизвестное значение возвращается как есть — безопасный fallback (год потом
    уточняется именем папки/`DisplayName`).
    """
    text = str(ver or "").strip()
    if not text:
        return ""
    if re.fullmatch(r"\d{4}", text):
        return text
    info = version_info(text)
    if info is not None:
        return info.year
    match = re.fullmatch(r"(\d+)(?:\.\d+)?", text)
    if match and int(match.group(1)) >= FORMULA_FIRST_INTERNAL:
        return str(int(match.group(1)) + INTERNAL_YEAR_OFFSET)
    return text


def year_to_internal(year: Any) -> Optional[str]:
    """`'2024'` → `'26.0'`; год вне матрицы / до 2010 → `None`."""
    text = str(year or "").strip()
    info = version_info(text)
    if info is not None:
        return info.internal
    if re.fullmatch(r"\d{4}", text) and int(text) >= INTERNAL_YEAR_OFFSET + FORMULA_FIRST_INTERNAL:
        return f"{int(text) - INTERNAL_YEAR_OFFSET}.0"
    return None


def bits_for(ver: Any) -> Tuple[int, ...]:
    """Какие сборки выпускались для версии: `(32, 64)` до 2013, `(64,)` с 2014."""
    info = version_info(ver)
    if info is not None:
        return info.bits
    year = internal_to_year(ver)
    if re.fullmatch(r"\d{4}", year):
        return (32, 64) if int(year) <= int(LAST_32BIT_YEAR) else (64,)
    return (64,)


def known_years() -> List[str]:
    """Годы из матрицы (по возрастанию)."""
    return [info.year for info in KNOWN_VERSIONS]


def known_internals() -> List[str]:
    """Внутренние номера из матрицы (по возрастанию)."""
    return [info.internal for info in KNOWN_VERSIONS]


# --- Схемы путей ---

def is_locale_dir_name(name: Any) -> bool:
    """Имя папки локали: три буквы (ENU, DEU, …; регистр не важен). «ENU — копия» — нет."""
    return bool(LOCALE_RE.match(str(name or "").strip()))


def locale_from_registry_subkey(name: Any) -> str:
    """Локаль из имени подраздела реестра `MAX-1:407` → `DEU`; нет кода → `''`."""
    match = _LCID_RE.search(str(name or "").strip())
    if not match:
        return ""
    return LCID_LOCALES.get(match.group(1).upper(), "")


def bits_from_name(name: Any) -> Optional[int]:
    """Битность из имени папки (`2012 - 32bit` → 32, `2024 - 64bit` → 64, иначе `None`)."""
    text = str(name or "").lower()
    if "32bit" in text:
        return 32
    if "64bit" in text:
        return 64
    return None


def bits_from_paths(root: Any = "", user_folder: Any = "") -> int:
    """Битность по путям: `Program Files (x86)` или `… - 32bit` → 32, иначе 64."""
    text = f"{root} {user_folder}".lower()
    if "(x86)" in text or "32bit" in text:
        return 32
    return 64


def user_folder_names(year: Any, internal: Any = None, bits: Any = None) -> List[str]:
    """Кандидаты имён пользовательской папки Max в `%LOCALAPPDATA%\\Autodesk\\3dsMax`.

    Порядок: по году (`<год> - 64bit` / `- 32bit` / `<год>`), затем по внутреннему
    номеру (`26.0 - 64bit` …) — старая и новые схемы перебираются по факту наличия.
    """
    year_text = str(year or "").strip()
    names: List[str] = []
    if year_text:
        if bits == 32:
            names.append(f"{year_text} - 32bit")
        names.extend([f"{year_text} - 64bit", f"{year_text} - 32bit", year_text])
    internal_text = _norm_internal(internal) if internal else ""
    if internal_text and internal_text not in (year_text, f"{year_text}.0"):
        names.extend([f"{internal_text} - 64bit", f"{internal_text} - 32bit", internal_text])
    return _unique(names)


def _unique(items: Iterable[str]) -> List[str]:
    seen, result = set(), []
    for item in items:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result


def user_base_candidates(local_appdata: Any, year: Any, internal: Any = None,
                         bits: Any = None) -> List[Path]:
    """Пути-кандидаты `%LOCALAPPDATA%\\Autodesk\\3dsMax\\<имя>` (см. `user_folder_names`)."""
    base = Path(local_appdata or "") / "Autodesk" / "3dsMax"
    return [base / name for name in user_folder_names(year, internal=internal, bits=bits)]

