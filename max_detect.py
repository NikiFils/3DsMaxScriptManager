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
"""
from __future__ import annotations

import ctypes
import os
import re
import time
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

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


def root_version(root: Path) -> str:
    """Версия из имени папки (`3ds Max 2024` → `2024`), иначе `unknown`."""
    match = _YEAR_RE.search(Path(root).name)
    return match.group(1) if match else "unknown"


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
