"""Анализ сцены 3ds Max (`.max`): какие плагины ей нужны и чего не хватает (§12, §27, §32).

Ядро без Qt — импортируется и тестируется headless.

§32: `3dsmaxbatch.exe` больше не используется (без лицензии он не работает). Два пути:

* **закрытая сцена** (файл на диске) — `MaxFind.exe` из папки 3ds Max (утилита «External MAX
  File Finder» идёт вместе с Max) + офлайн-разбор `.max`: из файла читается блок File Summary
  Info «Used Plug-Ins» (имена DLL всех плагинов сцены) и сводка (`Objects` / `Total`), каждый
  плагин сверяется с папками `plugins` / `stdplugs` выбранной версии Max и сканом окружения
  (`environment_scan`). Max при этом не запускается — только чтение файла. Нет Max или нет
  `MaxFind.exe` — статус `no_maxfind` / `no_max` и сообщение «MaxFind не найден — анализ сцены
  невозможен».
* **открытая сцена** — через мост `3dsmax-mcp` (§27): `SceneMissingPlugIns` (чего не хватает),
  `pluginManager` (сводка: плагинов/классов), число узлов и классы объектов. Путь сравнивается
  нормализованно (`same_scene_path`: регистр, слэши, кириллица, `\\\\?\\`, `realpath`, по имени и
  хвосту папок); сцена в Max другая — `bridge_scene_decision` возвращает «сцена не та», и
  интерфейс показывает диалог выбора (анализировать открытую / открыть в Max / открыть в MaxFind).

Статусы (`SceneAnalysisResult.status`):

* `ok` — анализ выполнен;
* `no_scene` — файла нет или это не `.max`;
* `no_max` — 3ds Max не найден (или не найдена нужная версия) → «MaxFind не найден»;
* `no_maxfind` — в папке Max нет `MaxFind.exe` → «MaxFind не найден — анализ сцены невозможен»;
* `bridge_unavailable` — мост `3dsmax-mcp` недоступен («анализировать открытую сцену»);
* `no_open_scene` — в Max ничего не открыто;
* `error` — прочий отказ (файл не читается, зонд не ответил).

Сравнение «требуется сценой vs стоит у нас» (`compare=True`): `environment_scan.scan_environment()`
(V-Ray, MAXtoA, Scatter…), файлы `<корень Max>\\plugins`, `<корень Max>\\stdplugs` (рекурсивно,
до 3 уровней) и пакеты `ApplicationPlugins`. Только чтение: в сцену, Max и систему ничего не
пишется.
"""
from __future__ import annotations

import os
import re
import time
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Sequence, Tuple

from . import environment_scan
from . import max_detect
from . import mcp_bridge
from . import table_sort

# --- Имена файлов и значения по умолчанию ---------------------------------------------
MAXFIND_EXE_NAME = "MaxFind.exe"           # утилита «External MAX File Finder» из папки Max
SCAN_LIMIT = 64 * 1024 * 1024              # читаем начало .max (File Summary Info — в начале)
PLUGIN_DIRS = ("plugins", "stdplugs")      # где Max ищет плагины
PLUGIN_DIR_DEPTH = 3                       # plugins\\vrayplugins\\… — на 2–3 уровня глубже
OLE_SIGNATURE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"   # заголовок OLE-контейнера .max

# --- Статусы анализа -------------------------------------------------------------------
STATUS_OK = "ok"
STATUS_NO_SCENE = "no_scene"
STATUS_NO_MAX = "no_max"
STATUS_NO_MAXFIND = "no_maxfind"
STATUS_BRIDGE_UNAVAILABLE = "bridge_unavailable"
STATUS_NO_OPEN_SCENE = "no_open_scene"
STATUS_ERROR = "error"

STATUS_LABELS: Dict[str, str] = {
    STATUS_OK: "анализ выполнен",
    STATUS_NO_SCENE: "нет файла сцены",
    STATUS_NO_MAX: "3ds Max не найден",
    STATUS_NO_MAXFIND: "MaxFind не найден",
    STATUS_BRIDGE_UNAVAILABLE: "мост 3dsmax-mcp недоступен",
    STATUS_NO_OPEN_SCENE: "в Max сцена не открыта",
    STATUS_ERROR: "ошибка",
}

# §32: сообщение, когда анализ закрытой сцены невозможен
MAXFIND_NOT_FOUND_MESSAGE = "MaxFind не найден — анализ сцены невозможен"

# --- Вердикты по плагину ----------------------------------------------------------------
VERDICT_MISSING = "missing"              # не хватает: ни файла, ни продукта
VERDICT_NOT_LOADED = "not_loaded"        # файл лежит в plugins/stdplugs, но Max его не загрузил
VERDICT_OTHER_VERSION = "other_version"  # продукт стоит, но для другой версии Max
VERDICT_INSTALLED = "installed"          # продукт есть в окружении, но Max его не увидел
VERDICT_PRESENT = "present"              # §32: файл плагина на месте в папке Max (закрытая сцена)

VERDICT_LABELS: Dict[str, str] = {
    VERDICT_MISSING: "не хватает",
    VERDICT_NOT_LOADED: "файл есть, не загружен",
    VERDICT_OTHER_VERSION: "стоит для другой версии Max",
    VERDICT_INSTALLED: "стоит, но не загружен",
    VERDICT_PRESENT: "есть в Max",
}

VERDICT_NOTES: Dict[str, str] = {
    VERDICT_MISSING: "сцена откроется без него / криво",
    VERDICT_NOT_LOADED: "файл на месте — возможно, не подходит разрядность/версия",
    VERDICT_OTHER_VERSION: "поставьте продукт для этой версии 3ds Max",
    VERDICT_INSTALLED: "продукт найден в системе — переустановите/включите плагин",
    VERDICT_PRESENT: "",
}

# Расширения плагинов Max: по ним узнаём имя плагина в списке «Used Plug-Ins»
PLUGIN_EXTENSIONS = ("dll", "dlt", "dlu", "dlo", "dlr", "dle", "dla", "dlh", "dlm", "dlk",
                     "dlc", "flt", "flr", "gup", "bmi", "bms")
_PLUGIN_NAME_RE = re.compile(
    r"^[A-Za-z0-9_\-.+ ]{1,60}\.(?:" + "|".join(PLUGIN_EXTENSIONS) + r")$", re.IGNORECASE)
# Строки сводки File Summary Info: «Objects: 19», «Total: 31»
_STAT_RE = re.compile(r"^([A-Za-z][A-Za-z ]{1,30}): (\d+)$")
_ASCII_RUN_RE = re.compile(rb"[\x20-\x7e]{3,}")
_UTF16_RUN_RE = re.compile(rb"(?:[\x20-\x7e]\x00){3,}")

