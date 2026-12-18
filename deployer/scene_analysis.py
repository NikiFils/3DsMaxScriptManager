"""Анализ сцены 3ds Max (`.max`): какие плагины ей нужны и чего не хватает (B18, §12).

Ядро без Qt — импортируется и тестируется headless.

**Подход (вариант C аудита §3, `requirements-audit.md`).** Запустить установленный
`3dsmaxbatch.exe` (headless-режим 3ds Max) с нашим MAXScript-зондом: загрузить сцену
тихо (`loadMaxFile … quiet:true`) и спросить сам Max, каких плагинов не хватает —
`SceneMissingPlugIns.GetMissingPlugInCount()/GetMissingPlugInFileName()/…` (тот же
механизм, что у стокового `MacroScripts\\Macro_MissingPlugInEntitiesExplorer.mcr`).
Имена плагинов пишутся в файл результата, Max выходит. **Сцена не сохраняется**:
зонд не вызывает `saveMaxFile`, рендер не запускается.

Почему не офлайн-разбор `.max`: файл — OLE-контейнер, имён DLL/патчей в разбираемом
виде он не хранит, а таблицу «class ID ↔ плагин» знает только сам Max. Поэтому
точный ответ «чего не хватает сцене» даёт только Max; когда его нет — честный
статус и сообщение (см. `STATUS_*`).

Статусы (`SceneAnalysisResult.status`):

* `ok` — сцена загружена, список требуемого получен;
* `load_failed` — Max не смог открыть сцену (новее самой Max, битая, пароль);
* `no_scene` — файла нет или это не `.max`;
* `no_max` — 3ds Max не найден (или не найдена нужная версия);
* `no_batch` — `3dsmaxbatch.exe` в этой версии нет (появился в 3ds Max 2018.4);
* `timeout` — Max не уложился в таймаут (лицензия не дала, завис) — процесс снят;
* `error` — прочий отказ (Max упал, файл результата не записан).

Сравнение «требуется сценой vs стоит у нас» (`compare=True`, по умолчанию):
`environment_scan.scan_environment()` (V-Ray, MAXtoA, Scatter…), файлы
`<корень Max>\\plugins`, `<корень Max>\\stdplugs` и пакеты `ApplicationPlugins`.

Только чтение: Max запускается отдельным процессом с таймаутом и снимается вместе
с потомками (`psutil`, иначе `taskkill`), в сцену и систему ничего не пишется.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from . import environment_scan
from . import max_detect
from . import mcp_bridge

# --- Имена файлов и значения по умолчанию ---------------------------------------------
BATCH_EXE_NAME = "3dsmaxbatch.exe"
PROBE_SCRIPT_NAME = "sdm_scene_probe.ms"
PROBE_RESULT_NAME = "sdm_scene_probe.txt"
PROBE_LOG_NAME = "sdm_probe_max.log"
PROBE_LISTENER_NAME = "sdm_probe_listener.log"
PROBE_CONSOLE_NAME = "sdm_probe_console.txt"
DEFAULT_TIMEOUT = 180.0          # секунд: холодный старт Max + загрузка сцены
EXIT_GRACE = 5.0                 # сколько ждать выхода процесса после файла результата
BATCH_SINCE = "2018.4"           # с этой версии в 3ds Max есть 3dsmaxbatch.exe

# --- Статусы анализа -------------------------------------------------------------------
STATUS_OK = "ok"
STATUS_LOAD_FAILED = "load_failed"
STATUS_NO_SCENE = "no_scene"
STATUS_NO_MAX = "no_max"
STATUS_NO_BATCH = "no_batch"
STATUS_TIMEOUT = "timeout"
STATUS_ERROR = "error"

STATUS_LABELS: Dict[str, str] = {
    STATUS_OK: "анализ выполнен",
    STATUS_LOAD_FAILED: "сцена не открылась",
    STATUS_NO_SCENE: "нет файла сцены",
    STATUS_NO_MAX: "3ds Max не найден",
    STATUS_NO_BATCH: "нет 3dsmaxbatch.exe",
    STATUS_TIMEOUT: "таймаут",
    STATUS_ERROR: "ошибка",
}

# --- Вердикты по недостающему плагину --------------------------------------------------
VERDICT_MISSING = "missing"              # не хватает: ни файла, ни продукта
VERDICT_NOT_LOADED = "not_loaded"        # файл лежит в plugins/stdplugs, но не загрузился
VERDICT_OTHER_VERSION = "other_version"  # продукт стоит, но для другой версии Max
VERDICT_INSTALLED = "installed"          # продукт есть в окружении, но Max его не увидел

VERDICT_LABELS: Dict[str, str] = {
    VERDICT_MISSING: "не хватает",
    VERDICT_NOT_LOADED: "файл есть, не загружен",
    VERDICT_OTHER_VERSION: "стоит для другой версии Max",
    VERDICT_INSTALLED: "стоит, но не загружен",
}

VERDICT_NOTES: Dict[str, str] = {
    VERDICT_MISSING: "сцена откроется без него / криво",
    VERDICT_NOT_LOADED: "файл на месте — возможно, не подходит разрядность/версия",
    VERDICT_OTHER_VERSION: "поставьте продукт для этой версии 3ds Max",
    VERDICT_INSTALLED: "продукт найден в системе — переустановите/включите плагин",
}

# Слова, которые ничего не говорят о продукте при сопоставлении имён
_STOP_WORDS = frozenset({
    "dll", "dlt", "dlu", "dlm", "flt", "dlo", "dlr", "dle", "dla", "gup", "mse", "mcr",
    "max", "3ds", "3dsmax", "plugin", "plugins", "the", "for", "and", "autodesk", "x64",
    "x32", "exe", "bin", "binaries",
})

_WORD_RE = re.compile(r"[a-z0-9]+")


def _read_text(path: Any, limit: int = 2_000_000) -> str:
    """Прочитать текст (результат зонда/лог/консоль Max): ошибки чтения — пустая строка.

    Консоль 3ds Max в пакетном режиме бывает в UTF-16LE без BOM (`1\\x007\\x00…`) —
    такой текст распознаётся по нулевым байтам, иначе utf-8 «съел» бы его с NUL.
    """
    try:
        data = Path(path).read_bytes()
    except OSError:
        return ""
    if len(data) > limit:
        data = data[:limit]
    sample = data[:400]
    if sample.startswith(b"\xff\xfe") or sample.startswith(b"\xfe\xff"):
        try:
            return data.decode("utf-16")
        except UnicodeDecodeError:
            pass
    if sample.count(b"\x00") > max(len(sample) // 4, 1):
        for encoding in ("utf-16-le", "utf-16-be"):
            try:
                return data.decode(encoding)
            except UnicodeDecodeError:
                continue
    for encoding in ("utf-8-sig", "cp1251", "latin-1"):
        try:
            return data.decode(encoding)
        except (UnicodeDecodeError, LookupError):
            continue
    return data.decode("utf-8", "replace")


def _tail(text: Any, limit: int = 600) -> str:
    """Последние `limit` символов текста (для «хвоста» лога в отчёте)."""
    value = str(text or "").strip()
    return value if len(value) <= limit else value[-limit:]


@dataclass(frozen=True)
class MissingPlugin:
    """Плагин/класс, которого не хватило сцене (по ответу Max) + вердикт сравнения."""

    file_name: str = ""      # GetMissingPlugInFileName (DLL/DLT/пакет)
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
    """Итог анализа сцены: статус, требуемое сцене, чего не хватает, источник."""

    scene: str = ""
    status: str = STATUS_ERROR
    message: str = ""
    max_version: str = ""
    max_root: str = ""
    batch_exe: str = ""
    loaded: bool = False
    missing: Tuple[MissingPlugin, ...] = ()
    classes: Tuple[str, ...] = ()       # классы объектов, реально загруженные из сцены
    nodes: int = 0
    patches: Tuple[str, ...] = ()       # установленные патчи Max (из скана окружения)
    elapsed: float = 0.0
    source: str = ""
    log_tail: str = ""
    compared: bool = False

    @property
    def ok(self) -> bool:
        return self.status == STATUS_OK

    @property
    def status_label(self) -> str:
        return STATUS_LABELS.get(self.status, self.status)

    @property
    def missing_count(self) -> int:
        return len(self.missing)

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
        return (f"{head} — не хватает плагинов: {len(self.missing)} "
                f"(нет в системе: {len(absent)}); узлов: {self.nodes}")


@dataclass
class ProbeData:
    """Разобранный файл результата зонда."""

    loaded: bool = False
    error: str = ""
    api_error: str = ""
    missing: List[MissingPlugin] = None   # type: ignore[assignment]
    classes: Tuple[str, ...] = ()
    nodes: int = 0

    def __post_init__(self) -> None:
        if self.missing is None:
            self.missing = []


@dataclass
class RunOutcome:
    """Итог запуска `3dsmaxbatch.exe`: код возврата, файл результата, таймаут."""

    cmd: List[str] = None                 # type: ignore[assignment]
    pid: Optional[int] = None
    returncode: Optional[int] = None
    result_text: str = ""
    timed_out: bool = False
    killed: bool = False
    elapsed: float = 0.0
    error: str = ""
    log_path: Optional[Path] = None
    listener_path: Optional[Path] = None
    console_path: Optional[Path] = None
    console_text: str = ""                # stdout+stderr 3dsmaxbatch (лицензия и т.п.)

    def __post_init__(self) -> None:
        if self.cmd is None:
            self.cmd = []


# --- MAXScript-зонд --------------------------------------------------------------------

def _maxscript_string(value: Any) -> str:
    """Строковый литерал MAXScript: обратные слэши и кавычки экранируются."""
    text = str(value).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{text}"'


def build_probe_script(scene_path: Any, result_path: Any) -> str:
    """Текст MAXScript-зонда: загрузить сцену, собрать `SceneMissingPlugIns`, выйти.

    Зонд **только читает**: `saveMaxFile`/`saveNodes` не вызываются, сцена не
    изменяется. Формат ответа — строки `SDM_*` с табуляцией (см. `parse_probe_output`).
    `loadMaxFile … quiet:true` — без диалогов; если параметр `quiet` не принят
    (другая версия Max), второй вызов идёт без него.
    """
    scene = _maxscript_string(scene_path)
    result = _maxscript_string(result_path)
    return "\n".join([
        "-- Зонд анализа сцены (3ds Max Script Manager, §12). Только чтение: сцена НЕ сохраняется.",
        "(",
        f"    local outPath = {result}",
        f"    local scenePath = {scene}",
        "    local out = createFile outPath",
        "    if out != undefined then",
        "    (",
        '        format "SDM_BEGIN\\n" to:out',
        '        format "SDM_SCENE\\t%\\n" scenePath to:out',
        "        local loaded = false",
        '        local err = ""',
        "        try ( loaded = loadMaxFile scenePath quiet:true ) catch ( err = getCurrentException() )",
        '        if (not loaded) and (err != "") do',
        "        (",
        '            err = ""',
        "            try ( loaded = loadMaxFile scenePath ) catch ( err = getCurrentException() )",
        "        )",
        '        format "SDM_LOADED\\t%\\n" (if loaded then "1" else "0") to:out',
        '        if err != "" do format "SDM_ERROR\\t%\\n" err to:out',
        "        local missingCount = 0",
        '        local apiError = ""',
        "        try ( missingCount = SceneMissingPlugIns.GetMissingPlugInCount() ) catch ( apiError = getCurrentException() )",
        '        if apiError != "" do format "SDM_API_ERROR\\t%\\n" apiError to:out',
        '        format "SDM_MISSING_COUNT\\t%\\n" (missingCount as string) to:out',
        "        for i = 1 to missingCount do",
        "        (",
        '            local fileName = ""',
        '            local className = ""',
        '            local classId = ""',
        '            local descr = ""',
        '            try ( fileName = (SceneMissingPlugIns.GetMissingPlugInFileName i) as string ) catch ( fileName = "" )',
        '            try ( className = (SceneMissingPlugIns.GetMissingPlugInClassName i) as string ) catch ( className = "" )',
        '            try ( classId = (SceneMissingPlugIns.GetMissingPlugInClassID i) as string ) catch ( classId = "" )',
        '            try ( descr = (SceneMissingPlugIns.GetMissingPlugInDescription i) as string ) catch ( descr = "" )',
        '            format "SDM_MISSING\\t%\\t%\\t%\\t%\\n" fileName className classId descr to:out',
        "        )",
        "        local nodeCount = 0",
        "        local classList = #()",
        "        try (",
        "            for o in objects do",
        "            (",
        "                local cn = (classOf o) as string",
        "                if (findItem classList cn == 0) do append classList cn",
        "            )",
        "            nodeCount = objects.count",
        "        ) catch ( classList = #() )",
        '        format "SDM_NODES\\t%\\n" (nodeCount as string) to:out',
        '        format "SDM_CLASSES\\t%\\n" (classList as string) to:out',
        '        format "SDM_END\\n" to:out',
        "        close out",
        "    )",
        ")",
        "",
    ])


def _parse_class_list(text: str) -> Tuple[str, ...]:
    """`#("Box", "VRayMtl")` → `("Box", "VRayMtl")`; пустой список — `()`."""
    items = re.findall(r'"([^"]*)"', str(text or ""))
    if not items and text and text.strip() not in ("", "#()"):
        items = [part.strip().strip('"') for part in str(text).split(",")]
    return tuple(item for item in items if item)


def parse_probe_output(text: Any) -> ProbeData:
    """Разобрать файл результата зонда (`SDM_*`, поля через табуляцию)."""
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
            try:
                data.nodes = int(values[0]) if values and values[0] else 0
            except ValueError:
                data.nodes = 0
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


# --- §27 (B01): открытая сцена через мост 3dsmax-mcp -----------------------------------

BRIDGE_SOURCE = "мост 3dsmax-mcp (сцена открыта в 3ds Max)"


def build_open_scene_probe() -> str:
    """MAXScript-зонд для **уже открытой** сцены: тот же формат `SDM_*`, что у зонда batch.

    Через мост `3dsmax-mcp` спрашиваем запущенный Max про открытую сцену: недостающие
    плагины (`SceneMissingPlugIns`), число узлов и классы объектов. Ничего не загружаем
    и не сохраняем — чужую сессию 3ds Max не трогаем.
    """
    return "\n".join([
        "-- Зонд открытой сцены (3ds Max Script Manager, §27). Только чтение: сцену НЕ загружаем и НЕ сохраняем.",
        "(",
        '    format "SDM_BEGIN\\n"',
        '    format "SDM_LOADED\\t1\\n"',
        '    local missingCount = 0',
        '    local apiError = ""',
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


def _norm_scene_path(value: Any) -> str:
    """Путь сцены для сравнения: без кавычек, стандартные разделители, нижний регистр."""
    text = str(value or "").strip().strip('"').strip()
    if not text:
        return ""
    try:
        text = os.path.normpath(text)
    except (TypeError, ValueError):
        pass
    return os.path.normcase(text)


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


def analyze_open_scene_via_bridge(scene: Path, *, bridge: Any = None, compare: bool = True,
                                  components: Optional[Sequence[environment_scan.EnvComponent]] = None,
                                  max_root: Any = None, max_version: str = "",
                                  versions: Optional[Sequence[Dict[str, Any]]] = None,
                                  log: Optional[Callable[[str], None]] = None
                                  ) -> Optional[SceneAnalysisResult]:
    """§27: разобрать сцену через мост, если она уже открыта в запущенном Max.

    Возвращает результат или `None` — тогда работает прежний путь через `3dsmaxbatch.exe`
    (мост выключен `bridge=False`, недоступен, или в Max открыта другая сцена).
    """
    if bridge is False:
        return None
    info = bridge if bridge is not None else mcp_bridge.probe()
    if not getattr(info, "available", False):
        if log:
            log(f"ℹ️ Мост {mcp_bridge.BRIDGE_NAME} недоступен "
                f"({getattr(info, 'error', '') or 'нет ответа'}) — используется 3dsmaxbatch.exe")
        return None
    opened = str(getattr(info, "scene_file", "") or "")
    if _norm_scene_path(opened) != _norm_scene_path(scene):
        if log:
            log(f"ℹ️ Мост {mcp_bridge.BRIDGE_NAME}: в Max открыта другая сцена "
                f"({opened or 'сцена не открыта'}) — используется 3dsmaxbatch.exe")
        return None
    started = time.monotonic()
    parsed = probe_open_scene_via_bridge(info, log=log)
    if parsed is None:
        return None
    wanted_version = str(max_version or getattr(info, "version", "") or "")
    max_root_path, version = resolve_max(max_root, wanted_version, versions)
    missing = match_missing(parsed.missing, components=components, max_root=max_root_path,
                            max_version=version, compare=compare)
    patches = installed_patches(components, version) if compare else ()
    elapsed = time.monotonic() - started
    if log:
        log(f"🔎 Мост {mcp_bridge.BRIDGE_NAME}: сцена {scene.name} открыта в 3ds Max "
            f"{getattr(info, 'version', '') or version or '?'} — узлов {parsed.nodes}, "
            f"не хватает плагинов: {len(missing)}")
    return SceneAnalysisResult(
        scene=str(scene), status=STATUS_OK, loaded=True, missing=missing,
        classes=parsed.classes, nodes=parsed.nodes, patches=patches,
        max_version=version, max_root=str(max_root_path or ""), elapsed=elapsed,
        source=BRIDGE_SOURCE, compared=bool(compare))


# --- Запуск 3dsmaxbatch.exe ------------------------------------------------------------

def batch_command(batch_exe: Any, script_path: Any, log_path: Any,
                  listener_path: Any) -> List[str]:
    """Команда запуска: `3dsmaxbatch.exe <скрипт> -log … -listenerlog … -v 3`.

    Ключи — из `3dsmaxbatch.exe -help` (проверено 17.12.2026, Max 2024): `-log` —
    системный лог Max, `-listenerlog` — лог Listener (вывод `print/format`),
    `-v 3` — уровень «process information». Сохранение не запрашивается.
    """
    return [str(batch_exe), str(script_path), "-log", str(log_path),
            "-listenerlog", str(listener_path), "-v", "3"]


def _psutil_module():
    """Модуль psutil или None (без него снимаем процесс через `taskkill`)."""
    try:
        import psutil
        return psutil
    except Exception:
        return None


def _kill_process_tree(proc, started_at: float) -> None:
    """Снять `3dsmaxbatch.exe` и его потомков (в т.ч. `3dsmax.exe -batch`).

    `3dsmaxbatch.exe` — лаунчер: он запускает `3dsmax.exe -batch …` и передаёт
    скрипт через pipe, поэтому снимать надо всё дерево, а осиротевший
    `3dsmax.exe -batch` (создан после нашего старта) — отдельно.
    """
    ps = _psutil_module()
    if ps is not None:
        try:
            parent = ps.Process(proc.pid)
            children = parent.children(recursive=True)
        except ps.Error:
            children = []
        for child in children:
            try:
                child.kill()
            except ps.Error:
                pass
    try:
        proc.kill()
    except OSError:
        pass
    if ps is not None:
        try:
            for item in ps.process_iter(["pid", "name", "create_time", "cmdline"]):
                try:
                    if (item.info.get("name") or "").lower() != "3dsmax.exe":
                        continue
                    if float(item.info.get("create_time") or 0) < started_at - 5:
                        continue
                    cmdline = " ".join(item.info.get("cmdline") or []).lower()
                    if "-batch" in cmdline:
                        item.kill()
                except ps.Error:
                    continue
        except ps.Error:
            pass
    else:
        try:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=15)
        except (OSError, subprocess.SubprocessError):
            pass


def run_probe(batch_exe: Any, script_path: Any, result_path: Any, workdir: Any,
              timeout: float = DEFAULT_TIMEOUT) -> RunOutcome:
    """Запустить `3dsmaxbatch.exe` с зондом и дождаться файла результата.

    Таймаут обязателен: по нему процесс (вместе с потомками) снимается, а статус
    становится `timeout`. Сцена не сохраняется — Max только читает её.
    """
    work = Path(workdir)
    result_file = Path(result_path)
    log_path = work / PROBE_LOG_NAME
    listener_path = work / PROBE_LISTENER_NAME
    console_path = work / PROBE_CONSOLE_NAME
    cmd = batch_command(batch_exe, script_path, log_path, listener_path)
    outcome = RunOutcome(cmd=cmd, log_path=log_path, listener_path=listener_path,
                         console_path=console_path)
    started_at = time.time()
    started = time.monotonic()
    try:
        console = open(console_path, "wb")
    except OSError:
        console = None
    try:
        proc = subprocess.Popen(
            cmd, cwd=str(Path(batch_exe).parent), stdin=subprocess.DEVNULL,
            stdout=console if console is not None else subprocess.DEVNULL,
            stderr=subprocess.STDOUT if console is not None else subprocess.DEVNULL)
    except (OSError, ValueError) as error:
        outcome.error = f"не удалось запустить {Path(str(batch_exe)).name}: {error}"
        outcome.elapsed = time.monotonic() - started
        if console is not None:
            console.close()
        return outcome
    outcome.pid = proc.pid
    deadline = started + max(float(timeout), 1.0)
    while True:
        if result_file.is_file() and result_file.stat().st_size > 0:
            outcome.result_text = _read_text(result_file)
            break
        if proc.poll() is not None:
            for _ in range(8):          # процесс вышел — дать файлу появиться
                if result_file.is_file() and result_file.stat().st_size > 0:
                    break
                time.sleep(0.25)
            outcome.result_text = (_read_text(result_file)
                                   if result_file.is_file() else "")
            break
        if time.monotonic() >= deadline:
            outcome.timed_out = True
            break
        time.sleep(0.5)
    if proc.poll() is None:
        try:
            proc.wait(timeout=0.5 if outcome.timed_out else EXIT_GRACE)
        except subprocess.TimeoutExpired:
            pass
    if proc.poll() is None:
        _kill_process_tree(proc, started_at)
        outcome.killed = True
        try:
            proc.wait(timeout=EXIT_GRACE)
        except subprocess.TimeoutExpired:
            pass
    if console is not None:
        try:
            console.close()
        except OSError:
            pass
        outcome.console_text = _read_text(console_path)
    outcome.returncode = proc.poll()
    outcome.elapsed = time.monotonic() - started
    return outcome


# --- Сравнение «требуется сценой vs стоит у нас» ----------------------------------------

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


def _find_plugin_file(file_name: str, max_root: Any) -> Optional[Path]:
    """Файл с тем же именем в папках плагинов Max (`plugins`, `stdplugs`, корень)."""
    name = str(file_name or "").strip()
    if not name or not max_root:
        return None
    wanted = name.lower()
    root = Path(max_root)
    for folder in (root / "plugins", root / "stdplugs", root):
        try:
            entries = list(folder.iterdir())
        except OSError:
            continue
        for entry in entries:
            if entry.name.lower() == wanted:
                return entry
    return None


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


def match_missing(missing: Sequence[MissingPlugin],
                  components: Optional[Sequence[environment_scan.EnvComponent]] = None,
                  max_root: Any = None, max_version: str = "",
                  compare: bool = True) -> Tuple[MissingPlugin, ...]:
    """Вердикт по каждому недостающему плагину: не хватает / файл есть / другая версия.

    `components` — скан окружения (`environment_scan.scan_environment()` по умолчанию):
    по нему видно, стоит ли продукт вообще и для какой версии 3ds Max.
    """
    items = list(missing)
    if not compare:
        return tuple(items)
    scan = (list(components) if components is not None
            else environment_scan.scan_environment())
    version = str(max_version or "")
    result: List[MissingPlugin] = []
    for item in items:
        text = " ".join([item.file_name, item.class_name, item.description])
        keys = name_tokens(text)
        verdict, matched, note = VERDICT_MISSING, "", ""
        plugin_file = _find_plugin_file(item.file_name, max_root)
        if plugin_file is not None:
            verdict = VERDICT_NOT_LOADED
            matched = str(plugin_file)
            note = f"файл лежит в папке Max, но не загрузился: {plugin_file}"
        else:
            component = _match_component(keys, scan)
            if component is not None:
                years = tuple(component.max_versions)
                if years and version and version not in years:
                    verdict = VERDICT_OTHER_VERSION
                    matched = f"{component.name} (3ds Max: {', '.join(years)})"
                    note = (f"есть {component.name}, но для 3ds Max {', '.join(years)} — "
                            f"для {version} не установлен")
                else:
                    verdict = VERDICT_INSTALLED
                    matched = f"{component.name} ({component.kind_label})"
                    source = component.source or "скан окружения"
                    note = (f"{component.name} найден в системе ({source}), "
                            "но Max его не загрузил")
        result.append(replace(item, verdict=verdict, matched=matched, note=note))
    return tuple(result)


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


# --- Анализ сцены целиком --------------------------------------------------------------

def _license_note(*texts: Any) -> str:
    """Признак лицензионной ошибки в выводе 3dsmaxbatch/Max → пояснение или пусто.

    Проверено 17.12.2026 на машине Заказчика (Max 2022): `3dsmaxbatch.exe` пишет в
    stdout (UTF-16) `License Error: …` и `Authorize for license 3DSMAX2022 failed -
    ADLSDK_STATUS_LICENSE_NOT_CHECKED_OUT`, `License Startup Error`, код возврата -8.
    """
    text = " ".join(str(item or "") for item in texts).lower()
    if "license" not in text:
        return ""
    markers = ("license error", "license startup error", "license_not_checked_out",
               "not_checked_out", "not checked out")
    if any(marker in text for marker in markers):
        return (" — 3ds Max не получил лицензию (License Error / "
                "LICENSE_NOT_CHECKED_OUT): пакетный запуск невозможен — "
                "откройте сцену в 3ds Max вручную или проверьте вход в учётную запись")
    return ""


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
    Если корень не задан — берётся первая версия с `3dsmaxbatch.exe`, иначе первая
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
        if (path / BATCH_EXE_NAME).is_file():
            return path, str(item.get("version", ""))
    item = found[0]
    return Path(str(item.get("path", ""))), str(item.get("version", ""))


def analyze_scene(scene_path: Any, *, max_root: Any = None, max_version: str = "",
                  versions: Optional[Sequence[Dict[str, Any]]] = None,
                  timeout: float = DEFAULT_TIMEOUT, compare: bool = True,
                  components: Optional[Sequence[environment_scan.EnvComponent]] = None,
                  batch_exe: Any = None, workdir: Any = None,
                  log: Optional[Callable[[str], None]] = None, bridge: Any = None
                  ) -> SceneAnalysisResult:
    """Проанализировать сцену `.max`: какие плагины нужны и чего не хватает.

    §27 (B01): если мост `3dsmax-mcp` отвечает и **эта же сцена открыта** в запущенном
    3ds Max — спрашиваем Max напрямую (сцену не загружаем, чужую сессию не трогаем).
    Иначе — прежний путь: запускает `3dsmaxbatch.exe` (только чтение: сцена не сохраняется)
    с MAXScript-зондом, разбирает файл результата и сравнивает недостающее с установленным.
    Никогда не бросает исключений: любой отказ — это статус в результате.

    Параметры для headless-тестов: `versions` (список установок Max),
    `batch_exe` (подмена `3dsmaxbatch.exe`), `workdir` (папка для файлов зонда —
    не удаляется), `components` (подмена скана окружения), `compare=False` — без
    сравнения с установленным, `bridge` (подмена моста; `False` — мост не спрашивать).
    """
    scene_text = str(scene_path or "")
    scene = Path(scene_text) if scene_text else None
    max_root_path: Optional[Path] = None
    version = str(max_version or "")

    def failed(status: str, message: str, **extra: Any) -> SceneAnalysisResult:
        return SceneAnalysisResult(scene=str(scene or ""), status=status, message=message,
                                   max_version=version,
                                   max_root=str(max_root_path or ""), **extra)

    if scene is None or not scene_text or not scene.is_file():
        return failed(STATUS_NO_SCENE, f"файл сцены не найден: {scene_text or '—'}")
    if scene.suffix.lower() != ".max":
        return failed(STATUS_NO_SCENE,
                      f"это не сцена .max (расширение «{scene.suffix or 'нет'}»): {scene.name}")

    # §27: сцена уже открыта в запущенном Max и мост отвечает — разбор без 3dsmaxbatch
    via_bridge = analyze_open_scene_via_bridge(
        scene, bridge=bridge, compare=compare, components=components, max_root=max_root,
        max_version=version, versions=versions, log=log)
    if via_bridge is not None:
        return via_bridge

    max_root_path, version = resolve_max(max_root, version, versions)
    if max_root_path is None:
        return failed(STATUS_NO_MAX,
                      "3ds Max не найден" + (f" (версия {version})" if version else "")
                      + " — анализ сцены возможен только установленным 3ds Max")
    batch = Path(str(batch_exe)) if batch_exe else max_root_path / BATCH_EXE_NAME
    if not batch.is_file():
        return failed(STATUS_NO_BATCH,
                      f"в 3ds Max {version or '?'} нет {BATCH_EXE_NAME} "
                      f"(появился в 3ds Max {BATCH_SINCE}): {batch}")

    own_workdir = workdir is None
    work = Path(str(workdir)) if workdir else Path(tempfile.mkdtemp(prefix="sdm_scene_"))
    try:
        work.mkdir(parents=True, exist_ok=True)
        script_path = work / PROBE_SCRIPT_NAME
        result_path = work / PROBE_RESULT_NAME
        try:
            if result_path.exists():
                result_path.unlink()
            script_path.write_text(build_probe_script(scene, result_path),
                                   encoding="utf-8-sig")
        except OSError as error:
            return failed(STATUS_ERROR, f"не удалось записать файлы зонда: {error}",
                          batch_exe=str(batch))
        if log:
            log(f"🔎 Анализ сцены: {scene.name} → 3ds Max {version or '?'} ({batch})")
        outcome = run_probe(batch, script_path, result_path, work, timeout=timeout)
        log_text = _read_text(outcome.log_path) if outcome.log_path else ""
        listener_text = _read_text(outcome.listener_path) if outcome.listener_path else ""
        console_text = outcome.console_text or ""
        log_tail = _tail(log_text or listener_text or console_text)
        base = dict(batch_exe=str(batch), elapsed=outcome.elapsed,
                    source="3dsmaxbatch.exe + MAXScript (SceneMissingPlugIns)")
        if outcome.error:
            return failed(STATUS_ERROR, outcome.error, **base)
        if outcome.timed_out:
            return failed(STATUS_TIMEOUT,
                          f"3dsmaxbatch не ответил за {float(timeout):.0f} с — процесс снят"
                          + (_license_note(console_text, log_text, listener_text)
                             or " (нет лицензии / Max завис?)"),
                          log_tail=log_tail, **base)
        if not str(outcome.result_text or "").strip():
            code = outcome.returncode if outcome.returncode is not None else "?"
            license_note = _license_note(console_text, log_text, listener_text)
            if license_note:
                reason = f"Max не записал результат (код возврата {code}){license_note}"
            else:
                hint = ""
                if isinstance(outcome.returncode, int) and outcome.returncode != 0:
                    hint = (" — 3ds Max завершился, не дойдя до зонда: вероятно, нет "
                            "лицензии или Max не смог запуститься в пакетном режиме")
                reason = f"Max не записал результат (код возврата {code}){hint}"
            return failed(STATUS_ERROR, reason, log_tail=log_tail, **base)
        parsed = parse_probe_output(outcome.result_text)
        if not parsed.loaded:
            reason = (parsed.error
                      or "Max не смог загрузить сцену (файл новее Max, битый, пароль?)")
            if parsed.api_error:
                reason += f"; SceneMissingPlugIns: {parsed.api_error}"
            return failed(STATUS_LOAD_FAILED, reason, log_tail=log_tail, **base)
        missing = match_missing(parsed.missing, components=components,
                                max_root=max_root_path, max_version=version,
                                compare=compare)
        patches = installed_patches(components, version) if compare else ()
        if log:
            log(f"🔎 Сцена {scene.name}: узлов {parsed.nodes}, "
                f"не хватает плагинов: {len(missing)}")
        return SceneAnalysisResult(
            scene=str(scene), status=STATUS_OK, loaded=True, missing=missing,
            classes=parsed.classes, nodes=parsed.nodes, patches=patches,
            max_version=version, max_root=str(max_root_path),
            compared=bool(compare), **base)
    finally:
        if own_workdir:
            shutil.rmtree(work, ignore_errors=True)


def format_report(result: SceneAnalysisResult) -> str:
    """Текстовый отчёт анализа сцены (для окна программы и логов)."""
    lines = [f"Анализ сцены: {result.scene or '—'}",
             "Статус: " + result.status_label
             + (f" — {result.message}" if result.message else "")]
    if result.max_version or result.max_root:
        lines.append(f"3ds Max: {result.max_version or '—'} ({result.max_root or '—'})")
    if result.batch_exe:
        lines.append(f"Запуск: {result.batch_exe}")
    if result.elapsed:
        lines.append(f"Время: {result.elapsed:.1f} с")
    if result.source:
        lines.append(f"Источник: {result.source}")
    if result.patches:
        lines.append("Патчи 3ds Max (установлены): " + ", ".join(result.patches))
    if result.ok:
        lines.append(f"Узлов в сцене: {result.nodes}; классов объектов: {len(result.classes)}")
        if not result.missing:
            lines.append("Недостающих плагинов не найдено — сцена открывается полностью.")
        else:
            lines.append(f"Не хватает плагинов: {len(result.missing)}")
            for item in result.missing:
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
    if result.log_tail:
        lines.extend(["", "Хвост лога Max:", result.log_tail])
    return "\n".join(lines)
