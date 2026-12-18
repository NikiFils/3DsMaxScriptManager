"""Клиент моста `3dsmax-mcp`: запущенный 3ds Max ↔ наша программа (§27, B01). Ядро без Qt.

Зачем. До §27 программа о запущенном 3ds Max знала только по процессу (`psutil`) и
логу `Network\\Max.log` (`health_check`), а «Анализ сцены» поднимал `3dsmaxbatch.exe`
(без пакетной лицензии он не работает). Расширение `3dsmax-mcp` (vino3dx) держит
внутри Max обычный TCP-сервер (мост) и отвечает на команды — через него можно
спросить сам Max: жив ли он, какая версия, что в сцене, какие классы/плагины видит.

Протокол моста (проверено 18.12.2026, Max 2024 / 26.1 ENU, порт 8765):

* TCP `127.0.0.1:8765` (порт по умолчанию; в настройках `maxmcp` есть `port_scan`);
* запрос — одна строка JSON + `\\n`:  `{"id":N,"method":"<имя>","params":{...},"lang":"en"}`;
* ответ — одна строка JSON:  `{"id":N,"ok":true,"result":{...}}`
  (ошибка: `{"id":N,"ok":false,"error":{"kind":"…","message":"…"}}`);
* строка на проводе — ASCII: не-ASCII текст приходит как `\\u00XX` (байты ANSI-кодировки),
  поэтому ответ раскодируется `from_wire` (на Windows ANSI = `mbcs`).

MCP-сервер (`python -m maxmcp`, stdio JSON-RPC) программе **не нужен**: это прослойка
для Cline/Claude. Ходим прямо в TCP моста — без зависимости от стороннего пакета,
без дочерних процессов и без stdio-протокола.

Что используем (методы моста, всего их 373 — `bridge_capabilities`):

* `bridge_status` — доступен ли мост, версия Max, сцена, число объектов (`probe`);
* `execute_maxscript` — выполнить MAXScript и получить вывод (`execute_maxscript`);
* `list_max_classes` — классы, которые видит Max (плагины/скрипты — `list_max_classes`);
* `does_class_exist`, `list_scene_classes` — проверка класса и классы сцены;
* `macros.list()` — список макросов запущенного Max (§29, B34: `list_macros`);
  §31 (B35): `output` моста режется на 32768 символах, поэтому полный список снимается
  в файл (`openLog` + `macros.list()` → локальное чтение файла, без лимита моста).

Ничего не бросается наружу без нужды: `probe()` не бросает никогда (недоступный мост —
это `BridgeInfo(available=False)`), `call()` бросает `BridgeError`/`BridgeUnavailable`.
"""
from __future__ import annotations

import json
import platform
import re
import socket
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

# --- Параметры подключения по умолчанию (совпадают с maxmcp/config.py) --------------------
BRIDGE_NAME = "3dsmax-mcp"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8765
DEFAULT_TIMEOUT = 5.0          # секунд на ответ обычной команды
PROBE_TIMEOUT = 1.5            # секунд на проверку «мост жив» (один round-trip)
READ_CHUNK = 65536

# --- Кодировка провода: строки приходят как latin-1-вид ANSI-байтов ----------------------
try:                                                    # pragma: no cover - platform dependent
    _ANSI = "mbcs" if platform.system() == "Windows" else "utf-8"
except Exception:                                       # pragma: no cover
    _ANSI = "utf-8"