# Слова, которые ничего не говорят о продукте при сопоставлении имён
_STOP_WORDS = frozenset({
    "dll", "dlt", "dlu", "dlm", "flt", "dlo", "dlr", "dle", "dla", "gup", "mse", "mcr",
    "max", "3ds", "3dsmax", "plugin", "plugins", "the", "for", "and", "autodesk", "x64",
    "x32", "exe", "bin", "binaries",
})

_WORD_RE = re.compile(r"[a-z0-9]+")


def _tail(text: Any, limit: int = 600) -> str:
    """Последние `limit` символов текста (для «хвоста» ошибки в отчёте)."""
    value = str(text or "").strip()
    return value if len(value) <= limit else value[-limit:]


@dataclass(frozen=True)
class MissingPlugin:
    """Плагин/класс, который нужен сцене (по ответу Max или по списку «Used Plug-Ins») + вердикт."""

    file_name: str = ""      # GetMissingPlugInFileName (DLL/DLT/пакет) или имя DLL из .max
    class_name: str = ""     # GetMissingPlugInClassName
    class_id: str = ""       # GetMissingPlugInClassID (как вернул Max)
    description: str = ""    # GetMissingPlugInDescription
    verdict: str = VERDICT_MISSING
    matched: str = ""        # что нашли в системе (компонент/файл)
    note: str = ""           # своё пояснение для отчёта

    @property
    def title(self) -> str:
        """Как показать плагин в таблице/отчёте."""
        return (self.file_name or self.class_name or self.description
                or self.class_id or "неизвестный плагин")

    @property
    def verdict_label(self) -> str:
        return VERDICT_LABELS.get(self.verdict, self.verdict)

    @property
    def verdict_note(self) -> str:
        """Пояснение вердикта: своё или по умолчанию."""
        return self.note or VERDICT_NOTES.get(self.verdict, "")

    def to_dict(self) -> Dict[str, str]:
        return {"file_name": self.file_name, "class_name": self.class_name,
                "class_id": self.class_id, "description": self.description,
                "verdict": self.verdict, "verdict_label": self.verdict_label,
                "matched": self.matched, "note": self.note}


@dataclass(frozen=True)
class SceneAnalysisResult:
    """Итог анализа сцены: статус, что нужно сцене, чего не хватает, источник."""

    scene: str = ""
    status: str = STATUS_ERROR
    message: str = ""
    max_version: str = ""
    max_root: str = ""
    maxfind: str = ""                                   # §32: путь MaxFind.exe (было batch_exe)
    loaded: bool = False
    missing: Tuple[MissingPlugin, ...] = ()
    required: Tuple[str, ...] = ()                      # §32: плагины «Used Plug-Ins» из .max
    classes: Tuple[str, ...] = ()       # классы объектов, реально загруженные из сцены
    nodes: int = 0
    patches: Tuple[str, ...] = ()       # установленные патчи Max (из скана окружения)
    elapsed: float = 0.0
    source: str = ""
    compared: bool = False
    max_plugins: int = 0                # §32: плагинов видит запущенный Max (pluginManager)
    max_classes: int = 0                # §32: классов видит запущенный Max
    bridge_scene: str = ""              # §32: в Max открыта другая сцена (для диалога)

    @property
    def ok(self) -> bool:
        return self.status == STATUS_OK

    @property
    def status_label(self) -> str:
        return STATUS_LABELS.get(self.status, self.status)

    @property
    def missing_count(self) -> int:
        """Сколько плагинов реально не хватает (вердикт `present` не считается)."""
        return sum(1 for item in self.missing if item.verdict != VERDICT_PRESENT)

    def summary(self) -> str:
        """Короткая строка для UI."""
        head = self.status_label
        if self.scene:
            head += f": {Path(self.scene).name}"
        if not self.ok:
            return f"{head} — {self.message}" if self.message else head
        if not self.missing:
            return f"{head} — недостающих плагинов не найдено (узлов: {self.nodes})"
        absent = [item for item in self.missing if item.verdict == VERDICT_MISSING]
        tail = f"узлов: {self.nodes}"
        if self.required:
            tail = f"плагинов в сцене: {len(self.required)}; " + tail
        return (f"{head} — не хватает плагинов: {self.missing_count} "
                f"(нет в системе: {len(absent)}); {tail}")


@dataclass
class ProbeData:
    """Разобранный вывод зонда (мост `3dsmax-mcp`): недостающее, классы, узлы, сводка."""

    loaded: bool = False
    error: str = ""
    api_error: str = ""
    missing: List[MissingPlugin] = None   # type: ignore[assignment]
    classes: Tuple[str, ...] = ()
    nodes: int = 0
    plugins: int = 0                       # §32: pluginManager.plugins() / classes()
    plugin_classes: int = 0                # §32: pluginManager.classes()

    def __post_init__(self) -> None:
        if self.missing is None:
            self.missing = []


# --- MAXScript-зонд открытой сцены (мост 3dsmax-mcp) -----------------------------------

def _maxscript_string(value: Any) -> str:
    """Строковый литерал MAXScript: обратные слэши и кавычки экранируются."""
    text = str(value).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{text}"'


