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

§20 A04: у компонента есть `origin_label` («своё / чужое») и `path_label` («где искал»),
а список для проверки можно фильтровать и сортировать (`filter_items`, `sort_items`;
`collect_items` принимает варианты сканирования `origin`, `kind`, `query`, `max_version`).

§27 (B01): если запущенный Max отвечает через мост `3dsmax-mcp` (`mcp_bridge`), проверка
идёт **через мост**, а не только по логу: `build_context(bridge=…)` кладёт в контекст
`BridgeInfo`, а `check_item` для плагинов спрашивает у Max список его классов
(`list_max_classes` — плагин регистрирует классы; класс найден → «загружен»). Моста нет —
прежнее поведение (лог / «файлы на месте») и пометка «мост 3dsmax-mcp: недоступен».

§29 (B34): макросы и скрипты проверяются по списку макросов запущенного Max
(`macros.list()` через мост — `mcp_bridge.list_macros`): макрос найден (по файлу-источнику
или по имени, у `.py` — по обёртке `<имя>_py`) → статус «загружен» с пометкой «виден в
3ds Max». Не нашли / мост недоступен / список макросов обрезан — прежнее поведение
(визуальная проверка, лог).
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from . import inventory
from . import mcp_bridge
from . import registry_store
from . import table_sort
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

# --- Мост 3dsmax-mcp (§27 B01) -----------------------------------------------------------
# Виды компонентов, которые регистрируют в Max классы/объекты: плагин и пакет.
# Скрипты из `scripts` и макросы Max классы не регистрируют — для них мост даёт только
# «Max отвечает» (список классов их не подтверждает).
BRIDGE_KINDS: Tuple[str, ...] = ("plugin", "plugins", "package")
# §29 (B34): виды, которые ищутся в списке макросов запущенного Max (`macros.list()`).
# `macro`/`macroscripts`/`usermacros` — сам макрос, `script`/`scripts` — скрипт (у `.py`
# в Max регистрируется обёртка `<имя>_py.mcr`), `mzp` — архив, распакованные макросы.
MACRO_KINDS: Tuple[str, ...] = ("macro", "macroscripts", "usermacros",
                                "script", "scripts", "mzp")
# Ключ кэша списка макросов в `CheckContext.bridge_cache`
_MACROS_CACHE_KEY = "__macros__"
# Слова, которые ничего не говорят о классе плагина: расширения и общие слова
# (у Max есть классы `Scene`, `Box`, `Material`… — совпадение по такому слову ничего
# не доказывает: `Scene Converter` ≠ «загружен» из-за класса `Scene`).
_NOT_CLASS_WORDS = frozenset({
    "dll", "dlt", "dlu", "dlm", "flt", "dlo", "dlr", "dle", "dla", "gup", "mse", "mcr",
    "max", "3ds", "3dsmax", "plugin", "plugins", "autodesk", "bundle", "pack", "x64",
    "x32", "win", "win64", "stdplugs", "applicationplugins",
    "scene", "object", "objects", "node", "nodes", "mesh", "material", "materials",
    "texture", "textures", "light", "lights", "camera", "cameras", "shape", "helper",
    "modifier", "modifiers", "render", "renderer", "manager", "converter", "script",
    "scripts", "tool", "tools", "utility", "utilities", "control", "system", "data",
    "file", "files", "view", "image", "images", "bitmap", "config", "settings", "panel",
    "window", "dialog", "browser", "editor", "viewer", "export", "import", "loader",
    "setup", "install", "installer", "demo", "sample", "test", "python",
})


def class_keywords(name: Any) -> List[str]:
    """Ключи для поиска класса плагина в запущенном Max (`vray2024.dlt` → `['vray2024', 'vray']`).

    Имя файла плагина обычно начинается с имени продукта, а классы плагина — тоже
    (`vray2024.dlt` → `VRayScene`, `VRayMtl`); поэтому ищем класс по началу слова.
    """
    stem = Path(str(name or "")).stem.lower()
    words = [part for part in re.split(r"[^a-z0-9]+", stem) if part]
    keys: List[str] = []
    for word in words + ["".join(words)]:
        for key in (word, word.rstrip("0123456789")):
            if len(key) >= 3 and key not in _NOT_CLASS_WORDS and key not in keys:
                keys.append(key)
    return keys

# Подсказка для вкладки
HINT_TEXT = ("1) Запустите 3ds Max.  2) Отметьте скрипты (или «Выбрать все»).  "
             "3) Нажмите «Проверить».")