def to_wire(value: Any) -> Any:
    """Python str → форма, которую понимает MAXScript-сторона (`\\u00XX`, ASCII на проводе)."""
    if isinstance(value, str):
        try:
            return value.encode(_ANSI, "replace").decode("latin-1")
        except (LookupError, UnicodeError):
            return value
    if isinstance(value, dict):
        return {key: to_wire(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_wire(item) for item in value]
    return value


def from_wire(value: Any) -> Any:
    """Обратное к `to_wire`: `\\u00XX`-строки → нормальный текст (кириллица не ломается).

    Строка с символами > U+00FF уже декодирована (например, локализованная ошибка Max) —
    её не трогаем, иначе получилась бы каша.
    """
    if isinstance(value, str):
        if any(ord(ch) > 0xFF for ch in value):
            return value
        try:
            return value.encode("latin-1", "backslashreplace").decode(_ANSI, "replace")
        except (LookupError, UnicodeError):
            return value
    if isinstance(value, dict):
        return {key: from_wire(item) for key, item in value.items()}
    if isinstance(value, list):
        return [from_wire(item) for item in value]
    return value


# --- Ошибки ------------------------------------------------------------------------------

class BridgeError(RuntimeError):
    """Мост ответил ошибкой или не ответил."""

    kind = "bridge_error"


class BridgeUnavailable(BridgeError):
    """Мост не запущен/недоступен (нет соединения или таймаут)."""

    kind = "unavailable"


# --- Снимок состояния моста --------------------------------------------------------------

@dataclass(frozen=True)
class BridgeInfo:
    """Ответ `bridge_status`: доступен ли мост, какой Max, что открыто в сцене."""

    available: bool = False
    host: str = DEFAULT_HOST
    port: int = DEFAULT_PORT
    version: str = ""            # год 3ds Max: «2024»
    internal: str = ""           # внутренняя версия: «26»
    language: str = ""           # язык Max: «ENU»
    scene: str = ""              # имя открытой сцены (maxFileName)
    scene_path: str = ""         # папка сцены (maxFilePath)
    objects: int = 0             # объектов в сцене
    selection: int = 0           # выделено объектов
    handlers: int = 0            # команд зарегистрировано в мосте
    elapsed: float = 0.0         # сколько ждали ответ, с
    error: str = ""              # почему недоступен (пусто — доступен)

    @property
    def address(self) -> str:
        """`127.0.0.1:8765` — для логов и отчётов."""
        return f"{self.host}:{self.port}"

    @property
    def label(self) -> str:
        """Короткая строка для интерфейса: доступен / недоступен (с версией и сценой)."""
        if not self.available:
            tail = f" ({self.error})" if self.error else ""
            return f"мост {BRIDGE_NAME}: недоступен{tail}"
        parts: List[str] = []
        if self.version:
            version = f"3ds Max {self.version}"
            if self.language:
                version += f" {self.language}"
            parts.append(version)
        parts.append(f"объектов: {self.objects}")
        return f"мост {BRIDGE_NAME}: доступен ({', '.join(parts)})"

    @property
    def scene_file(self) -> str:
        """Полный путь открытой сцены (пусто — сцена не открыта/не сохранена)."""
        if not self.scene:
            return ""
        if not self.scene_path:
            return self.scene
        return str(self.scene_path).rstrip("\\/") + "\\" + self.scene


# --- Транспорт ---------------------------------------------------------------------------

def _read_line(sock: socket.socket) -> bytes:
    """Прочитать одну строку ответа (до `\\n`)."""
    buffer = bytearray()
    while True:
        chunk = sock.recv(READ_CHUNK)
        if not chunk:
            break
        buffer.extend(chunk)
        if b"\n" in buffer:
            break
    return bytes(buffer.split(b"\n", 1)[0])


def _request(method: str, params: Optional[Dict[str, Any]] = None, *,
             host: str = DEFAULT_HOST, port: int = DEFAULT_PORT,
             timeout: float = DEFAULT_TIMEOUT, request_id: int = 1) -> Dict[str, Any]:
    """Один запрос к мосту → разобранный ответ (словарь). Ошибки — `BridgeError`."""
    payload = {"id": int(request_id), "method": str(method), "params": params or {},
               "lang": "en"}
    line = json.dumps(to_wire(payload), ensure_ascii=True, separators=(",", ":")) + "\n"
    try:
        sock = socket.create_connection((host, int(port)), timeout=max(float(timeout), 0.1))
    except OSError as error:
        raise BridgeUnavailable(f"мост {host}:{port} недоступен: {error}") from error
    try:
        sock.settimeout(max(float(timeout), 0.1))
        sock.sendall(line.encode("ascii", "replace"))
        raw = _read_line(sock)
    except socket.timeout as error:
        raise BridgeUnavailable(f"мост {host}:{port} не ответил за {timeout} с") from error
    except OSError as error:
        raise BridgeUnavailable(f"мост {host}:{port} оборвал связь: {error}") from error
    finally:
        try:
            sock.close()
        except OSError:
            pass
    text = raw.decode("ascii", "replace").strip()
    if not text:
        raise BridgeError("мост закрыл соединение без ответа")
    try:
        data = json.loads(text)
    except ValueError as error:
        raise BridgeError(f"ответ моста — не JSON: {text[:200]}") from error
    if not isinstance(data, dict):
        raise BridgeError(f"ответ моста — не объект JSON: {text[:200]}")
    if not data.get("ok"):
        failure = data.get("error") or {}
        if isinstance(failure, str):
            failure = {"message": failure}
        message = str(from_wire(failure.get("message") or failure.get("kind") or "ошибка"))
        raise BridgeError(message)
    return data


def call(method: str, params: Optional[Dict[str, Any]] = None, *,
         host: str = DEFAULT_HOST, port: int = DEFAULT_PORT,
         timeout: float = DEFAULT_TIMEOUT) -> Any:
    """Вызвать метод моста и вернуть его `result` (уже раскодированный)."""
    data = _request(method, params, host=host, port=port, timeout=timeout)
    return from_wire(data.get("result"))


def probe(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT,
          timeout: float = PROBE_TIMEOUT) -> BridgeInfo:
    """Проверить мост (`bridge_status`). Никогда не бросает: нет моста — `available=False`."""
    started = time.monotonic()
    try:
        result = call("bridge_status", {}, host=host, port=port, timeout=timeout)
    except BridgeError as error:
        return BridgeInfo(available=False, host=host, port=port,
                          elapsed=time.monotonic() - started, error=str(error))
    except Exception as error:                          # pragma: no cover - defensive
        return BridgeInfo(available=False, host=host, port=port,
                          elapsed=time.monotonic() - started, error=str(error))
    elapsed = time.monotonic() - started
    if not isinstance(result, dict):
        return BridgeInfo(available=False, host=host, port=port, elapsed=elapsed,
                          error="неожиданный ответ bridge_status")
    if result.get("running", True) is False:
        return BridgeInfo(available=False, host=host, port=port, elapsed=elapsed,
                          error="мост в Max остановлен")
    max_version = result.get("maxVersion") or {}
    return BridgeInfo(
        available=True, host=host, port=port, elapsed=elapsed,
        version=str(max_version.get("year") or ""),
        internal=str(max_version.get("major") or ""),
        language=str(max_version.get("languageCode") or result.get("maxLanguage") or ""),
        scene=str(result.get("sceneName") or ""),
        scene_path=str(result.get("scenePath") or ""),
        objects=int(result.get("objectCount") or 0),
        selection=int(result.get("selectionCount") or 0),
        handlers=int(result.get("handlerCount") or 0),
    )


# --- Команды, которые нужны программе ----------------------------------------------------

def execute_maxscript(code: str, read_only: bool = True, *,
                      host: str = DEFAULT_HOST, port: int = DEFAULT_PORT,
                      timeout: float = DEFAULT_TIMEOUT) -> Dict[str, Any]:
    """Выполнить MAXScript в запущенном Max (по умолчанию — только чтение).

    Возвращает словарь моста: `success`, `result`/`resultText`, `output` (вывод
    `format`/`print`), `message`. `readOnly=True` — Max не сбрасывает кэш контекста.
    """
    params: Dict[str, Any] = {"code": str(code)}
    if read_only:
        params["readOnly"] = True
    result = call("execute_maxscript", params, host=host, port=port, timeout=timeout)
    return result if isinstance(result, dict) else {}


def maxscript_output(result: Any) -> str:
    """Текст вывода (`output`) из ответа `execute_maxscript`."""
    if isinstance(result, dict):
        return str(result.get("output") or "")
    return ""


def list_max_classes(keyword: str = "", limit: int = 100, *,
                     host: str = DEFAULT_HOST, port: int = DEFAULT_PORT,
                     timeout: float = DEFAULT_TIMEOUT) -> List[str]:
    """Классы, которые видит запущенный Max (`list_max_classes`, фильтр по подстроке).

    Это ответ Max на вопрос «какие плагины/скрипты у тебя загружены»: каждый плагин
    регистрирует свои классы (Geometry/Material/Modifier/…). Пустой список — классов
    с таким `keyword` в Max нет (или мост недоступен — тогда `BridgeError`).
    """
    params: Dict[str, Any] = {"limit": max(int(limit), 1)}
    if keyword:
        params["keyword"] = str(keyword)
    result = call("list_max_classes", params, host=host, port=port, timeout=timeout)
    if isinstance(result, dict):
        classes = result.get("classes") or []
    elif isinstance(result, list):
        classes = result
    else:
        classes = []
    return [str(item) for item in classes if str(item or "").strip()]


def does_class_exist(class_name: str, *, host: str = DEFAULT_HOST,
                     port: int = DEFAULT_PORT,
                     timeout: float = DEFAULT_TIMEOUT) -> bool:
    """Есть ли класс в запущенном Max (`does_class_exist`)."""
    result = call("does_class_exist", {"className": str(class_name)},
                  host=host, port=port, timeout=timeout)
    return bool(isinstance(result, dict) and result.get("exists"))


def list_scene_classes(*, host: str = DEFAULT_HOST, port: int = DEFAULT_PORT,
                       timeout: float = DEFAULT_TIMEOUT) -> List[Dict[str, Any]]:
    """Классы объектов открытой сцены: `[{"class": "Box", "count": 5}, …]`."""
    result = call("list_scene_classes", {}, host=host, port=port, timeout=timeout)
    if not isinstance(result, dict):
        return []
    return [item for item in (result.get("classes") or []) if isinstance(item, dict)]


def bridge_commands(*, host: str = DEFAULT_HOST, port: int = DEFAULT_PORT,
                    timeout: float = DEFAULT_TIMEOUT) -> List[str]:
    """Список команд, зарегистрированных в мосте (`bridge_capabilities`)."""
    result = call("bridge_capabilities", {}, host=host, port=port, timeout=timeout)
    if not isinstance(result, dict):
        return []
    return [str(item) for item in (result.get("commands") or [])]


# --- Макросы запущенного Max (§29, B34) ----------------------------------------------------
# MAXScript-интерфейс `macroScripts` в Max 2024 не определён (`unknown property`), а
# `macros.list()` печатает все макросы в Listener — и вывод `print`/`format` мост
# возвращает в поле `output` ответа `execute_maxscript`. Строка вывода (проверено
# 18.12.2026, Max 2024): 26000 "tyFlow" "tyFlow" "tyFlow" "C:\...\tyFlow-tyFlow.mcr" "(null)" 0
# (id, имя макроса, категория, …, файл-источник, …). Большой вывод мост обрезает
# (`...(truncated)` и недописанная последняя строка) — такие строки отбрасываются,
# а список помечается `truncated=True`: «не нашли» в обрезанном списке — не доказательство.
MACRO_LIST_CODE = "macros.list()"
MACRO_LIST_TIMEOUT = 25.0          # секунд: macros.list() на большой сборке Max небыстрый
_TRUNCATED_MARKER = "truncated"

# --- §31 (B35): полный список макросов — через файл, а не через `output` моста -------------
# `execute_maxscript` обрезает вывод жёстко на 32768 символах (`mcp_system.ms`:
# `if outText.count > 32768 do outText = (substring outText 1 32768) + "\n...(truncated)"`),
# а `macros.list()` на большой сборке Max печатает ~300 КБ (проверено 18.12.2026, Max 2024:
# 1946 макросов, 296 214 байт — против ~200 строк в обрезанном выводе).
# Поэтому список снимается в файл: MAXScript `openLog <файл> mode:"w" outputOnly:true`
# перенаправляет вывод Listener в наш файл, `macros.list()` пишет его целиком,
# `flushLog`/`closeLog` закрывают. Файл на этой же машине (мост — localhost), поэтому Python
# читает его напрямую, без лимита моста, и удаляет. Прежний путь (`output`) остаётся
# запасным: файл не открылся/не прочитался — берём обрезанный вывод, как в §29.
MACRO_DUMP_NAME = "sdm_macros_dump.txt"
MACRO_DUMP_CODE = (
    '( local p = (getDir #temp) + "\\\\' + MACRO_DUMP_NAME + '"\n'
    '  local ok = false\n'
    '  try ( deleteFile p ) catch()\n'
    '  try ( openLog p mode:"w" outputOnly:true; ok = true ) catch ( ok = false )\n'
    '  if ok then\n'
    '  (\n'
    '    try ( macros.list() ) catch()\n'
    '    try ( flushLog() ) catch()\n'
    '    try ( closeLog() ) catch()\n'
    '    try ( ok = doesFileExist p ) catch ( ok = false )\n'
    '  )\n'
    '  if ok then p else ""\n'
    ')'
)
_MACRO_LINE_RE = re.compile(
    r'^\s*(\d+)\s+"(.*?)"\s+"(.*?)"\s+"(.*?)"\s+"(.*?)"\s+"(.*?)"\s+(\d+)\s*$')


@dataclass(frozen=True)
class MacroInfo:
    """Один макрос из `macros.list()`: имя, категория и файл-источник."""

    name: str
    category: str = ""
    path: str = ""
    macro_id: int = 0


def _norm_path(text: Any) -> str:
    """Путь для сравнения: без лишних пробелов и слэшей, в нижнем регистре."""
    return str(text or "").strip().replace("/", "\\").lower()


@dataclass(frozen=True)
class MacroList:
    """Результат `macros.list()`: найденные макросы и признаки неполноты."""

    items: Tuple[MacroInfo, ...] = ()
    truncated: bool = False
    error: str = ""

    def names(self) -> List[str]:
        """Имена макросов (в нижнем регистре, без повторов)."""
        out: List[str] = []
        for macro in self.items:
            key = macro.name.lower()
            if key and key not in out:
                out.append(key)
        return out

    def find(self, paths: Sequence[Any] = (), names: Sequence[Any] = ()) -> Optional[MacroInfo]:
        """Найти макрос по файлу-источнику (точное совпадение пути), затем по имени."""
        wanted_paths = {_norm_path(path) for path in paths if str(path or "").strip()}
        if wanted_paths:
            for macro in self.items:
                if _norm_path(macro.path) in wanted_paths:
                    return macro
        wanted_names = {str(name or "").strip().lower() for name in names} - {""}
        if wanted_names:
            for macro in self.items:
                if macro.name.lower() in wanted_names:
                    return macro
        return None


def parse_macros(text: Any) -> MacroList:
    """Разобрать вывод `macros.list()` в `MacroList` (обрезанные строки отбрасываются)."""
    items: List[MacroInfo] = []
    seen = set()
    truncated = False
    for raw in str(text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        match = _MACRO_LINE_RE.match(line)
        if not match:
            # недочитанная строка (мост обрезал вывод) или служебная пометка моста
            if line[:1].isdigit() or _TRUNCATED_MARKER in line.lower():
                truncated = True
            continue
        macro_id, name, category, _extra, path, _tooltip, _flag = match.groups()
        key = (name.lower(), _norm_path(path))
        if key in seen:
            continue
        seen.add(key)
        items.append(MacroInfo(name=name, category=category, path=path,
                               macro_id=int(macro_id)))
    return MacroList(items=tuple(items), truncated=truncated)


def _dump_path_from_result(result: Any) -> str:
    """Путь файла-дампа из ответа `execute_maxscript` (`resultText`/`result`); пусто — нет."""
    if not isinstance(result, dict):
        return ""
    for key in ("resultText", "result"):
        text = str(result.get(key) or "").strip()
        if text and text.lower().endswith(".txt") and ("\\" in text or "/" in text):
            return text
    return ""


def _read_dump(path_text: str) -> Optional[str]:
    """Прочитать файл-дамп `macros.list()` (UTF-8, иначе ANSI) и удалить его. None — не вышло."""
    path = Path(path_text)
    try:
        raw = path.read_bytes()
    except OSError:
        return None
    finally:
        try:
            path.unlink()
        except OSError:
            pass
    for encoding in ("utf-8", _ANSI):
        try:
            return raw.decode(encoding)
        except (LookupError, UnicodeDecodeError):
            continue
    return raw.decode("utf-8", "replace")


def _list_macros_via_dump(*, host: str = DEFAULT_HOST, port: int = DEFAULT_PORT,
                          timeout: float = MACRO_LIST_TIMEOUT) -> Optional[MacroList]:
    """§31 (B35): полный список макросов через файл-дамп (`openLog` + `macros.list()`).

    `None` — файл не открылся/не прочитался/пуст: вызывающий возьмёт прежний путь
    (`output` ответа, с лимитом моста). Недоступный мост — исключение, как у `execute_maxscript`.
    """
    result = execute_maxscript(MACRO_DUMP_CODE, read_only=True,
                               host=host, port=port, timeout=timeout)
    if not isinstance(result, dict) or result.get("success") is False:
        return None
    path_text = _dump_path_from_result(result)
    if not path_text:
        return None
    text = _read_dump(path_text)
    if not text:
        return None
    macros = parse_macros(text)
    if not macros.items:
        return None
    return macros


def list_macros(*, host: str = DEFAULT_HOST, port: int = DEFAULT_PORT,
                timeout: float = MACRO_LIST_TIMEOUT) -> MacroList:
    """Список макросов запущенного Max (`macros.list()` через `execute_maxscript`).

    §31 (B35): сначала — **полный** список через файл-дамп (лимит моста 32 КБ не участвует);
    не вышло — прежний путь по `output` ответа (список может быть обрезан, `truncated=True`).
    Ошибка MAXScript (`success=False`) → пустой `MacroList` с текстом в `error`;
    недоступный мост → `BridgeUnavailable`/`BridgeError` (как у остальных команд).
    """
    dumped = _list_macros_via_dump(host=host, port=port, timeout=timeout)
    if dumped is not None:
        return dumped
    result = execute_maxscript(MACRO_LIST_CODE, read_only=True,
                               host=host, port=port, timeout=timeout)
    if isinstance(result, dict) and result.get("success") is False:
        message = str(result.get("message") or "")
        return MacroList(error=message or "macros.list() не выполнился")
    return parse_macros(maxscript_output(result))