def build_open_scene_probe() -> str:
    """MAXScript-зонд для **уже открытой** сцены: недостающие плагины + сводка Max.

    Через мост `3dsmax-mcp` спрашиваем запущенный Max про открытую сцену: недостающие
    плагины (`SceneMissingPlugIns`), число узлов, классы объектов и сводку `pluginManager`
    (сколько плагинов/классов видит Max — «что стоит»). Ничего не загружаем и не сохраняем —
    чужую сессию 3ds Max не трогаем. Формат ответа — строки `SDM_*` (см. `parse_probe_output`).
    """
    return "\n".join([
        "-- Зонд открытой сцены (3ds Max Script Manager, §27/§32). Только чтение: сцену НЕ загружаем и НЕ сохраняем.",
        "(",
        '    format "SDM_BEGIN\\n"',
        '    format "SDM_LOADED\\t1\\n"',
        "    local missingCount = 0",
        "    local apiError = \"\"",
        "    try ( missingCount = SceneMissingPlugIns.GetMissingPlugInCount() ) catch ( apiError = getCurrentException() )",
        '    if apiError != "" do format "SDM_API_ERROR\\t%\\n" apiError',
        '    format "SDM_MISSING_COUNT\\t%\\n" (missingCount as string)',
        "    for i = 1 to missingCount do",
        "    (",
        '        local fileName = ""',
        '        local className = ""',
        '        local classId = ""',
        '        local descr = ""',
        '        try ( fileName = (SceneMissingPlugIns.GetMissingPlugInFileName i) as string ) catch ( fileName = "" )',
        '        try ( className = (SceneMissingPlugIns.GetMissingPlugInClassName i) as string ) catch ( className = "" )',
        '        try ( classId = (SceneMissingPlugIns.GetMissingPlugInClassID i) as string ) catch ( classId = "" )',
        '        try ( descr = (SceneMissingPlugIns.GetMissingPlugInDescription i) as string ) catch ( descr = "" )',
        '        format "SDM_MISSING\\t%\\t%\\t%\\t%\\n" fileName className classId descr',
        "    )",
        "    -- §32: сводка pluginManager — сколько плагинов/классов видит запущенный Max (-1 = не вышло)",
        "    local pluginCount = -1",
        "    local classCount = -1",
        "    try ( pluginCount = (pluginManager.plugins()).count ) catch ( pluginCount = -1 )",
        "    try ( classCount = (pluginManager.classes()).count ) catch ( classCount = -1 )",
        '    format "SDM_PLUGIN_COUNT\\t%\\n" (pluginCount as string)',
        '    format "SDM_CLASS_COUNT\\t%\\n" (classCount as string)',
        "    local nodeCount = 0",
        "    local classList = #()",
        "    try (",
        "        for o in objects do",
        "        (",
        "            local cn = (classOf o) as string",
        "            if (findItem classList cn == 0) do append classList cn",
        "        )",
        "        nodeCount = objects.count",
        "    ) catch ( classList = #() )",
        '    format "SDM_NODES\\t%\\n" (nodeCount as string)',
        '    format "SDM_CLASSES\\t%\\n" (classList as string)',
        '    format "SDM_END\\n"',
        '    "OK"',
        ")",
        "",
    ])


def _parse_class_list(text: str) -> Tuple[str, ...]:
    """`#("Box", "VRayMtl")` → `("Box", "VRayMtl")`; пустой список — `()`."""
    items = re.findall(r'"([^"]*)"', str(text or ""))
    if not items and text and text.strip() not in ("", "#()"):
        items = [part.strip().strip('"') for part in str(text).split(",")]
    return tuple(item for item in items if item)


def _parse_int(value: Any, default: int = 0) -> int:
    """Целое из строки ответа зонда (`-1` → -1, мусор → `default`)."""
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


def parse_probe_output(text: Any) -> ProbeData:
    """Разобрать вывод зонда (`SDM_*`, поля через табуляцию)."""
    data = ProbeData()
    for raw in str(text or "").splitlines():
        line = raw.rstrip("\r\n")
        if not line.startswith("SDM_"):
            continue
        parts = line.split("\t")
        key = parts[0].strip()
        values = [part.strip() for part in parts[1:]]
        if key == "SDM_LOADED":
            data.loaded = bool(values) and values[0] == "1"
        elif key == "SDM_ERROR":
            data.error = " ".join(values).strip()
        elif key == "SDM_API_ERROR":
            data.api_error = " ".join(values).strip()
        elif key == "SDM_NODES":
            data.nodes = _parse_int(values[0] if values else "", 0)
        elif key == "SDM_PLUGIN_COUNT":
            data.plugins = max(_parse_int(values[0] if values else "", -1), -1)
        elif key == "SDM_CLASS_COUNT":
            data.plugin_classes = max(_parse_int(values[0] if values else "", -1), -1)
        elif key == "SDM_CLASSES":
            data.classes = _parse_class_list(" ".join(values))
        elif key == "SDM_MISSING":
            file_name = values[0] if len(values) > 0 else ""
            class_name = values[1] if len(values) > 1 else ""
            class_id = values[2] if len(values) > 2 else ""
            description = ", ".join(v for v in values[3:] if v)
            if file_name or class_name or class_id or description:
                data.missing.append(MissingPlugin(file_name=file_name,
                                                  class_name=class_name,
                                                  class_id=class_id,
                                                  description=description))
    return data


# --- §32: закрытая сцена — MaxFind + офлайн-разбор .max ---------------------------------

def find_maxfind(max_root: Any) -> Optional[Path]:
    """§32: найти `MaxFind.exe` в папке 3ds Max (корень, `plugins`, `stdplugs`)."""
    if not max_root:
        return None
    root = Path(str(max_root))
    candidates = [root / MAXFIND_EXE_NAME]
    candidates.extend(root / folder / MAXFIND_EXE_NAME for folder in PLUGIN_DIRS)
    for path in candidates:
        try:
            if path.is_file():
                return path
        except OSError:
            continue
    return None


@dataclass(frozen=True)
class MaxFileScan:
    """§32: что прочитано из `.max` офлайн (без запуска Max)."""

    plugins: Tuple[str, ...] = ()          # имена DLL из блока «Used Plug-Ins»
    nodes: int = 0                         # «Scene Totals: Total» (иначе «Objects»)
    stats: Tuple[Tuple[str, str], ...] = ()
    error: str = ""

    @property
    def ok(self) -> bool:
        return not self.error

    def stat(self, name: str, default: str = "") -> str:
        """Значение строки сводки по имени (`Total`, `Objects`, `Faces`…)."""
        wanted = str(name or "").strip().lower()
        for key, value in self.stats:
            if key.strip().lower() == wanted:
                return value
        return default


def _iter_text_strings(data: bytes, encoding_hint: str = "latin-1") -> Iterator[str]:
    """Строки файла: ASCII-серии и UTF-16LE-серии (в `.max` встречаются оба вида)."""
    for match in _ASCII_RUN_RE.finditer(data):
        yield match.group().decode(encoding_hint, "replace")
    for match in _UTF16_RUN_RE.finditer(data):
        yield match.group().replace(b"\x00", b"").decode(encoding_hint, "replace")