# --- Своё / чужое и откуда взято (§20 A04) ---
ORIGIN_OWN = "own"
ORIGIN_FOREIGN = "foreign"
ORIGIN_ALL = "all"
ORIGIN_LABELS: Dict[str, str] = {
    ORIGIN_OWN: "своё (установлено программой)",
    ORIGIN_FOREIGN: "чужое (вне программы)",
}
# Где искали список для проверки (для интерфейса и отчёта)
SOURCES_TEXT = ("реестр программы (registry.json) + скан стандартных папок 3ds Max "
                "(inventory)")

# Сортировка списка проверки (§20 A04)
SORT_NAME = "name"
SORT_KIND = "kind"
SORT_VERSION = "version"
SORT_ORIGIN = "origin"
SORT_KEYS: Tuple[str, ...] = (SORT_NAME, SORT_KIND, SORT_VERSION, SORT_ORIGIN)
SORT_LABELS: Dict[str, str] = {
    SORT_NAME: "имя",
    SORT_KIND: "тип",
    SORT_VERSION: "версия 3ds Max",
    SORT_ORIGIN: "своё / чужое",
}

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

    @property
    def origin_label(self) -> str:
        """§20 A04: «своё (установлено программой)» или «чужое (вне программы)»."""
        return ORIGIN_LABELS.get(self.origin, self.origin or "—")

    @property
    def path_label(self) -> str:
        """§20 A04: где искали — главный путь (+сколько ещё), пусто — «путь не записан»."""
        if not self.paths:
            return "путь не записан"
        extra = f" (+{len(self.paths) - 1})" if len(self.paths) > 1 else ""
        return f"{self.paths[0]}{extra}"


