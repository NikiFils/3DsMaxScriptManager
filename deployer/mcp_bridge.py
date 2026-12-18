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
* `does_class_exist`, `list_scene_classes` — проверка класса и классы сцены.

Ничего не бросается наружу без нужды: `probe()` не бросает никогда (недоступный мост —
это `BridgeInfo(available=False)`), `call()` бросает `BridgeError`/`BridgeUnavailable`.
"""
from __future__ import annotations

import json
import platform
import socket
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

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