def scan_max_file(scene_path: Any, limit: int = SCAN_LIMIT) -> MaxFileScan:
    """§32: офлайн-разбор `.max` — плагины («Used Plug-Ins») и сводка (числа).

    3ds Max пишет в блок File Summary Info список «Used Plug-Ins» — имена DLL всех плагинов,
    которые использовались в сцене (материалы, свет, рендерер, модификаторы). Каждое имя
    лежит отдельной строкой, поэтому читаются ASCII- и UTF-16-строки файла и отбираются
    похожие на имя плагина (`*.dlt`, `*.dlo`, `*.dlu`, `*.dlr`, `*.dll`, `*.dlm` …);
    из сводки берутся пары «Ключ: число» (`Total: 31` → узлы сцены).
    Ошибки чтения — `error` в результате, без исключений.
    """
    path = Path(str(scene_path))
    try:
        with open(path, "rb") as handle:
            data = handle.read(max(int(limit), 1))
    except OSError as error:
        return MaxFileScan(error=f"не удалось прочитать файл сцены: {error}")
    if not data.startswith(OLE_SIGNATURE):
        return MaxFileScan(error=f"это не файл сцены .max (нет OLE-заголовка): {path.name}")
    plugins: List[str] = []
    seen = set()
    stats: List[Tuple[str, str]] = []
    for raw in _iter_text_strings(data):
        text = raw.strip()
        if not text:
            continue
        if _PLUGIN_NAME_RE.match(text):
            key = text.lower()
            if key not in seen:
                seen.add(key)
                plugins.append(text)
            continue
        match = _STAT_RE.match(text)
        if match:
            pair = (match.group(1).strip(), match.group(2))
            if pair not in stats:
                stats.append(pair)
    nodes = 0
    for wanted in ("Total", "Objects"):
        for key, value in stats:
            if key.lower() == wanted.lower() and value.isdigit() and int(value) > 0:
                nodes = int(value)
                break
        if nodes:
            break
    return MaxFileScan(plugins=tuple(plugins), nodes=nodes, stats=tuple(stats))


# --- Сравнение «требуется сценой vs стоит у нас» ----------------------------------------

def installed_plugin_files(max_root: Any) -> Dict[str, Path]:
    """Индекс файлов плагинов Max: `{имя в нижнем регистре: путь}` (`plugins` + `stdplugs`).

    Рекурсивно до `PLUGIN_DIR_DEPTH` уровней: вендоры кладут плагины и в
    `plugins\\vrayplugins\\…`. Ошибки доступа не роняют скан.
    """
    index: Dict[str, Path] = {}
    if not max_root:
        return index
    root = Path(str(max_root))
    for folder_name in PLUGIN_DIRS:
        folder = root / folder_name
        try:
            if not folder.is_dir():
                continue
        except OSError:
            continue
        base_depth = len(folder.parts)
        for current, dirs, files in os.walk(folder):
            try:
                if len(Path(current).parts) - base_depth >= PLUGIN_DIR_DEPTH:
                    dirs[:] = []
            except OSError:
                dirs[:] = []
            for name in files:
                index.setdefault(name.lower(), Path(current) / name)
    return index


def name_tokens(text: Any) -> set:
    """Ключи имени плагина/продукта для мягкого сопоставления.

    `vray2024.dlt` → `{"vray2024", "vray"}`; `V-Ray` → `{"vray"}` (пробелы/дефисы
    склеиваются); служебные слова (`dll`, `dlt`, `3ds`, `max`, `plugin`…) отброшены.
    """
    words = _WORD_RE.findall(str(text or "").lower())
    keys = set()
    for word in words:
        if word in _STOP_WORDS or len(word) < 3:
            continue
        keys.add(word)
        stripped = word.rstrip("0123456789")
        if len(stripped) >= 3 and stripped not in _STOP_WORDS:
            keys.add(stripped)
    glued = "".join(words)
    if len(glued) >= 3:
        keys.add(glued)
        stripped = glued.rstrip("0123456789")
        if len(stripped) >= 3:
            keys.add(stripped)
    return keys - _STOP_WORDS


def _loose_match(left: set, right: set, shortest: int = 4) -> bool:
    """Одно слово — начало другого: `vraymtl` ↔ `vray`."""
    for one in left:
        if len(one) < shortest:
            continue
        for two in right:
            if len(two) >= shortest and (one.startswith(two) or two.startswith(one)):
                return True
    return False


def _component_names(component: environment_scan.EnvComponent) -> List[str]:
    """Имена, по которым продукт окружения сопоставляется с плагином сцены.

    Вендор (`Chaos`, `Autodesk`) намеренно не участвует: по нему один и тот же
    плагин цеплялся бы за первый попавшийся продукт того же вендора.
    """
    names = [component.name]
    names.extend(component.display_names)
    names.extend(component.paths[:1])
    return [name for name in names if name]


def _match_component(keys: set,
                     components: Sequence[environment_scan.EnvComponent]
                     ) -> Optional[environment_scan.EnvComponent]:
    """Найти продукт окружения по имени плагина (точно или по началу слова)."""
    if not keys:
        return None
    for component in components:
        for name in _component_names(component):
            other = name_tokens(name)
            if other and (keys & other or _loose_match(keys, other)):
                return component
    return None


def _decide_verdict(item: MissingPlugin,
                    components: Sequence[environment_scan.EnvComponent],
                    index: Dict[str, Path], version: str,
                    file_verdict: str = VERDICT_NOT_LOADED) -> MissingPlugin:
    """Вердикт по одному плагину: файл в папках Max / продукт другой версии / не хватает.

    `file_verdict` — что писать, если файл плагина лежит в `plugins`/`stdplugs`:
    `not_loaded` (сцена уже открыта в Max, а плагин не загрузился) или `present`
    (§32: закрытая сцена, файл просто на месте).
    """
    plugin_file = index.get(str(item.file_name or "").strip().lower()) if index else None
    if plugin_file is not None:
        if file_verdict == VERDICT_PRESENT:
            note = f"файл на месте: {plugin_file}"
        else:
            note = f"файл лежит в папке Max, но не загрузился: {plugin_file}"
        return replace(item, verdict=file_verdict, matched=str(plugin_file), note=note)
    text = " ".join([item.file_name, item.class_name, item.description])
    component = _match_component(name_tokens(text), components)
    if component is not None:
        years = tuple(component.max_versions)
        if years and version and version not in years:
            return replace(item, verdict=VERDICT_OTHER_VERSION,
                           matched=f"{component.name} (3ds Max: {', '.join(years)})",
                           note=(f"есть {component.name}, но для 3ds Max {', '.join(years)} — "
                                 f"для {version} не установлен"))
        source = component.source or "скан окружения"
        return replace(item, verdict=VERDICT_INSTALLED,
                       matched=f"{component.name} ({component.kind_label})",
                       note=(f"{component.name} найден в системе ({source}), "
                             "но файла в папке плагинов Max нет"))
    return replace(item, verdict=VERDICT_MISSING, matched="", note="")