@dataclass
class CheckContext:
    """Что известно о запущенном Max: процессы, лог и мост 3dsmax-mcp (§27)."""

    max_running: bool = False
    processes: List[Dict[str, Any]] = field(default_factory=list)
    log_path: Optional[Path] = None
    log_text: str = ""
    note: str = ""
    bridge: Optional[Any] = None          # §27: mcp_bridge.BridgeInfo (мост 3dsmax-mcp)
    bridge_cache: Dict[str, Any] = field(default_factory=dict)   # кэш ответов моста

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

    @property
    def bridge_available(self) -> bool:
        """§27: мост 3dsmax-mcp отвечает? (нет моста — False, без исключений)."""
        return bool(getattr(self.bridge, "available", False))

    @property
    def bridge_label(self) -> str:
        """§27: строка про мост — «доступен (…)» или «недоступен (…)»."""
        if not self.bridge:
            return f"мост {mcp_bridge.BRIDGE_NAME}: не проверялся"
        return str(getattr(self.bridge, "label", "") or f"мост {mcp_bridge.BRIDGE_NAME}")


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
                  local_appdata: Any = None, bridge: Any = None) -> CheckContext:
    """Собрать контекст проверки: запущен ли Max, где его лог, отвечает ли мост (§27).

    `processes`, `log_path` и `bridge` — подмена для headless-тестов (без живого Max).
    `bridge=None` — спросить мост 3dsmax-mcp (`mcp_bridge.probe()`, короткий таймаут,
    не бросает); `bridge=False` — мост не проверять.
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
    if bridge is not None:
        context.bridge = bridge
    else:
        context.bridge = mcp_bridge.probe()          # §27: недоступен → available=False
    return context


def collect_items(registry: Optional[Dict[str, Any]] = None,
                  targets: Sequence[Target] = (),
                  origin: Any = ORIGIN_ALL, kind: Any = "", query: Any = "",
                  max_version: Any = "") -> List[CheckItem]:
    """Список для проверки: записи реестра программы + найденное сканом «вне программы».

    §20 A04: варианты сканирования — `origin` (`all`/`own`/`foreign`), `kind` (вид или
    его подпись), `query` (поиск по имени/пути), `max_version` (версия Max: остаются
    компоненты этой версии и компоненты без привязки к версии). По умолчанию — всё,
    как было до §20.
    """
    reg = registry or {}
    items: List[CheckItem] = []
    for key, entry in reg.items():
        info = registry_store.normalize_entry(entry)
        raw_paths = [str(path) for path in (info.get("paths") or []) if str(path or "").strip()]
        if not raw_paths and info.get("path"):
            raw_paths = [str(info["path"])]
        items.append(CheckItem(name=str(key).split("|")[0], kind=str(info.get("type", "")),
                               version=str(info.get("version", "")), origin=ORIGIN_OWN,
                               paths=tuple(Path(path) for path in raw_paths)))
    for component in inventory.scan_installed(list(targets), reg):
        if component.origin == "own":
            continue                      # уже есть записью реестра
        items.append(CheckItem(name=component.name, kind=component.kind,
                               version=str(component.version or ""), origin=ORIGIN_FOREIGN,
                               paths=(Path(component.path),)))
    return filter_items(items, origin=origin, kind=kind, query=query,
                        max_version=max_version)


def filter_items(items: Sequence[CheckItem], origin: Any = ORIGIN_ALL, kind: Any = "",
                 query: Any = "", max_version: Any = "") -> List[CheckItem]:
    """§20 A04: фильтр списка проверки — своё/чужое, вид, поиск по имени/пути, версия Max."""
    wanted_origin = str(origin or ORIGIN_ALL).strip().lower()
    if wanted_origin in ("", "all", "все"):
        wanted_origin = ""
    wanted_kind = str(kind or "").strip()
    if wanted_kind in ("all", "все"):
        wanted_kind = ""
    needle = str(query or "").strip().lower()
    wanted_version = str(max_version or "").strip()
    result: List[CheckItem] = []
    for item in items:
        if wanted_origin and item.origin != wanted_origin:
            continue
        if wanted_kind and wanted_kind not in (item.kind, item.kind_label):
            continue
        if wanted_version and item.version and item.version != wanted_version:
            continue
        if needle:
            haystack = " ".join((item.name, item.kind_label, item.origin_label,
                                 item.version, item.path_label)).lower()
            if needle not in haystack:
                continue
        result.append(item)
    return result


def sort_items(items: Sequence[CheckItem], key: Any = SORT_NAME,
               reverse: bool = False) -> List[CheckItem]:
    """§20 A04: сортировка списка проверки — имя, вид, версия Max, своё/чужое.

    §33: `reverse=True` — обратный порядок (кнопка направления ↓ / клик по заголовку);
    версия Max сравнивается как числа (`table_sort`), а не строкой.
    """
    result = list(items)
    if key == SORT_KIND:
        result.sort(key=lambda item: (item.kind_label.lower(), item.name.lower()),
                    reverse=bool(reverse))
    elif key == SORT_VERSION:
        result.sort(key=lambda item: (table_sort.version_key(item.version), item.name.lower()),
                    reverse=bool(reverse))
    elif key == SORT_ORIGIN:
        result.sort(key=lambda item: (item.origin, item.name.lower()), reverse=bool(reverse))
    else:
        result.sort(key=lambda item: item.name.lower(), reverse=bool(reverse))
    return result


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


def _bridge_classes(context: CheckContext, keyword: str) -> Optional[List[str]]:
    """§27: классы запущенного Max с таким `keyword` (кэш в контексте; ошибка → None)."""
    bridge = context.bridge
    if not bridge or not getattr(bridge, "available", False):
        return None
    cache = context.bridge_cache
    key = str(keyword or "").lower()
    if key in cache:
        return cache[key]
    kwargs: Dict[str, Any] = {"limit": 20}
    host = getattr(bridge, "host", None)
    port = getattr(bridge, "port", None)
    if host:
        kwargs["host"] = host
    if port:
        kwargs["port"] = int(port)
    try:
        classes: Optional[List[str]] = mcp_bridge.list_max_classes(keyword=key, **kwargs)
    except Exception:                                   # мост отвалился — прежняя логика
        classes = None
    cache[key] = classes
    return classes


def bridge_check(item: CheckItem, context: CheckContext) -> Optional[CheckResult]:
    """§27: спросить запущенный Max через мост — видит ли он классы плагина.

    Плагин/пакет регистрирует в Max свои классы (`vray2024.dlt` → `VRayScene`…); если класс
    с ключом имени плагина в списке классов Max есть — компонент загружен. Ничего не нашли
    или мост недоступен — `None` (дальше решает прежняя проверка по логу).
    """
    if not context.bridge_available or item.kind not in BRIDGE_KINDS:
        return None
    keywords: List[str] = []
    for source in (item.name, *(Path(path).name for path in item.paths)):
        for keyword in class_keywords(source):
            if keyword not in keywords:
                keywords.append(keyword)
    for keyword in keywords:
        classes = _bridge_classes(context, keyword)
        if not classes:
            continue
        # Мост ищет подстроку (`scatter` → `ChaosScatterObject`) — берём только классы,
        # которые НАЧИНАЮТСЯ с ключа: иначе чужой плагин со словом в середине имени
        # сошёл бы за загруженный.
        prefixed = [name for name in classes if name.lower().startswith(keyword.lower())]
        if not prefixed:
            continue
        sample = prefixed[0]
        more = f" (+{len(prefixed) - 1})" if len(prefixed) > 1 else ""
        return CheckResult(item, STATUS_LOADED,
                           f"плагин виден в 3ds Max: класс «{sample}»{more} "
                           f"(мост {mcp_bridge.BRIDGE_NAME})")
    return None


def _bridge_macros(context: CheckContext) -> Optional[mcp_bridge.MacroList]:
    """§29 (B34): список макросов запущенного Max через мост (кэш в контексте; ошибка → None)."""
    bridge = context.bridge
    if not bridge or not getattr(bridge, "available", False):
        return None
    cache = context.bridge_cache
    if _MACROS_CACHE_KEY in cache:
        return cache[_MACROS_CACHE_KEY]
    kwargs: Dict[str, Any] = {"timeout": mcp_bridge.MACRO_LIST_TIMEOUT}
    host = getattr(bridge, "host", None)
    port = getattr(bridge, "port", None)
    if host:
        kwargs["host"] = host
    if port:
        kwargs["port"] = int(port)
    try:
        macros: Optional[mcp_bridge.MacroList] = mcp_bridge.list_macros(**kwargs)
    except Exception:                                   # мост отвалился — прежняя логика
        macros = None
    cache[_MACROS_CACHE_KEY] = macros
    return macros


def _macro_keys(item: CheckItem) -> Tuple[List[str], List[str]]:
    """§29 (B34): пути и имена, по которым компонент ищется в списке макросов Max.

    Имена: имя компонента, имя и основа имени каждого пути; для `.py` — ещё и
    `<основа>_py` (в Max у Python-скрипта обёртка-макрос с таким именем, §25/B27).
    """
    paths: List[str] = []
    names: List[str] = []

    def add(value: Any) -> None:
        text = str(value or "").strip()
        if not text:
            return
        lowered = text.lower()
        if lowered not in names:
            names.append(lowered)
        stem = Path(lowered).stem if "." in lowered else lowered
        if stem != lowered and stem not in names:
            names.append(stem)
        if lowered.endswith(".py") and f"{stem}_py" not in names:
            names.append(f"{stem}_py")

    add(item.name)
    for path in item.paths:
        text = str(path or "").strip()
        if not text or text in paths:
            continue
        paths.append(text)
        add(Path(text).name)
        add(Path(text).stem)
        if Path(text).suffix.lower() == ".py":
            add(f"{Path(text).stem}_py")
    return paths, names


def bridge_macro_check(item: CheckItem, context: CheckContext) -> Optional[CheckResult]:
    """§29 (B34): видит ли запущенный Max макрос/скрипт (`macros.list()` через мост).

    Макрос ищется по файлу-источнику (точный путь) и по имени (у `.py` — обёртка
    `<имя>_py`). Найден → «загружен» с пометкой «виден в 3ds Max». Не нашли, мост
    недоступен или список макросов обрезан — `None` (дальше решает прежняя проверка:
    лог / «нужна визуальная проверка»).
    """
    if not context.bridge_available or item.kind not in MACRO_KINDS:
        return None
    macros = _bridge_macros(context)
    if macros is None or not macros.items:
        return None
    paths, names = _macro_keys(item)
    found = macros.find(paths=paths, names=names)
    if found is None:
        return None
    category = f", категория «{found.category}»" if found.category else ""
    return CheckResult(item, STATUS_LOADED,
                       f"макрос виден в 3ds Max: «{found.name}»{category} "
                       f"(мост {mcp_bridge.BRIDGE_NAME})")


def check_item(item: CheckItem, context: CheckContext) -> CheckResult:
    """Проверить один компонент: файлы на диске → Max (мост/лог) → статус.

    §27: если мост `3dsmax-mcp` отвечает, плагины проверяются через него (классы Max);
    остальное — как раньше по логу Max. §29 (B34): макросы и скрипты — по списку
    макросов запущенного Max (`macros.list()` через мост).
    """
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
    via_bridge = bridge_check(item, context)          # §27: спросить Max через мост
    if via_bridge is not None:
        return via_bridge
    via_macros = bridge_macro_check(item, context)    # §29 (B34): макросы и скрипты
    if via_macros is not None:
        return via_macros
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
    if context.bridge_available:
        return CheckResult(item, STATUS_NOT_VISIBLE,
                           "Max отвечает по мосту, но имени нет в логе и классов плагина "
                           "не видно — " + hint)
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
        lines.append(f"  {context.bridge_label}")       # §27: мост 3dsmax-mcp
        if context.note:
            lines.append(f"  {context.note}")
    lines.append(summary_line(results))
    for result in results:
        line = f"  • {result.item.name} [{result.item.kind_label}"
        if result.item.version:
            line += f", 3ds Max {result.item.version}"
        line += f"] ({result.item.origin_label}) — {result.status_label}"
        if result.message:
            line += f": {result.message}"
        lines.append(line)
        if result.item.paths:
            lines.append(f"      где искал: {result.item.path_label}")
    return "\n".join(lines)
