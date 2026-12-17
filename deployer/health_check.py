"""Проверка работоспособности установленных скриптов в запущенном 3ds Max (§12). Ядро без Qt.

Пользователь сам запускает 3ds Max, затем в программе отмечает скрипты (или «все»)
и жмёт «Проверить». Это зеркало блокировки установки/удаления (§14: там 3ds Max
обязан быть **закрыт**, здесь — наоборот, **запущен**).

Что проверяется (насколько возможно, без вмешательства в Max):

* процесс `3dsmax.exe` (`psutil`: PID, время старта; `-batch` не считается);
* лог Max: `%LOCALAPPDATA%\\Autodesk\\3dsMax\\<версия> …\\<язык>\\Network\\Max.log`
  (на машине 17.12.2026 у 2014/2022/2024 — именно `…\\ENU\\Network\\Max.log`);
* файлы компонента на диске (пути из реестра программы и скана `inventory`);
* упоминание файла/плагина в логе Max — загрузился или ошибка загрузки.

Статусы (`STATUS_*`):

* `loaded` — «загружен»: имя файла есть в логе Max и рядом нет ошибки;
* `not_visible` — «не видно»: Max запущен, лог есть, имени в нём нет;
* `files_ok` — «файлы на месте»: Max не запущен (или лог недоступен) — загрузку
  проверить нельзя, файлы на диске есть;
* `visual` — «нужна визуальная проверка»: макросы, Startup и скрипты из `scripts`
  в логе не отражаются — посмотрите в Max глазами;
* `no_files` — «файлы не найдены»: путей нет на диске.

Автоматическая техпроверка §8 (`installers.verify_install`) остаётся как была —
эта проверка её дополняет, а не заменяет. Ничего не устанавливается и не меняется.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from . import inventory
from . import registry_store
from .installers import Target

# --- Статусы проверки ------------------------------------------------------------------
STATUS_LOADED = "loaded"
STATUS_NOT_VISIBLE = "not_visible"
STATUS_FILES_OK = "files_ok"
STATUS_VISUAL = "visual"
STATUS_NO_FILES = "no_files"

STATUS_LABELS: Dict[str, str] = {
    STATUS_LOADED: "загружен",
    STATUS_NOT_VISIBLE: "не видно",
    STATUS_FILES_OK: "файлы на месте",
    STATUS_VISUAL: "нужна визуальная проверка",
    STATUS_NO_FILES: "файлы не найдены",
}

# Виды, которые в логе Max не отражаются — только глазами в Max.
# `script`/`macro`/`plugin` — типы записей реестра программы, остальные — виды `inventory`.
VISUAL_KINDS: Tuple[str, ...] = ("scripts", "script", "macroscripts", "usermacros",
                                 "macro", "startup")

# Подписи видов: виды скана (`inventory.KIND_LABELS`) + типы реестра программы
KIND_LABELS: Dict[str, str] = {
    **inventory.KIND_LABELS,
    "script": "скрипт",
    "macro": "макрос",
    "plugin": "плагин",
    "mzp": "архив .mzp",
}

# Подсказки «что смотреть глазами»
VISUAL_HINTS: Dict[str, str] = {
    "macroscripts": "макрос — откройте Max и найдите его в меню/панели (Customize)",
    "usermacros": "макрос — откройте Max и найдите его в меню/панели (Customize)",
    "macro": "макрос — откройте Max и найдите его в меню/панели (Customize)",
    "startup": "Startup-скрипт — проверьте окно/сообщение при запуске Max",
    "scripts": "скрипт из папки scripts сам не загружается — запустите его в Max",
    "script": "скрипт из папки scripts сам не загружается — запустите его в Max",
    "plugins": "плагин — проверьте в Max (Plug-in Manager / материалы)",
    "plugin": "плагин — проверьте в Max (Plug-in Manager / материалы)",
    "package": "пакет — проверьте в Max (Plug-in Manager / панель пакета)",
    "mzp": "архив .mzp — проверьте в Max установленные им файлы и макрос",
}

# Слова-маркеры ошибок в строке лога
ERROR_MARKERS: Tuple[str, ...] = ("error", "failed", "cannot", "can't", "unable",
                                  "not found", "ошибка", "не найден")

# Подсказка для вкладки
HINT_TEXT = ("1) Запустите 3ds Max.  2) Отметьте скрипты (или «Выбрать все»).  "
             "3) Нажмите «Проверить».")

# Хвост лога Max, который читаем (байт)
LOG_TAIL_BYTES = 400_000
# Файлы лога относительно папки локали пользователя
LOG_SUBPATHS: Tuple[Tuple[str, ...], ...] = (
    ("Network", "Max.log"),
    ("Max.log",),
    ("3dsmax.log",),
)


@dataclass(frozen=True)
class CheckItem:
    """Что проверяем: установленный компонент (запись реестра или найденный сканом)."""

    name: str
    kind: str = ""
    version: str = ""
    origin: str = "own"                 # own — установлено программой, foreign — вручную
    paths: Tuple[Path, ...] = ()

    @property
    def kind_label(self) -> str:
        """Подпись вида компонента для таблицы («скрипт», «плагин», «макрос»…)."""
        return KIND_LABELS.get(self.kind, self.kind or "—")

    @property
    def files_label(self) -> str:
        """Сколько путей записано (для таблицы)."""
        return f"файлов: {len(self.paths)}" if self.paths else "путь не записан"


@dataclass
class CheckContext:
    """Что известно о запущенном Max: процессы и лог."""

    max_running: bool = False
    processes: List[Dict[str, Any]] = field(default_factory=list)
    log_path: Optional[Path] = None
    log_text: str = ""
    note: str = ""

    @property
    def processes_label(self) -> str:
        """Короткая строка про запущенный Max для интерфейса."""
        if not self.max_running:
            return "3ds Max не запущен"
        pids = ", ".join(str(item.get("pid", "?")) for item in self.processes)
        return f"3ds Max запущен (PID: {pids})"

    @property
    def log_label(self) -> str:
        """Строка про лог Max для интерфейса."""
        if self.log_path is None:
            return "лог Max не найден"
        if not self.log_text:
            return f"лог Max пуст: {self.log_path}"
        return f"лог Max: {self.log_path}"


@dataclass(frozen=True)
class CheckResult:
    """Результат проверки одного компонента."""

    item: CheckItem
    status: str = STATUS_VISUAL
    message: str = ""

    @property
    def status_label(self) -> str:
        return STATUS_LABELS.get(self.status, self.status)

    @property
    def ok(self) -> bool:
        """Загружен или файлы на месте (не «не видно» и не «файлы не найдены»)."""
        return self.status in (STATUS_LOADED, STATUS_FILES_OK)


def _read_tail(path: Path, limit: int = LOG_TAIL_BYTES) -> str:
    """Прочитать хвост текстового файла (ошибки чтения — пустая строка)."""
    try:
        size = path.stat().st_size
        with open(path, "rb") as handle:
            if size > limit:
                handle.seek(size - limit)
            data = handle.read()
    except OSError:
        return ""
    for encoding in ("utf-8-sig", "utf-16", "cp1251", "latin-1"):
        try:
            return data.decode(encoding)
        except (UnicodeDecodeError, LookupError):
            continue
    return data.decode("utf-8", "replace")


def max_processes() -> List[Dict[str, Any]]:
    """Запущенные интерактивные 3ds Max: `[{pid, name, create_time, cmdline}]`.

    `3dsmax.exe -batch` (headless-запуск, в т.ч. наш анализ сцены) не считается:
    пользователь запускает Max сам, с окном.
    """
    result: List[Dict[str, Any]] = []
    try:
        import psutil
    except Exception:
        return result
    for proc in psutil.process_iter(["pid", "name", "create_time", "cmdline"]):
        try:
            name = str(proc.info.get("name") or "")
            if name.lower() != "3dsmax.exe":
                continue
            cmdline = " ".join(proc.info.get("cmdline") or [])
            if "-batch" in cmdline.lower():
                continue
            result.append({"pid": proc.info.get("pid"), "name": name,
                           "create_time": proc.info.get("create_time"),
                           "cmdline": cmdline})
        except psutil.Error:
            continue
    result.sort(key=lambda item: str(item.get("pid")))
    return result


def _is_locale_name(name: str) -> bool:
    """Папка локали Max — три буквы (`ENU`, `DEU`, регистр не важен)."""
    return len(name) == 3 and name.isalpha()


def max_log_candidates(version: str = "", local_appdata: Any = None) -> List[Path]:
    """Кандидаты лога Max: `…\\Autodesk\\3dsMax\\<версия> - 64bit\\<язык>\\Network\\Max.log`.

    `version` (год) сужает поиск; `local_appdata` — подмена `%LOCALAPPDATA%` для
    headless-тестов. Существующие файлы — первыми (самые свежие раньше).
    """
    base = str(local_appdata if local_appdata is not None
               else (os.environ.get("LOCALAPPDATA", "") or ""))
    if not base:
        return []
    root = Path(base) / "Autodesk" / "3dsMax"
    try:
        version_dirs = [item for item in root.iterdir() if item.is_dir()]
    except OSError:
        return []
    wanted = str(version or "")
    found: List[Path] = []
    for version_dir in version_dirs:
        if wanted and not version_dir.name.startswith(wanted):
            continue
        try:
            locale_dirs = [item for item in version_dir.iterdir()
                           if item.is_dir() and _is_locale_name(item.name)]
        except OSError:
            continue
        for locale_dir in locale_dirs:
            for parts in LOG_SUBPATHS:
                candidate = locale_dir.joinpath(*parts)
                if candidate.is_file():
                    found.append(candidate)
    found.sort(key=lambda path: path.stat().st_mtime if path.exists() else 0, reverse=True)
    return found


def latest_max_log(version: str = "", local_appdata: Any = None) -> Optional[Path]:
    """Самый свежий лог Max (или `None`)."""
    candidates = max_log_candidates(version, local_appdata)
    return candidates[0] if candidates else None


def build_context(version: str = "", log_path: Any = None, processes: Any = None,
                  local_appdata: Any = None) -> CheckContext:
    """Собрать контекст проверки: запущен ли Max, где его лог и что в нём.

    `processes` и `log_path` — подмена для headless-тестов (без живого Max).
    """
    context = CheckContext()
    context.processes = list(processes) if processes is not None else max_processes()
    context.max_running = bool(context.processes)
    if log_path is not None:
        text_path = str(log_path)
        resolved: Optional[Path] = Path(text_path) if text_path else None
    else:
        resolved = latest_max_log(version, local_appdata)
    context.log_path = (resolved if resolved is not None and resolved.is_file() else None)
    if context.log_path is not None:
        context.log_text = _read_tail(context.log_path)
    if context.max_running and context.log_path is None:
        context.note = "лог Max не найден — проверяется только наличие файлов"
    elif not context.max_running:
        context.note = "3ds Max не запущен — проверяется только наличие файлов"
    return context


def collect_items(registry: Optional[Dict[str, Any]] = None,
                  targets: Sequence[Target] = ()) -> List[CheckItem]:
    """Список для проверки: записи реестра программы + найденное сканом «вне программы»."""
    reg = registry or {}
    items: List[CheckItem] = []
    for key, entry in reg.items():
        info = registry_store.normalize_entry(entry)
        raw_paths = [str(path) for path in (info.get("paths") or []) if str(path or "").strip()]
        if not raw_paths and info.get("path"):
            raw_paths = [str(info["path"])]
        items.append(CheckItem(name=str(key).split("|")[0], kind=str(info.get("type", "")),
                               version=str(info.get("version", "")), origin="own",
                               paths=tuple(Path(path) for path in raw_paths)))
    for component in inventory.scan_installed(list(targets), reg):
        if component.origin == "own":
            continue                      # уже есть записью реестра
        items.append(CheckItem(name=component.name, kind=component.kind,
                               version=str(component.version or ""), origin="foreign",
                               paths=(Path(component.path),)))
    return items


def _needles(item: CheckItem) -> List[str]:
    """Что искать в логе Max: имя файла, имя без расширения, имя компонента."""
    needles: List[str] = []
    for path in item.paths:
        name = Path(path).name.lower()
        stem = Path(path).stem.lower()
        for candidate in (name, stem):
            if candidate and candidate not in needles:
                needles.append(candidate)
    name = str(item.name or "").strip().lower()
    if len(name) >= 4 and name not in needles:
        needles.append(name)
    return needles


def _log_lookup(item: CheckItem, text: str) -> Tuple[bool, str]:
    """Найти имя компонента в логе Max: `(найдено, строка с ошибкой или '')`."""
    needles = _needles(item)
    if not needles:
        return False, ""
    for line in str(text or "").lower().splitlines():
        for needle in needles:
            if needle and needle in line:
                if any(marker in line for marker in ERROR_MARKERS):
                    return True, line.strip()[:300]
                return True, ""
    return False, ""


def check_item(item: CheckItem, context: CheckContext) -> CheckResult:
    """Проверить один компонент: файлы на диске → запущен ли Max → лог Max."""
    if not item.paths:
        return CheckResult(item, STATUS_VISUAL,
                           "путь не записан — проверьте в 3ds Max вручную")
    missing = [path for path in item.paths if not path.exists()]
    if missing:
        shown = ", ".join(str(path) for path in missing[:3])
        extra = f" (+{len(missing) - 3})" if len(missing) > 3 else ""
        return CheckResult(item, STATUS_NO_FILES, f"нет на диске: {shown}{extra}")
    if not context.max_running:
        return CheckResult(item, STATUS_FILES_OK,
                           "3ds Max не запущен — файлы на диске есть; "
                           "запустите Max и проверьте ещё раз")
    if not context.log_text:
        return CheckResult(item, STATUS_VISUAL,
                           "лог Max не найден — проверьте в 3ds Max вручную")
    found, error_line = _log_lookup(item, context.log_text)
    if found and not error_line:
        return CheckResult(item, STATUS_LOADED, "имя найдено в логе Max")
    if found and error_line:
        return CheckResult(item, STATUS_NOT_VISIBLE, f"в логе Max ошибка: {error_line}")
    hint = VISUAL_HINTS.get(item.kind, "проверьте в 3ds Max вручную")
    if item.kind in VISUAL_KINDS:
        return CheckResult(item, STATUS_VISUAL, hint)
    return CheckResult(item, STATUS_NOT_VISIBLE,
                       "Max запущен, но имени нет в логе — " + hint)


def check_items(items: Sequence[CheckItem],
                context: Optional[CheckContext] = None) -> List[CheckResult]:
    """Проверить набор компонентов (контекст — `build_context()`, если не передан)."""
    ctx = context if context is not None else build_context()
    return [check_item(item, ctx) for item in items]


# --- Сводка и отчёт --------------------------------------------------------------------

STATUS_ORDER: Tuple[str, ...] = (STATUS_LOADED, STATUS_NOT_VISIBLE, STATUS_FILES_OK,
                                 STATUS_VISUAL, STATUS_NO_FILES)


def summary(results: Sequence[CheckResult]) -> Dict[str, int]:
    """Сколько результатов каждого статуса (ключи — `STATUS_LABELS`)."""
    counts = {status: 0 for status in STATUS_LABELS}
    for result in results:
        counts[result.status] = counts.get(result.status, 0) + 1
    return counts


def summary_line(results: Sequence[CheckResult]) -> str:
    """Короткая сводка: `Проверено: 5 (загружен: 1; не видно: 2; …)`."""
    counts = summary(results)
    parts = [f"{STATUS_LABELS[status]}: {counts[status]}"
             for status in STATUS_ORDER if counts.get(status)]
    tail = f" ({'; '.join(parts)})" if parts else ""
    return f"Проверено: {len(results)}{tail}"


def format_report(results: Sequence[CheckResult], context: Optional[CheckContext] = None) -> str:
    """Текстовый отчёт проверки (для «Журнала» и логов)."""
    lines = ["Проверка работоспособности (3ds Max должен быть запущен) —"]
    if context is not None:
        lines.append(f"  {context.processes_label}; {context.log_label}")
        if context.note:
            lines.append(f"  {context.note}")
    lines.append(summary_line(results))
    for result in results:
        line = f"  • {result.item.name} [{result.item.kind_label}"
        if result.item.version:
            line += f", 3ds Max {result.item.version}"
        line += f"] — {result.status_label}"
        if result.message:
            line += f": {result.message}"
        lines.append(line)
    return "\n".join(lines)