def match_missing(missing: Sequence[MissingPlugin],
                  components: Optional[Sequence[environment_scan.EnvComponent]] = None,
                  max_root: Any = None, max_version: str = "",
                  compare: bool = True) -> Tuple[MissingPlugin, ...]:
    """Вердикт по каждому недостающему плагину (ответ Max): не хватает / файл есть / другая версия.

    `components` — скан окружения (`environment_scan.scan_environment()` по умолчанию):
    по нему видно, стоит ли продукт вообще и для какой версии 3ds Max.
    """
    items = list(missing)
    if not compare:
        return tuple(items)
    scan = (list(components) if components is not None
            else environment_scan.scan_environment())
    index = installed_plugin_files(max_root)
    version = str(max_version or "")
    return tuple(_decide_verdict(item, scan, index, version, VERDICT_NOT_LOADED)
                 for item in items)


def match_required(required: Sequence[str],
                   components: Optional[Sequence[environment_scan.EnvComponent]] = None,
                   max_root: Any = None, max_version: str = "",
                   compare: bool = True) -> Tuple[MissingPlugin, ...]:
    """§32: вердикт по каждому плагину из списка «Used Plug-Ins» закрытой сцены.

    Файл найден в `plugins`/`stdplugs` выбранной версии Max → `present` («есть в Max»),
    продукт есть в окружении, но для другой версии / файла нет → `other_version` /
    `installed`, иначе `missing`.
    """
    items = [MissingPlugin(file_name=str(name)) for name in required
             if str(name or "").strip()]
    if not compare:
        return tuple(items)
    scan = (list(components) if components is not None
            else environment_scan.scan_environment())
    index = installed_plugin_files(max_root)
    version = str(max_version or "")
    return tuple(_decide_verdict(item, scan, index, version, VERDICT_PRESENT)
                 for item in items)


def installed_patches(components: Optional[Sequence[environment_scan.EnvComponent]] = None,
                      max_version: str = "") -> Tuple[str, ...]:
    """Установленные патчи/сервис-паки Max из скана окружения (для справки в отчёте).

    Сцена не хранит требований к патчам — это только справка «что стоит».
    """
    scan = (list(components) if components is not None
            else environment_scan.scan_environment())
    patches: List[str] = []
    version = str(max_version or "")
    for component in scan:
        if component.kind != environment_scan.KIND_PATCH:
            continue
        if version and component.max_versions and version not in component.max_versions:
            continue
        line = component.name
        if component.version:
            line += f" ({component.version})"
        if line not in patches:
            patches.append(line)
    return tuple(patches)


# --- §27/§32: открытая сцена через мост 3dsmax-mcp -------------------------------------

BRIDGE_SOURCE = "мост 3dsmax-mcp (сцена открыта в 3ds Max)"
MAXFIND_SOURCE = "MaxFind.exe + офлайн-разбор .max (без запуска 3ds Max)"

# §32: что делать с выбранной сценой (решение для интерфейса)
BRIDGE_DECISION_ANALYZE = "analyze"            # анализировать выбранный файл (офлайн/мост)
BRIDGE_DECISION_OTHER_SCENE = "other_scene"    # в Max открыта другая сцена → диалог выбора


def _norm_scene_path(value: Any) -> str:
    """Путь сцены для сравнения: кавычки, слэши, `\\\\?\\`, `realpath`, регистр → единый вид."""
    text = str(value or "").strip().strip('"').strip("'").strip()
    if not text:
        return ""
    if text.startswith("\\\\?\\"):
        text = text[4:]
    text = text.replace("/", "\\")
    try:
        text = os.path.normpath(text)
    except (TypeError, ValueError):
        pass
    absolute = os.path.isabs(text) or (len(text) > 1 and text[1] == ":")
    real = ""
    if absolute:                       # относительное имя (`b.max`) по cwd не разворачиваем
        try:
            real = os.path.realpath(text)
        except (OSError, ValueError):
            real = ""
    return os.path.normcase(real or text)


def same_scene_path(left: Any, right: Any) -> bool:
    """Один ли это файл сцены (регистр/слэши/кириллица/`realpath`, по имени и хвосту папок).

    Кириллица сравнивается в нижнем регистре (`normcase`), слэши приводятся к `\\`,
    префикс `\\\\?\\` отбрасывается, существующие пути — через `realpath`. Если один путь —
    хвост другого (Max вернул только имя сцены или путь без папки), сравниваются имя файла
    и последние папки пути.
    """
    a, b = _norm_scene_path(left), _norm_scene_path(right)
    if not a or not b:
        return False
    if a == b:
        return True
    if a.endswith("\\" + b) or b.endswith("\\" + a):
        return True
    name_a, name_b = Path(a).name, Path(b).name
    if name_a != name_b:
        return False
    parts_a, parts_b = Path(a).parts, Path(b).parts
    if len(parts_a) == 1 or len(parts_b) == 1:
        return True          # Max вернул только имя сцены (без папки)
    return list(parts_a[-3:]) == list(parts_b[-3:])


def _bridge_info(bridge: Any = None) -> mcp_bridge.BridgeInfo:
    """Снимок моста: подмена для тестов (`BridgeInfo`), `False` — моста нет, иначе `probe()`."""
    if isinstance(bridge, mcp_bridge.BridgeInfo):
        return bridge
    if bridge is False:
        return mcp_bridge.BridgeInfo(available=False, error="мост не опрашивался")
    return mcp_bridge.probe()


def _bridge_kwargs(bridge: Any) -> Dict[str, Any]:
    """Адрес моста из `BridgeInfo` (для подмены в тестах — свои host/port)."""
    kwargs: Dict[str, Any] = {}
    host = getattr(bridge, "host", None)
    port = getattr(bridge, "port", None)
    if host:
        kwargs["host"] = host
    if port:
        kwargs["port"] = int(port)
    return kwargs


def bridge_scene_decision(scene: Any, bridge: Any = None) -> Tuple[str, str]:
    """§32: что делать с выбранной сценой с учётом открытой в Max: `(решение, сцена в Max)`.

    `("analyze", …)` — можно анализировать выбранный файл (Max не отвечает, сцена та же или
    в Max ничего не открыто); `("other_scene", сцена_в_Max)` — в Max открыта **другая**
    сцена: интерфейс показывает диалог выбора (анализировать открытую / открыть в Max /
    открыть в MaxFind), а не решает молча.
    """
    info = _bridge_info(bridge)
    if not getattr(info, "available", False):
        return BRIDGE_DECISION_ANALYZE, ""
    opened = str(getattr(info, "scene_file", "") or getattr(info, "scene", "") or "")
    if not opened.strip():
        return BRIDGE_DECISION_ANALYZE, ""
    if same_scene_path(opened, scene):
        return BRIDGE_DECISION_ANALYZE, opened
    return BRIDGE_DECISION_OTHER_SCENE, opened


def probe_open_scene_via_bridge(bridge: Any, *,
                                log: Optional[Callable[[str], None]] = None
                                ) -> Optional[ProbeData]:
    """Спросить открытую сцену через мост: `ProbeData` или `None` (мост не ответил)."""
    try:
        result = mcp_bridge.execute_maxscript(build_open_scene_probe(), read_only=True,
                                              **_bridge_kwargs(bridge))
    except mcp_bridge.BridgeError as error:
        if log:
            log(f"⚠️ Мост {mcp_bridge.BRIDGE_NAME}: не удалось спросить сцену — {error}")
        return None
    output = mcp_bridge.maxscript_output(result)
    if not str(output or "").strip():
        if log:
            log(f"⚠️ Мост {mcp_bridge.BRIDGE_NAME}: пустой ответ зонда открытой сцены")
        return None
    parsed = parse_probe_output(output)
    if not parsed.loaded:
        if log:
            log(f"⚠️ Мост {mcp_bridge.BRIDGE_NAME}: зонд открытой сцены не выполнился"
                + (f" — {parsed.error}" if parsed.error else ""))
        return None
    return parsed


def analyze_open_scene(*, bridge: Any = None, compare: bool = True,
                       components: Optional[Sequence[environment_scan.EnvComponent]] = None,
                       versions: Optional[Sequence[Dict[str, Any]]] = None,
                       max_root: Any = None, max_version: str = "",
                       log: Optional[Callable[[str], None]] = None) -> SceneAnalysisResult:
    """§32: «анализировать открытую сцену» — сцена берётся из моста, путь из UI не нужен.

    Спрашивает запущенный Max про **открытую** сцену: `SceneMissingPlugIns` (чего не хватает),
    `pluginManager` (сводка: плагинов/классов — «что стоит»), число узлов и классы объектов.
    Мост недоступен → `bridge_unavailable`; в Max ничего не открыто → `no_open_scene`.
    Ничего не загружается и не сохраняется — чужая сессия 3ds Max не меняется.
    """
    info = _bridge_info(bridge)
    if not getattr(info, "available", False):
        reason = str(getattr(info, "error", "") or "нет ответа")
        return SceneAnalysisResult(
            status=STATUS_BRIDGE_UNAVAILABLE,
            message=(f"мост {mcp_bridge.BRIDGE_NAME} недоступен ({reason}): откройте сцену в "
                     "3ds Max с установленным мостом 3dsmax-mcp"))
    scene_text = str(getattr(info, "scene_file", "") or getattr(info, "scene", "") or "")
    if not scene_text.strip():
        return SceneAnalysisResult(
            status=STATUS_NO_OPEN_SCENE,
            message="в 3ds Max ничего не открыто — откройте сцену и повторите")
    started = time.monotonic()
    parsed = probe_open_scene_via_bridge(info, log=log)
    if parsed is None:
        return SceneAnalysisResult(scene=scene_text, status=STATUS_ERROR,
                                   message="мост не ответил на зонд открытой сцены",
                                   source=BRIDGE_SOURCE)
    wanted_version = str(max_version or getattr(info, "version", "") or "")
    max_root_path, version = resolve_max(max_root, wanted_version, versions)
    missing = match_missing(parsed.missing, components=components, max_root=max_root_path,
                            max_version=version, compare=compare)
    patches = installed_patches(components, version) if compare else ()
    elapsed = time.monotonic() - started
    if log:
        log(f"🔎 Мост {mcp_bridge.BRIDGE_NAME}: открытая сцена {Path(scene_text).name} — "
            f"узлов {parsed.nodes}, не хватает плагинов: {len(missing)}"
            + (f", плагинов в Max: {parsed.plugins}" if parsed.plugins > 0 else ""))
    return SceneAnalysisResult(
        scene=scene_text, status=STATUS_OK, loaded=True, missing=missing,
        classes=parsed.classes, nodes=parsed.nodes, patches=patches,
        max_version=version, max_root=str(max_root_path or ""), elapsed=elapsed,
        source=BRIDGE_SOURCE, compared=bool(compare),
        max_plugins=max(parsed.plugins, 0), max_classes=max(parsed.plugin_classes, 0))


# --- Анализ сцены целиком --------------------------------------------------------------

def _version_of_root(root: Path) -> str:
    """Год версии Max из имени папки установки (`3ds Max 2024` → `2024`)."""
    try:
        year = max_detect.root_version(root)
    except Exception:
        return ""
    return "" if year == "unknown" else year


def resolve_max(max_root: Any = None, max_version: str = "",
                versions: Optional[Sequence[Dict[str, Any]]] = None
                ) -> Tuple[Optional[Path], str]:
    """Выбрать установку Max для анализа: `(корень, версия)` или `(None, '')`.

    `versions` — подмена списка версий для тестов (формат `max_detect.detect_versions`).
    Если корень не задан — берётся первая версия с `MaxFind.exe` (§32), иначе первая
    из списка; `max_version` задаёт конкретную версию.
    """
    if max_root:
        root = Path(str(max_root))
        return root, str(max_version or "") or _version_of_root(root)
    found = list(versions) if versions is not None else max_detect.detect_versions()
    if not found:
        return None, ""
    wanted = str(max_version or "")
    if wanted:
        for item in found:
            if str(item.get("version", "")) == wanted:
                return Path(str(item.get("path", ""))), wanted
        return None, ""
    for item in found:
        path = Path(str(item.get("path", "")))
        if find_maxfind(path) is not None:
            return path, str(item.get("version", ""))
    item = found[0]
    return Path(str(item.get("path", ""))), str(item.get("version", ""))


def analyze_scene(scene_path: Any, *, max_root: Any = None, max_version: str = "",
                  versions: Optional[Sequence[Dict[str, Any]]] = None,
                  compare: bool = True,
                  components: Optional[Sequence[environment_scan.EnvComponent]] = None,
                  log: Optional[Callable[[str], None]] = None, bridge: Any = None
                  ) -> SceneAnalysisResult:
    """Проанализировать сцену `.max`: какие плагины нужны и чего не хватает.

    §32: `3dsmaxbatch.exe` не используется. Если мост `3dsmax-mcp` отвечает и **эта же
    сцена открыта** в запущенном 3ds Max — спрашиваем Max напрямую (сцену не загружаем,
    чужую сессию не трогаем). Иначе — закрытый путь: `MaxFind.exe` в папке Max +
    офлайн-разбор `.max` (список «Used Plug-Ins» + сводка) и сверка с `plugins`/`stdplugs`
    выбранной версии и сканом окружения. Max не запускается, ничего не меняется.
    Никогда не бросает исключений: любой отказ — это статус в результате.

    Параметры для headless-тестов: `versions` (список установок Max), `components`
    (подмена скана окружения), `compare=False` — без сравнения с установленным,
    `bridge` (подмена моста: `BridgeInfo` или `False` — мост не спрашивать).
    """
    scene_text = str(scene_path or "")
    scene = Path(scene_text) if scene_text else None
    version = str(max_version or "")

    def failed(status: str, message: str, **extra: Any) -> SceneAnalysisResult:
        payload: Dict[str, Any] = {"max_version": version}
        payload.update(extra)
        return SceneAnalysisResult(scene=str(scene or ""), status=status, message=message,
                                   **payload)

    if scene is None or not scene_text or not scene.is_file():
        return failed(STATUS_NO_SCENE, f"файл сцены не найден: {scene_text or '—'}")
    if scene.suffix.lower() != ".max":
        return failed(STATUS_NO_SCENE,
                      f"это не сцена .max (расширение «{scene.suffix or 'нет'}»): {scene.name}")

    # §27/§32: сцена уже открыта в запущенном Max и мост отвечает — разбор через мост
    info = _bridge_info(bridge)
    bridge_scene = ""
    if getattr(info, "available", False):
        opened = str(getattr(info, "scene_file", "") or getattr(info, "scene", "") or "")
        if opened.strip() and same_scene_path(opened, scene):
            via_bridge = analyze_open_scene(bridge=info, compare=compare, components=components,
                                            versions=versions, max_root=max_root,
                                            max_version=version, log=log)
            if via_bridge.ok:
                return via_bridge
        elif opened.strip():
            bridge_scene = opened
            if log:
                log(f"ℹ️ Мост {mcp_bridge.BRIDGE_NAME}: в Max открыта другая сцена ({opened}) — "
                    f"анализ выбранного файла офлайн ({MAXFIND_EXE_NAME})")

    max_root_path, version = resolve_max(max_root, version, versions)
    if max_root_path is None:
        return failed(STATUS_NO_MAX,
                      f"{MAXFIND_NOT_FOUND_MESSAGE}: 3ds Max не найден"
                      + (f" (версия {version})" if version else ""),
                      bridge_scene=bridge_scene)
    maxfind = find_maxfind(max_root_path)
    if maxfind is None:
        return failed(STATUS_NO_MAXFIND,
                      f"{MAXFIND_NOT_FOUND_MESSAGE}: в папке 3ds Max {version or '?'} нет "
                      f"{MAXFIND_EXE_NAME} ({max_root_path})",
                      max_version=version, max_root=str(max_root_path),
                      bridge_scene=bridge_scene)
    started = time.monotonic()
    scan = scan_max_file(scene)
    if not scan.ok:
        return failed(STATUS_ERROR, scan.error, max_version=version,
                      max_root=str(max_root_path), maxfind=str(maxfind),
                      bridge_scene=bridge_scene, source=MAXFIND_SOURCE)
    missing = match_required(scan.plugins, components=components, max_root=max_root_path,
                             max_version=version, compare=compare)
    patches = installed_patches(components, version) if compare else ()
    absent = sum(1 for item in missing if item.verdict != VERDICT_PRESENT)
    elapsed = time.monotonic() - started
    if log:
        log(f"🔎 Сцена {scene.name}: {MAXFIND_EXE_NAME} ({maxfind}) — плагинов в сцене: "
            f"{len(scan.plugins)}, не хватает: {absent}, узлов: {scan.nodes}")
    return SceneAnalysisResult(
        scene=str(scene), status=STATUS_OK, loaded=True, missing=missing,
        required=scan.plugins, nodes=scan.nodes, patches=patches,
        max_version=version, max_root=str(max_root_path), maxfind=str(maxfind),
        elapsed=elapsed, source=MAXFIND_SOURCE, compared=bool(compare),
        bridge_scene=bridge_scene)


def format_report(result: SceneAnalysisResult) -> str:
    """Текстовый отчёт анализа сцены (для окна программы и логов)."""
    lines = [f"Анализ сцены: {result.scene or '—'}",
             "Статус: " + result.status_label
             + (f" — {result.message}" if result.message else "")]
    if result.max_version or result.max_root:
        lines.append(f"3ds Max: {result.max_version or '—'} ({result.max_root or '—'})")
    if result.maxfind:
        lines.append(f"MaxFind: {result.maxfind}")
    if result.elapsed:
        lines.append(f"Время: {result.elapsed:.1f} с")
    if result.source:
        lines.append(f"Источник: {result.source}")
    if result.bridge_scene:
        lines.append("В Max открыта другая сцена: " + result.bridge_scene)
    if result.patches:
        lines.append("Патчи 3ds Max (установлены): " + ", ".join(result.patches))
    if result.max_plugins or result.max_classes:
        lines.append(f"Запущенный Max: плагинов {result.max_plugins or '—'}, "
                     f"классов {result.max_classes or '—'}")
    if result.ok:
        if result.required:
            lines.append(f"Плагинов использует сцена (Used Plug-Ins): {len(result.required)}")
        lines.append(f"Узлов в сцене: {result.nodes}; классов объектов: {len(result.classes)}")
        if not result.missing:
            lines.append("Недостающих плагинов не найдено — сцена открывается полностью.")
        else:
            lines.append(f"Не хватает плагинов: {result.missing_count}")
            present = [item for item in result.missing if item.verdict == VERDICT_PRESENT]
            if present:
                lines.append(f"  на месте в Max: {len(present)} (файлы найдены в plugins/stdplugs)")
            for item in result.missing:
                if item.verdict == VERDICT_PRESENT:
                    continue
                line = f"  • {item.title} — {item.verdict_label}"
                if item.matched:
                    line += f" ({item.matched})"
                if item.verdict_note:
                    line += f": {item.verdict_note}"
                lines.append(line)
                if item.class_name and item.class_name != item.title:
                    lines.append("      класс: " + item.class_name
                                 + (f", class id: {item.class_id}" if item.class_id else ""))
        if not result.compared:
            lines.append("Сравнение с установленным отключено — показан список из Max.")
    return "\n".join(lines)


# --- §33: фильтры и сортировка таблицы «Анализ сцены» ------------------------------------
# Работает одинаково для закрытой сцены (MaxFind, офлайн) и открытой (мост): на входе —
# `result.missing`, т.е. список `MissingPlugin`.

SORT_NAME = "name"          # плагин / файл (столбец «Плагин / файл»)
SORT_CLASS = "class"        # класс (столбец «Класс»)
SORT_CLASS_ID = "class_id"  # класс (ID)
SORT_VERDICT = "verdict"    # статус (вердикт)
SORT_NOTE = "note"          # что делать / примечание
PLUGIN_SORT_KEYS: Tuple[str, ...] = (SORT_NAME, SORT_CLASS, SORT_CLASS_ID,
                                     SORT_VERDICT, SORT_NOTE)
PLUGIN_SORT_LABELS: Dict[str, str] = {
    SORT_NAME: "плагин / файл",
    SORT_CLASS: "класс",
    SORT_CLASS_ID: "класс (ID)",
    SORT_VERDICT: "статус",
    SORT_NOTE: "примечание",
}
#: Порядок вердиктов при сортировке по столбцу «Статус»: сначала то, чего не хватает
VERDICT_ORDER: Dict[str, int] = {
    VERDICT_MISSING: 0,
    VERDICT_NOT_LOADED: 1,
    VERDICT_OTHER_VERSION: 2,
    VERDICT_INSTALLED: 3,
    VERDICT_PRESENT: 4,
}

# --- Тип файла плагина (фильтр «Тип»): категория по расширению ---
CATEGORY_PLUGIN = "plugin"
CATEGORY_UTILITY = "utility"
CATEGORY_FILTER = "filter"
CATEGORY_MATERIAL = "material"
CATEGORY_GUP = "gup"
CATEGORY_OTHER = "other"
PLUGIN_CATEGORY_ORDER: Tuple[str, ...] = (CATEGORY_PLUGIN, CATEGORY_UTILITY, CATEGORY_FILTER,
                                          CATEGORY_MATERIAL, CATEGORY_GUP, CATEGORY_OTHER)
PLUGIN_CATEGORY_LABELS: Dict[str, str] = {
    CATEGORY_PLUGIN: "плагин (.dll/.dlm/.dlo…)",
    CATEGORY_UTILITY: "утилита (.dlu/.dlt)",
    CATEGORY_FILTER: "фильтр (.flt/.flr)",
    CATEGORY_MATERIAL: "материал (.bmi/.bms)",
    CATEGORY_GUP: "gup (.gup)",
    CATEGORY_OTHER: "прочее",
}
PLUGIN_EXT_CATEGORY: Dict[str, str] = {
    "dll": CATEGORY_PLUGIN, "dlm": CATEGORY_PLUGIN, "dlo": CATEGORY_PLUGIN,
    "dlr": CATEGORY_PLUGIN, "dle": CATEGORY_PLUGIN, "dla": CATEGORY_PLUGIN,
    "dlk": CATEGORY_PLUGIN, "dlc": CATEGORY_PLUGIN, "dlh": CATEGORY_PLUGIN,
    "dlu": CATEGORY_UTILITY, "dlt": CATEGORY_UTILITY,
    "flt": CATEGORY_FILTER, "flr": CATEGORY_FILTER,
    "bmi": CATEGORY_MATERIAL, "bms": CATEGORY_MATERIAL,
    "gup": CATEGORY_GUP,
}


def plugin_category(file_name: Any) -> str:
    """§33: категория плагина по расширению файла (ключ `PLUGIN_CATEGORY_LABELS`)."""
    name = str(file_name or "").strip().lower()
    ext = name.rsplit(".", 1)[-1] if "." in name else ""
    return PLUGIN_EXT_CATEGORY.get(ext, CATEGORY_OTHER)


def plugin_category_label(file_name: Any) -> str:
    """§33: подпись категории для фильтра «Тип» («плагин (.dll/.dlm/.dlo…)»)."""
    return PLUGIN_CATEGORY_LABELS.get(plugin_category(file_name), PLUGIN_CATEGORY_LABELS[
        CATEGORY_OTHER])


def plugin_categories(plugins: Sequence[MissingPlugin]) -> List[str]:
    """§33: значения фильтра «Тип» — подписи категорий из строк (в порядке важности)."""
    seen = {plugin_category(plugin.file_name) for plugin in plugins}
    return [PLUGIN_CATEGORY_LABELS[key] for key in PLUGIN_CATEGORY_ORDER if key in seen]


def plugin_verdicts(plugins: Sequence[MissingPlugin]) -> List[str]:
    """§33: значения фильтра «Статус» — подписи вердиктов из строк (по важности)."""
    seen = {str(getattr(plugin, "verdict", "") or "") for plugin in plugins}
    ordered = sorted(seen, key=lambda value: VERDICT_ORDER.get(value, 99))
    return [VERDICT_LABELS.get(value, value) for value in ordered if value]


def filter_plugins(plugins: Sequence[MissingPlugin], query: Any = "", verdict: Any = "",
                   category: Any = "") -> List[MissingPlugin]:
    """§33: фильтр таблицы «Анализ сцены» — поиск, статус (вердикт), тип (категория)."""
    needle = str(query or "").strip().lower()
    wanted_verdict = str(verdict or "").strip()
    wanted_category = str(category or "").strip()
    result: List[MissingPlugin] = []
    for plugin in plugins:
        if wanted_verdict and wanted_verdict not in (plugin.verdict, plugin.verdict_label):
            continue
        if wanted_category and wanted_category not in (plugin_category(plugin.file_name),
                                                       plugin_category_label(plugin.file_name)):
            continue
        if needle:
            haystack = " ".join((plugin.title, plugin.class_name, plugin.class_id,
                                 plugin.description, plugin.verdict_label, plugin.verdict_note,
                                 plugin.matched)).lower()
            if needle not in haystack:
                continue
        result.append(plugin)
    return result


def sort_plugins(plugins: Sequence[MissingPlugin], key: Any = SORT_NAME,
                 reverse: bool = False) -> List[MissingPlugin]:
    """§33: сортировка таблицы «Анализ сцены» — плагин, класс, ID, статус, примечание."""
    chosen = str(key or SORT_NAME)
    items = list(plugins)
    if chosen == SORT_CLASS:
        items.sort(key=lambda p: (table_sort.natural_key(p.class_name),
                                  table_sort.natural_key(p.title)), reverse=bool(reverse))
    elif chosen == SORT_CLASS_ID:
        items.sort(key=lambda p: (table_sort.natural_key(p.class_id),
                                  table_sort.natural_key(p.title)), reverse=bool(reverse))
    elif chosen == SORT_VERDICT:
        items.sort(key=lambda p: (VERDICT_ORDER.get(p.verdict, 99),
                                  table_sort.natural_key(p.title)), reverse=bool(reverse))
    elif chosen == SORT_NOTE:
        items.sort(key=lambda p: (table_sort.natural_key(p.verdict_note),
                                  table_sort.natural_key(p.title)), reverse=bool(reverse))
    else:
        items.sort(key=lambda p: table_sort.natural_key(p.title), reverse=bool(reverse))
    return items
