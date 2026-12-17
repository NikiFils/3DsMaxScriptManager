# -*- coding: utf-8 -*-
"""launcher.pyw — лаунчер «3ds Max Script Manager» (§18, B31, tkinter).

Первая строка — `# -*- coding: utf-8 -*-`, без Unix-shebang: Windows-лаунчер
читает shebang и уходит на Store-alias python3.exe, который падает.

Что делает
----------
Отдельная маленькая программа (только стандартная библиотека + tkinter):
PySide6 ей не нужен — она сама проверяет, есть ли он.

  * проверяет версию Python: нужна 3.15 или новее (`py -3` → текущий → `python`
    из PATH; берётся первый подходящий);
  * читает `requirements.txt` (строки вида `Имя>=версия`, `#` — комментарий);
  * показывает таблицу «Пакет / Требуется / Есть / Состояние» — чего не хватает;
  * «Установить недостающее» — `pip install --user --upgrade` только недостающих
    пакетов, вывод — в журнал окна и в файл лога;
  * «Проверить снова» — перепроверка; «Запустить» — `3Ds_Max_Script_Manager.exe`
    рядом с лаунчером (если собран), иначе `main.pyw` через найденный Python
    3.15+; права администратора лаунчер не просит — программа сама вызывает UAC;
  * «О программе» и «Справка» (F1) — название, версия и автор из `app_meta.py`.

Пути — от самой программы (`__file__` в исходниках, папка `.exe` в сборке),
диск не зашит: на другом компьютере работает так же.

Режимы командной строки (проверка из консоли, без окна):
    launcher.pyw --check      состояние Python и зависимостей, код 0/1
    launcher.pyw --install    установить недостающее без окна
    launcher.pyw --version    версия программы (из app_meta.py)
    launcher.pyw --help       эта справка

Лог: `%LOCALAPPDATA%\\AutoDeploy\\logs\\launcher.log` (каталог данных
переопределяется переменной окружения `3DSM_DATA_DIR`).
"""
import datetime
import importlib
import importlib.util
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
from dataclasses import dataclass
from importlib import metadata as importlib_metadata
from pathlib import Path
from typing import Callable, List, Optional, Sequence, Tuple


# ------------------------------------------------------------------ пути ----
def base_dir() -> Path:
    """Папка лаунчера: в собранном `.exe` (PyInstaller) — папка `.exe`, иначе — папка файла."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


BASE = base_dir()


def search_dirs() -> List[Path]:
    """Где искать файлы проекта: папка лаунчера, затем её родитель.

    Собранный `OUT\\3DSM_Launcher.exe` лежит в `OUT\\`, а `main.pyw`,
    `requirements.txt`, `app_meta.py` — в корне проекта (родительская папка).
    """
    dirs: List[Path] = []
    for directory in (BASE, BASE.parent):
        if directory not in dirs:
            dirs.append(directory)
    return dirs


def find_file(name: str) -> Optional[Path]:
    """Первое найденное совпадение по папкам поиска; None — файла нет."""
    for directory in search_dirs():
        try:
            path = directory / name
        except Exception:
            continue
        if path.is_file():
            return path
    return None


# ------------------------------------------------------- метаданные (§18) ----
def _import_app_meta():
    """Модуль `app_meta` — единый источник названия, версии и автора.

    Обычный `import` (PyInstaller кладёт `app_meta.py` в сборку — импорт
    статический и находится разбором кода); если лаунчер запущен из `OUT\\`,
    а `app_meta.py` остался в корне — запасной импорт по пути. Файла нет —
    None (тогда в окнах стоит TODO, это пишется в отчёт).
    """
    try:
        import app_meta
        return app_meta
    except Exception:
        pass
    path = find_file("app_meta.py")
    if path is None:
        return None
    try:
        spec = importlib.util.spec_from_file_location("app_meta", str(path))
        if spec is None or spec.loader is None:
            return None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    except Exception:
        return None


_APP_META = _import_app_meta()
APP_TITLE = getattr(_APP_META, "APP_TITLE", "TODO: APP_TITLE (app_meta.py не найден)")
APP_NAME = getattr(_APP_META, "APP_NAME", "TODO")
APP_AUTHOR = getattr(_APP_META, "APP_AUTHOR", "TODO")
APP_VERSION = getattr(_APP_META, "APP_VERSION", "TODO")
LAUNCHER_TITLE = f"{APP_TITLE} Launcher"

# --- имена файлов проекта (§16–§18; версия — только в app_meta.py) ---
APP_SCRIPT_NAME = "main.pyw"                  # точка входа проекта (корень)
APP_EXE_NAME = "3Ds_Max_Script_Manager.exe"   # собранная программа (OUT\\ рядом с лаунчером)
REQUIREMENTS_NAME = "requirements.txt"        # список зависимостей проекта
ICON_DIR = Path("GitHub") / "icon"            # §20 A06: иконка только в GitHub\icon\
ICON_NAME = "icon.ico"                        # иконка окна (PNG→ICO, §18)
ICON_PNG_NAME = "Иконка менеджера скриптов 3ds Max.png"   # исходный PNG (не удаляется)
MIN_PYTHON = (3, 15)                          # §18: программа работает на Python 3.15+
MIN_PYTHON_TEXT = "3.15"
DATA_DIR_ENV = "3DSM_DATA_DIR"                # как у программы (deployer\\log_manager.py)
DATA_DIR_NAME = "AutoDeploy"
LOGS_SUBDIR = "logs"
LOG_NAME = "launcher.log"

# Клавиши окна (см. справку)
HELP_KEY = "<F1>"
CLOSE_KEY = "<Escape>"

# Имена таблицы: «что нужно / что есть / чего не хватает»
COLUMNS = (
    ("package", "Пакет", 170),
    ("required", "Требуется", 140),
    ("have", "Есть", 130),
    ("state", "Состояние", 280),
)


# ------------------------------------------------------------------- лог ----
def data_dir() -> Path:
    """Каталог данных (как у программы): `3DSM_DATA_DIR` или `%LOCALAPPDATA%\\AutoDeploy`."""
    override = os.environ.get(DATA_DIR_ENV)
    if override:
        return Path(override)
    local = os.environ.get("LOCALAPPDATA")
    base = Path(local) if local else Path.home() / "AppData" / "Local"
    return base / DATA_DIR_NAME


def log_path() -> Path:
    """Файл лога лаунчера: `<каталог данных>\\logs\\launcher.log`."""
    return data_dir() / LOGS_SUBDIR / LOG_NAME


def log_line(text: str) -> None:
    """Дописать строку в лог (с датой). Ошибки записи не роняют лаунчер."""
    try:
        path = log_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(f"[{datetime.datetime.now():%Y-%m-%d %H:%M:%S}] {text}\n")
    except OSError:
        pass


def say(text: str) -> None:
    """Вывести в консоль (если она есть) и в лог."""
    try:
        print(text)
    except Exception:
        pass
    log_line(text)


# -------------------------------------------- зависимости (requirements) ----
@dataclass(frozen=True)
class Requirement:
    """Строка `requirements.txt`: `PySide6>=6.6` → name=`PySide6`, spec=`>=6.6`."""
    name: str
    requirement: str      # строка целиком (без комментария) — её и передаём в pip
    spec: str             # `>=6.6` или ''
    import_name: str      # как проверять наличие модуля: `PySide6`


# pip-имя → имя модуля для import (у большинства совпадает)
PIP_TO_IMPORT = {
    "pyside6": "PySide6",
    "pillow": "PIL",
    "psutil": "psutil",
}

_NAME_RE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)")
_SPEC_RE = re.compile(r"(>=|<=|==|!=|~=|>|<)\s*([0-9][0-9A-Za-z.*]*)")


def import_name_for(pip_name: str) -> str:
    """Имя модуля для `import` по pip-имени (`PySide6` → `PySide6`, `pillow` → `PIL`)."""
    key = pip_name.strip().lower()
    if key in PIP_TO_IMPORT:
        return PIP_TO_IMPORT[key]
    return re.sub(r"[-.]+", "_", pip_name.strip())


def parse_requirements(text: str) -> List[Requirement]:
    """Разобрать содержимое `requirements.txt`.

    Берутся строки вида `Имя>=версия` (также `==`, `<`, `>`, `~=` и без версии);
    `#` — комментарий, строки-ключи (`-r`, `--index-url`, `-e`) пропускаются.
    """
    out: List[Requirement] = []
    for raw in (text or "").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        match = _NAME_RE.match(line)
        if not match:
            continue
        name = match.group(1)
        rest = line[match.end():].strip()
        if rest.startswith("["):              # extras: Имя[extra]>=1.0
            close = rest.find("]")
            if close != -1:
                rest = rest[close + 1:].strip()
        out.append(Requirement(name=name, requirement=line, spec=rest,
                               import_name=import_name_for(name)))
    return out


def read_requirements(path: Optional[Path] = None) -> Tuple[List[Requirement], Optional[Path]]:
    """Зависимости из `requirements.txt` (папка лаунчера → родитель) и путь к файлу."""
    file_path = Path(path) if path is not None else find_file(REQUIREMENTS_NAME)
    if file_path is None or not file_path.is_file():
        return [], None
    try:
        text = file_path.read_text(encoding="utf-8", errors="replace")
    except OSError as error:
        log_line(f"не удалось прочитать {file_path}: {error}")
        return [], file_path
    return parse_requirements(text), file_path


def version_tuple(text: str) -> Tuple[int, ...]:
    """`6.12.1` → (6, 12, 1); нечисловые хвосты отбрасываются."""
    return tuple(int(chunk) for chunk in re.findall(r"\d+", str(text or ""))[:4])


def _compare(left: Tuple[int, ...], right: Tuple[int, ...]) -> int:
    """-1 / 0 / 1 с выравниванием по нулям: (6, 12) == (6, 12, 0)."""
    size = max(len(left), len(right))
    a = tuple(left) + (0,) * (size - len(left))
    b = tuple(right) + (0,) * (size - len(right))
    return (a > b) - (a < b)


def spec_satisfied(version: str, spec: str) -> bool:
    """Удовлетворяет ли версия ограничениям `spec` (`>=6.6`, `<7`, `==1.0`, `~=1.2`).

    Пустой `spec` — подходит любая установленная версия. Версия не определена
    ('') — не подходит: «есть, но какая — неизвестно» честнее считать «ниже».
    """
    if not spec.strip():
        return bool(version_tuple(version))
    have = version_tuple(version)
    if not have:
        return False
    for op, wanted_text in _SPEC_RE.findall(spec):
        wanted = version_tuple(wanted_text)
        if not wanted:
            continue
        diff = _compare(have, wanted)
        if op == ">=" and diff < 0:
            return False
        if op == ">" and diff <= 0:
            return False
        if op == "<=" and diff > 0:
            return False
        if op == "<" and diff >= 0:
            return False
        if op == "==" and diff != 0:
            return False
        if op == "!=" and diff == 0:
            return False
        if op == "~=":
            # PEP 440: `~=1.2` → >=1.2 и ==1.* (совместимость до последнего компонента)
            prefix = wanted[:-1] if len(wanted) >= 2 else wanted[:1]
            if diff < 0 or tuple(have[:len(prefix)]) != tuple(prefix):
                return False
    return True


def module_present(name: str) -> bool:
    """True, если модуль доступен текущему интерпретатору."""
    try:
        return importlib.util.find_spec(name) is not None
    except Exception:
        return False


def installed_version(pip_name: str) -> str:
    """Версия установленного пакета ('' — узнать не удалось)."""
    try:
        return importlib_metadata.version(pip_name)
    except Exception:
        return ""


# §19: в собранном `.exe` (PyInstaller) у лаунчера свой встроенный интерпретатор
# без site-packages пользователя — `find_spec`/`importlib.metadata` там не видят
# PySide6/psutil, хотя в найденном `py -3` они стоят. Поэтому пакеты проверяются
# в НАЙДЕННОМ интерпретаторе (`py -3`, `python` из PATH) отдельным пробным запуском.
PROBE_PACKAGES_CODE = (
    "import importlib.util, json, sys\n"
    "from importlib import metadata\n"
    "out = {}\n"
    "for item in sys.argv[1:]:\n"
    "    mod, pip = item.split('=', 1)\n"
    "    try:\n"
    "        present = importlib.util.find_spec(mod) is not None\n"
    "    except Exception:\n"
    "        present = False\n"
    "    version = ''\n"
    "    if present:\n"
    "        try:\n"
    "            version = metadata.version(pip)\n"
    "        except Exception:\n"
    "            version = ''\n"
    "    out[pip] = [present, version]\n"
    "print(json.dumps(out))\n"
)


def query_python_packages(python_info: Optional["PythonInfo"],
                          requirements: Sequence[Requirement],
                          timeout: int = 60) -> Optional[dict]:
    """Спросить у найденного Python, какие пакеты из requirements стоят.

    Возвращает {pip-имя: (есть, версия)}; None — интерпретатор не опрошен
    (нет команды, ошибка запуска, нечитаемый ответ) — тогда проверка идёт
    по текущему интерпретатору, как раньше.
    """
    if python_info is None or not python_info.command:
        return None
    args = [f"{item.import_name}={item.name}" for item in requirements]
    try:
        result = subprocess.run([*python_info.command, "-c", PROBE_PACKAGES_CODE, *args],
                                capture_output=True, text=True, timeout=timeout,
                                stdin=subprocess.DEVNULL,
                                creationflags=_no_window_flag())
    except Exception:
        return None
    if result.returncode != 0:
        return None
    lines = (result.stdout or "").strip().splitlines()
    if not lines:
        return None
    try:
        data = json.loads(lines[-1])
    except Exception:
        return None
    packages: dict = {}
    for name, value in data.items():
        present = bool(value[0]) if isinstance(value, list) and value else False
        version = str(value[1] or "") if isinstance(value, list) and len(value) > 1 else ""
        packages[name] = (present, version)
    return packages


def collect_for_python(requirements: Sequence[Requirement],
                       python_info: Optional["PythonInfo"]) -> List["PackageState"]:
    """`collect()` для найденного Python: пакеты проверяются в нём (§19)."""
    packages = query_python_packages(python_info, requirements)
    if packages is None:
        return collect(requirements)
    by_import = {item.import_name: item.name for item in requirements}

    def present(import_name: str) -> bool:
        entry = packages.get(by_import.get(import_name, import_name))
        return bool(entry and entry[0])

    def version_of(pip_name: str) -> str:
        entry = packages.get(pip_name)
        return entry[1] if entry else ""

    return collect(requirements, present=present, version_of=version_of)


@dataclass
class PackageState:
    """Строка таблицы: что нужно / что есть / чего не хватает."""
    requirement: Requirement
    installed: bool
    version: str
    ok: bool
    state: str            # «есть» / «нет» / «версия ниже требуемой»


def collect(requirements: Sequence[Requirement],
            present: Optional[Callable[[str], bool]] = None,
            version_of: Optional[Callable[[str], str]] = None) -> List[PackageState]:
    """Состояние каждой зависимости из `requirements.txt` (ничего не ставит)."""
    present = present or module_present
    version_of = version_of or installed_version
    states: List[PackageState] = []
    for requirement in requirements:
        is_present = bool(present(requirement.import_name))
        version = version_of(requirement.name) if is_present else ""
        if not is_present:
            states.append(PackageState(requirement, False, "", False, "нет"))
            continue
        if spec_satisfied(version, requirement.spec):
            states.append(PackageState(requirement, True, version, True, "есть"))
        else:
            need = requirement.spec or "версия не определена"
            states.append(PackageState(requirement, True, version, False,
                                       f"версия ниже требуемой ({need})"))
    return states


def missing_requirements(states: Sequence[PackageState]) -> List[Requirement]:
    """Что надо поставить или обновить: нет модуля или версия ниже требуемой."""
    return [state.requirement for state in states if not state.ok]


# ------------------------------------------------ проверка версии Python ----
@dataclass(frozen=True)
class PythonInfo:
    """Найденный интерпретатор: версия, команда запуска и путь к python.exe."""
    version: Tuple[int, ...]
    command: Tuple[str, ...]      # ('py', '-3') или ('C:\\...\\python.exe',)
    executable: str               # путь к python.exe (для сообщений), '' — не определён

    @property
    def version_text(self) -> str:
        return ".".join(str(part) for part in self.version[:3]) or "?"

    @property
    def ok(self) -> bool:
        return tuple(self.version[:2]) >= MIN_PYTHON


PROBE_CODE = ("import sys; print('%d.%d.%d' % sys.version_info[:3]); "
              "print(sys.executable)")


def _no_window_flag() -> int:
    """CREATE_NO_WINDOW для подпроцессов на Windows (иначе мелькает чёрное окно)."""
    return getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0


def probe_python(command: Sequence[str], timeout: int = 30) -> Optional[PythonInfo]:
    """Спросить у интерпретатора версию и путь; None — команда не отвечает."""
    cmd = list(command)
    try:
        result = subprocess.run([*cmd, "-c", PROBE_CODE], capture_output=True, text=True,
                                timeout=timeout, stdin=subprocess.DEVNULL,
                                creationflags=_no_window_flag())
    except Exception:
        return None
    if result.returncode != 0:
        return None
    lines = [line.strip().strip('"') for line in (result.stdout or "").splitlines()
             if line.strip()]
    if not lines:
        return None
    version = version_tuple(lines[0])
    if not version:
        return None
    executable = lines[1] if len(lines) > 1 else ""
    return PythonInfo(version=version, command=tuple(cmd), executable=executable)


def python_candidates() -> List[Tuple[str, ...]]:
    """Кого спросить о версии: сначала `py -3` (канон проекта), потом текущий, потом `python` из PATH."""
    candidates: List[Tuple[str, ...]] = []
    if os.name == "nt" and shutil.which("py"):
        candidates.append(("py", "-3"))
    if not getattr(sys, "frozen", False) and sys.executable:
        candidates.append((sys.executable,))
    python = shutil.which("python")
    if python:
        candidates.append((python,))
    return candidates


def detect_pythons() -> List[PythonInfo]:
    """Все ответившие интерпретаторы из `python_candidates()` (без повторов)."""
    found: List[PythonInfo] = []
    seen = set()
    for command in python_candidates():
        info = probe_python(command)
        if info is None:
            continue
        key = (info.version, (info.executable or "").lower())
        if key in seen:
            continue
        seen.add(key)
        found.append(info)
    return found


def choose_python(found: Sequence[PythonInfo]) -> Optional[PythonInfo]:
    """Первый подходящий (>= MIN_PYTHON); None — подходящего нет."""
    for info in found:
        if info.ok:
            return info
    return None


def python_problem(found: Sequence[PythonInfo]) -> Optional[str]:
    """§18: понятное сообщение, если Python 3.15+ не найден (None — всё хорошо)."""
    if choose_python(found):
        return None
    if not found:
        return (f"Python {MIN_PYTHON_TEXT}+ не найден: ни `py -3`, ни `python` из PATH "
                f"не отвечают. Установите Python {MIN_PYTHON_TEXT} или новее с python.org.")
    seen = "; ".join(f"{' '.join(info.command)} → Python {info.version_text}" for info in found)
    return (f"Требуется Python {MIN_PYTHON_TEXT} или новее. Найдено: {seen}. "
            f"Установите Python {MIN_PYTHON_TEXT}+ с python.org и нажмите «Проверить снова».")


def python_executable_for_running(info: Optional[PythonInfo]) -> str:
    """Чем запускать `main.pyw`: по возможности `pythonw.exe` рядом (без окна консоли)."""
    if info is None:
        return ""
    if info.executable:
        candidate = Path(info.executable)
        windowed = candidate.with_name("pythonw.exe")
        if windowed.is_file():
            return str(windowed)
        return str(candidate)
    return info.command[0] if info.command else ""


# ------------------------------------------------------------ pip install ----
PIP_MISSING_HINT = 'pip не сработал (код {code}). Если pip не установлен: "{python}" -m ensurepip --upgrade'


def pip_command(info: PythonInfo, requirements: Sequence[Requirement]) -> List[str]:
    """Команда установки: `<python> -m pip install --user --upgrade <только недостающие>`."""
    return [*info.command, "-m", "pip", "install", "--user", "--upgrade",
            "--no-input", *[item.requirement for item in requirements]]


def run_pip(info: PythonInfo, requirements: Sequence[Requirement],
            on_line: Optional[Callable[[str], None]] = None) -> Tuple[bool, int]:
    """Установить недостающие пакеты через pip. Возвращает (успех, код возврата).

    Ничего не бросает: нет pip / нет сети / отказ — это `(False, код)` и
    понятная строка в журнал, лаунчер продолжает работать.
    """
    def emit(text: str) -> None:
        log_line("  " + text)
        if on_line:
            try:
                on_line(text)
            except Exception:
                pass

    if not requirements:
        return True, 0
    cmd = pip_command(info, requirements)
    log_line("=== " + " ".join(f'"{part}"' if " " in part else part for part in cmd) + " ===")
    try:
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   stdin=subprocess.DEVNULL, text=True, encoding="utf-8",
                                   errors="replace", bufsize=1, creationflags=_no_window_flag())
    except Exception as error:
        emit(f"не удалось запустить pip: {error}")
        return False, -1
    try:
        for line in process.stdout:
            line = line.rstrip()
            if line:
                emit(line)
    except Exception as error:
        emit(f"ошибка чтения вывода pip: {error}")
    try:
        process.wait(timeout=1800)
    except Exception:
        try:
            process.kill()
        except Exception:
            pass
    importlib.invalidate_caches()
    code = process.returncode
    ok = code == 0
    log_line(f"[{'OK' if ok else 'FAIL'}] pip, код {code}")
    if not ok:
        emit(PIP_MISSING_HINT.format(code=code, python=info.executable or info.command[0]))
    return ok, code


# --------------------------------------------------------------- запуск ----
def app_exe_path() -> Optional[Path]:
    """Собранная программа `3Ds_Max_Script_Manager.exe`: папка лаунчера → `OUT\\` → родитель."""
    candidates = (BASE / APP_EXE_NAME,
                  BASE / "OUT" / APP_EXE_NAME,
                  BASE.parent / APP_EXE_NAME,
                  BASE.parent / "OUT" / APP_EXE_NAME)
    for path in candidates:
        if path.is_file():
            return path
    return None


def app_source_path() -> Optional[Path]:
    """Исходник `main.pyw`: папка лаунчера → родитель."""
    return find_file(APP_SCRIPT_NAME)


def launch_plan(python_info: Optional[PythonInfo] = None) -> Tuple[Optional[Tuple[str, ...]], str]:
    """Что и как запускать: (команда, описание) или (None, причина отказа).

    Сначала `3Ds_Max_Script_Manager.exe` в папке лаунчера (сборка: Python и
    установленные пакеты не нужны), иначе `main.pyw` через найденный Python
    3.15+, иначе `3Ds_Max_Script_Manager.exe` из `OUT\\`/родителя. Права
    администратора лаунчер не запрашивает — их просит сама программа.
    """
    local_exe = BASE / APP_EXE_NAME
    if local_exe.is_file():
        return (str(local_exe),), f"собранная программа: {local_exe}"
    source = app_source_path()
    if source is not None:
        if python_info is None:
            return None, (f"нужен Python {MIN_PYTHON_TEXT}+ для запуска {source.name} — "
                          f"подходящий интерпретатор не найден")
        exe = python_executable_for_running(python_info)
        if not exe:
            return None, f"не удалось определить python для запуска {source.name}"
        return (exe, str(source)), f"{source.name} через {exe}"
    other_exe = app_exe_path()
    if other_exe is not None:
        return (str(other_exe),), f"собранная программа: {other_exe}"
    return None, (f"не найден ни {APP_EXE_NAME} рядом с лаунчером, ни {APP_SCRIPT_NAME} "
                  f"в {BASE} и в родительской папке")


def launch_app(python_info: Optional[PythonInfo] = None) -> Tuple[bool, str]:
    """Запустить программу: (успех, сообщение). Ошибка не роняет лаунчер."""
    command, description = launch_plan(python_info)
    if command is None:
        log_line("запуск не выполнен: " + description)
        return False, description
    try:
        subprocess.Popen(list(command), cwd=str(BASE), close_fds=False)
    except Exception as error:
        log_line(f"не удалось запустить ({description}): {error}")
        return False, f"не удалось запустить ({description}): {error}"
    log_line("запуск: " + " ".join(command))
    return True, description


# -------------------------------------------------------- значок окна ----
def window_icon_files() -> Tuple[Optional[Path], Optional[Path]]:
    """(`GitHub\\icon\\icon.ico`, исходный PNG) — что есть рядом (папка лаунчера → родитель).

    §20 A06: иконка берётся только из `GitHub\\icon\\` (в корне `icon.ico` нет).
    """
    ico: Optional[Path] = None
    png: Optional[Path] = None
    for directory in search_dirs():
        if ico is None:
            candidate = directory / ICON_DIR / ICON_NAME
            if candidate.is_file():
                ico = candidate
        if png is None:
            candidate = directory / ICON_DIR / ICON_PNG_NAME
            if candidate.is_file():
                png = candidate
    return ico, png


def apply_window_icon(root) -> Optional[str]:
    """Значок окна: `GitHub\\icon\\icon.ico` (tkinter читает .ico сам, Pillow не нужен), иначе PNG.

    Ошибка значка не должна мешать работе — возвращается путь или None.
    """
    ico, png = window_icon_files()
    try:
        import tkinter as tk
    except Exception:
        return None
    if ico is not None:
        try:
            root.iconbitmap(default=str(ico))
            return str(ico)
        except Exception:
            pass
    if png is not None:
        try:
            image = tk.PhotoImage(file=str(png))
            root.iconphoto(True, image)
            root._icon_image = image      # ссылка: иначе картинку соберёт сборщик мусора
            return str(png)
        except Exception:
            pass
    return None


# ------------------------------------- окна «О программе» и «Справка» (§18) ----
def about_text() -> str:
    """Текст окна «О программе» лаунчера: название, версия и автор — из app_meta.py."""
    return "\n".join([
        APP_TITLE,
        "",
        f"Версия: {APP_VERSION}",
        f"Автор: {APP_AUTHOR}",
        f"Код программы: {APP_NAME}",
        "",
        f"«{LAUNCHER_TITLE}» — проверка окружения и установка зависимостей.",
        f"Проверяет Python {MIN_PYTHON_TEXT}+ и пакеты из {REQUIREMENTS_NAME},",
        "ставит недостающее через pip и запускает программу.",
    ])


def help_text() -> str:
    """Текст окна «Справка» лаунчера: что делает, по шагам, клавиши, где лог."""
    return "\n".join([
        f"{LAUNCHER_TITLE} — справка",
        "",
        f"Что делает: проверяет версию Python (нужен {MIN_PYTHON_TEXT}+) и зависимости",
        f"из {REQUIREMENTS_NAME} (PySide6, psutil и др.), показывает, чего не хватает,",
        "устанавливает недостающее и запускает программу.",
        "",
        "По шагам:",
        "1. Таблица «Пакет / Требуется / Есть / Состояние»: первая строка — Python,",
        f"   дальше — пакеты из {REQUIREMENTS_NAME}.",
        "2. «Проверить снова» — перепроверить Python и пакеты.",
        "3. «Установить недостающее» — pip install --user --upgrade только недостающих;",
        "   вывод — в журнал окна и в файл лога; окно не закрывается.",
        f"4. «Запустить {APP_TITLE}» — {APP_EXE_NAME} рядом с лаунчером (если собран),",
        f"   иначе {APP_SCRIPT_NAME} через найденный Python {MIN_PYTHON_TEXT}+.",
        f"   Кнопка недоступна, пока не найден Python {MIN_PYTHON_TEXT}+ и не установлены все пакеты;",
        "   подсказка под кнопкой показывает, чего не хватает.",
        "   Права администратора лаунчер не просит — программа сама запросит UAC.",
        "",
        "Окно лаунчера:",
        f"  • заголовок — «{LAUNCHER_TITLE}» (без версии; версия — в «О программе»);",
        "  • «О программе» и «Справка» — кнопки наверху справа.",
        "",
        "Горячие клавиши:",
        "  F1 — эта справка.",
        "  Esc — закрыть окно справки или «О программе».",
        "",
        "Где лежит:",
        "  • лог лаунчера: %LOCALAPPDATA%\\AutoDeploy\\logs\\launcher.log",
        "    (каталог данных переопределяется переменной 3DSM_DATA_DIR);",
        f"  • зависимости: {REQUIREMENTS_NAME} рядом с лаунчером или в родительской папке;",
        "  • режимы консоли: --check, --install, --version, --help.",
        "",
        f"Версия программы: {APP_VERSION}",
    ])


# ------------------------------------------------------------------ GUI ----
class LauncherWindow:
    """Окно лаунчера: таблица зависимостей, журнал, кнопки (§18)."""

    def __init__(self):
        import tkinter as tk
        from tkinter import messagebox, scrolledtext, ttk

        self.tk = tk
        self.ttk = ttk
        self.messagebox = messagebox
        self.scrolledtext = scrolledtext

        self.root = tk.Tk()
        self.root.title(LAUNCHER_TITLE)
        self.root.geometry("920x700")
        self.root.minsize(780, 540)

        self.q: "queue.Queue" = queue.Queue()
        self.worker: Optional[threading.Thread] = None
        self.busy = False
        self.pythons: List[PythonInfo] = []
        self.python: Optional[PythonInfo] = None
        self.requirements: List[Requirement] = []
        self.requirements_path: Optional[Path] = None
        self.states: List[PackageState] = []
        self.dialogs: List = []
        self.icon = apply_window_icon(self.root)

        pad = 10
        top = ttk.Frame(self.root, padding=(pad, pad, pad, 0))
        top.pack(fill="x")
        # §24 B01/B03: название без версии (версия — в «О программе»);
        # «О программе» и «Справка» — наверху справа, как в главной программе
        header = ttk.Frame(top)
        header.pack(fill="x")
        ttk.Label(header, text=LAUNCHER_TITLE,
                  font=("Segoe UI", 14, "bold")).pack(side="left", anchor="w")
        self.b_help = ttk.Button(header, text="Справка", command=self.show_help)
        self.b_about = ttk.Button(header, text="О программе", command=self.show_about)
        self.b_help.pack(side="right", padx=(6, 0))
        self.b_about.pack(side="right")
        self.info_label = ttk.Label(top, text="", foreground="#555", wraplength=880,
                                    justify="left")
        self.info_label.pack(anchor="w", pady=(3, 0))
        self.python_label = ttk.Label(top, text="", foreground="#333", wraplength=880,
                                      justify="left")
        self.python_label.pack(anchor="w", pady=(2, 0))

        mid = ttk.Frame(self.root, padding=(pad, pad, pad, 0))
        mid.pack(fill="both", expand=False)
        self.tree = ttk.Treeview(mid, columns=[key for key, _title, _width in COLUMNS],
                                 show="headings", height=8)
        for key, title, width in COLUMNS:
            self.tree.heading(key, text=title)
            self.tree.column(key, width=width, anchor="w",
                             stretch=(key in ("required", "state")))
        vsb = ttk.Scrollbar(mid, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.tree.tag_configure("ok", foreground="#15803d")
        self.tree.tag_configure("miss", foreground="#b91c1c")

        bar = ttk.Frame(self.root, padding=(pad, pad, pad, 0))
        bar.pack(fill="x")
        self.b_check = ttk.Button(bar, text="Проверить снова", command=self.refresh)
        self.b_install = ttk.Button(bar, text="Установить недостающее",
                                    command=self.start_install)
        # §24 B02: информативная кнопка «Запустить …»; disabled, пока нет Python/пакетов
        self.b_run = ttk.Button(bar, text=f"Запустить {APP_TITLE}", command=self.run_app)
        self.b_check.pack(side="left", padx=(0, 6))
        self.b_install.pack(side="left", padx=(0, 6))
        self.b_run.pack(side="right")
        # §24 B02: подсказка под кнопкой — доступна или почему недоступна
        self.run_hint = ttk.Label(self.root, text="", foreground="#777",
                                  wraplength=880, justify="left")
        self.run_hint.pack(fill="x", padx=pad, pady=(2, 0))

        low = ttk.Frame(self.root, padding=(pad, pad, pad, 0))
        low.pack(fill="both", expand=True)
        ttk.Label(low, text="Журнал:").pack(anchor="w")
        self.log = scrolledtext.ScrolledText(low, height=12, wrap="word",
                                             font=("Consolas", 9), state="disabled")
        self.log.pack(fill="both", expand=True, pady=(2, 0))
        self.status = tk.StringVar(value="")
        ttk.Label(self.root, textvariable=self.status,
                  padding=(pad, 4, pad, pad)).pack(fill="x")

        # Горячие клавиши: F1 — справка, Esc — закрыть окно справки/«О программе»
        self.root.bind(HELP_KEY, lambda _event: self.show_help())
        self.root.bind(CLOSE_KEY, lambda _event: self.close_dialogs())

    # ---- вспомогательное ----
    def write_log(self, text: str) -> None:
        """Добавить строку в журнал окна (только из главного потока)."""
        try:
            self.log.configure(state="normal")
            self.log.insert("end", text + "\n")
            self.log.see("end")
            self.log.configure(state="disabled")
        except Exception:
            pass

    def log_text(self) -> str:
        """Весь журнал окна одной строкой (для проверок)."""
        try:
            return self.log.get("1.0", "end")
        except Exception:
            return ""

    def set_status(self, text: str) -> None:
        try:
            self.status.set(text)
        except Exception:
            pass

    def set_busy(self, busy: bool) -> None:
        """Заблокировать кнопки, пока идёт установка («Запустить» — по готовности, refresh)."""
        self.busy = busy
        for button in (self.b_check, self.b_install):
            try:
                button.configure(state="disabled" if busy else "normal")
            except Exception:
                pass
        try:
            if busy:
                self.b_run.configure(state="disabled")
        except Exception:
            pass

    def run_ready(self) -> bool:
        """§24 B02: запускать можно — найден Python 3.15+ и все пакеты из requirements.txt."""
        if self.python is None:
            return False
        return not missing_requirements(self.states)

    def set_run_hint(self, ready: bool, missing: Sequence[Requirement]) -> None:
        """§24 B02: подсказка под кнопкой «Запустить …» — доступна или почему нет."""
        if ready:
            text = f"Кнопка «Запустить {APP_TITLE}» доступна: Python и все пакеты на месте."
        elif self.python is None:
            text = (f"Кнопка «Запустить {APP_TITLE}» недоступна: нужен Python "
                    f"{MIN_PYTHON_TEXT}+ — нажмите «Проверить снова».")
        else:
            names = ", ".join(item.name for item in missing)
            text = (f"Кнопка «Запустить {APP_TITLE}» недоступна: не установлены пакеты "
                    f"({names}) — нажмите «Установить недостающее».")
        try:
            self.run_hint.configure(text=text)
        except Exception:
            pass

    # ---- окна «О программе» / «Справка» ----
    def show_text_dialog(self, title: str, text: str):
        """Окно с текстом и кнопкой «Закрыть» (Toplevel, работу не блокирует)."""
        dialog = self.tk.Toplevel(self.root)
        dialog.title(title)
        dialog.geometry("720x560")
        dialog.transient(self.root)
        frame = self.ttk.Frame(dialog, padding=10)
        frame.pack(fill="both", expand=True)
        view = self.scrolledtext.ScrolledText(frame, wrap="word", font=("Segoe UI", 10))
        view.pack(fill="both", expand=True)
        view.insert("1.0", text)
        view.configure(state="disabled")
        buttons = self.ttk.Frame(frame)
        buttons.pack(fill="x", pady=(8, 0))
        self.ttk.Button(buttons, text="Закрыть", command=dialog.destroy).pack(side="right")
        dialog.bind(CLOSE_KEY, lambda _event: dialog.destroy())
        self.dialogs = [item for item in self.dialogs if self._window_exists(item)]
        self.dialogs.append(dialog)
        return dialog

    @staticmethod
    def _window_exists(window) -> bool:
        try:
            return bool(window.winfo_exists())
        except Exception:
            return False

    def close_dialogs(self) -> None:
        """Закрыть открытые окна «О программе» / «Справка» (Esc)."""
        for dialog in list(self.dialogs):
            try:
                dialog.destroy()
            except Exception:
                pass
        self.dialogs = []

    def show_about(self):
        """Окно «О программе» (название/версия/автор — из app_meta.py)."""
        return self.show_text_dialog(f"О программе — {LAUNCHER_TITLE}", about_text())

    def show_help(self):
        """Окно «Справка» (F1)."""
        return self.show_text_dialog(f"Справка — {LAUNCHER_TITLE}", help_text())

    # ---- проверка ----
    def detect(self) -> None:
        """Перепроверить Python и зависимости (ничего не устанавливает)."""
        self.pythons = detect_pythons()
        self.python = choose_python(self.pythons)
        self.requirements, self.requirements_path = read_requirements()
        self.states = collect_for_python(self.requirements, self.python)

    def refresh(self):
        """Перепроверить окружение, обновить таблицу, подписи, кнопки и статус."""
        self.detect()
        try:
            for item in self.tree.get_children():
                self.tree.delete(item)
        except Exception:
            pass

        found_versions = ", ".join(info.version_text for info in self.pythons) or "не найден"
        python_state = "есть" if self.python is not None else "нет подходящего"
        try:
            self.tree.insert("", 0, tags=("ok" if self.python is not None else "miss",),
                             values=("Python", f">= {MIN_PYTHON_TEXT}", found_versions,
                                     python_state))
        except Exception:
            pass
        for state in self.states:
            item = state.requirement
            try:
                self.tree.insert("", "end", tags=("ok" if state.ok else "miss",),
                                 values=(item.name, item.spec or "любая версия",
                                         state.version or "—", state.state))
            except Exception:
                pass

        if self.requirements_path is not None:
            self.info_label.configure(
                text=f"Зависимости: {self.requirements_path} — пакетов: "
                     f"{len(self.requirements)}.   Лог: {log_path()}")
        else:
            self.info_label.configure(
                text=f"{REQUIREMENTS_NAME} не найден рядом с лаунчером и в родительской "
                     f"папке.   Лог: {log_path()}")

        problem = python_problem(self.pythons)
        if self.python is not None:
            self.python_label.configure(
                foreground="#15803d",
                text=f"Python: {self.python.version_text} "
                     f"({' '.join(self.python.command)}) — подходит "
                     f"(нужен {MIN_PYTHON_TEXT}+).")
        else:
            self.python_label.configure(foreground="#b91c1c", text=problem or "")

        missing = missing_requirements(self.states)
        if problem:
            self.set_status(problem)
        elif missing:
            self.set_status("Не хватает пакетов: "
                            + ", ".join(item.name for item in missing))
        else:
            self.set_status("Все зависимости на месте — можно запускать.")
        try:
            self.b_install.configure(
                state="normal" if (missing and self.python is not None and not self.busy)
                else "disabled")
        except Exception:
            pass
        # §24 B02: «Запустить …» — только когда Python 3.15+ и все пакеты на месте
        ready = self.run_ready()
        try:
            self.b_run.configure(state="normal" if (ready and not self.busy) else "disabled")
        except Exception:
            pass
        self.set_run_hint(ready, missing)
        log_line("проверка: python=" + (self.python.version_text if self.python else "нет")
                 + "; " + ", ".join(
                     f"{state.requirement.name}={'ok' if state.ok else 'нет'}"
                     for state in self.states))
        return self.states

    # ---- установка ----
    def start_install(self):
        """«Установить недостающее»: pip в фоновом потоке, вывод — в журнал."""
        if self.busy:
            return
        if self.python is None:
            self.messagebox.showwarning(
                "Нет подходящего Python",
                python_problem(self.pythons) or f"Требуется Python {MIN_PYTHON_TEXT}+.",
                parent=self.root)
            return
        todo = missing_requirements(collect_for_python(self.requirements, self.python))
        if not todo:
            self.write_log("нечего устанавливать — все зависимости на месте")
            self.refresh()
            return
        self.set_busy(True)
        self.write_log("--- установка недостающих пакетов: "
                       + ", ".join(item.name for item in todo) + " ---")
        python_info = self.python

        def work():
            failed: List[str] = []
            try:
                states = collect_for_python(self.requirements, python_info)
                todo_now = missing_requirements(states)
                if todo_now:
                    ok, _code = run_pip(python_info, todo_now,
                                        on_line=lambda line: self.q.put(("log", line)))
                    if not ok:
                        failed = [item.name for item in todo_now]
                else:
                    self.q.put(("log", "все зависимости уже на месте"))
            except Exception as error:
                failed = ["ошибка лаунчера"]
                self.q.put(("log", f"ошибка лаунчера: {error}"))
            self.q.put(("done", failed))

        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()

    def poll(self):
        """Забрать из очереди строки журнала и результат установки."""
        try:
            while True:
                kind, payload = self.q.get_nowait()
                if kind == "log":
                    self.write_log(payload)
                elif kind == "done":
                    self.set_busy(False)
                    states = self.refresh()
                    still = missing_requirements(states)
                    if still:
                        self.messagebox.showwarning(
                            "Установлено не всё",
                            "Не удалось поставить: "
                            + ", ".join(item.name for item in still)
                            + f"\n\nПодробности — в журнале и в {log_path()}",
                            parent=self.root)
                    else:
                        self.messagebox.showinfo(
                            "Готово",
                            "Все зависимости на месте — можно запускать.",
                            parent=self.root)
        except queue.Empty:
            pass
        except Exception as error:
            log_line(f"ошибка в poll(): {error}")
        try:
            self.root.after(120, self.poll)
        except Exception:
            pass

    # ---- запуск программы ----
    def run_app(self):
        """«Запустить»: .exe рядом с лаунчером или main.pyw через Python 3.15+."""
        if self.busy:
            return
        command, description = launch_plan(self.python)
        if command is None:
            self.messagebox.showerror("Не удалось запустить", description, parent=self.root)
            return
        if description.startswith(APP_SCRIPT_NAME):        # исходник: нужны пакеты
            todo = missing_requirements(collect_for_python(self.requirements, self.python))
            if todo:
                answer = self.messagebox.askyesno(
                    "Не хватает зависимостей",
                    "Не установлены: " + ", ".join(item.name for item in todo)
                    + ".\nЗапустить всё равно? Программа покажет, чего не хватает.",
                    parent=self.root)
                if not answer:
                    return
        ok, message = launch_app(self.python)
        if ok:
            self.write_log("программа запущена: " + message)
        else:
            self.messagebox.showerror("Не удалось запустить", message, parent=self.root)

    def run(self):
        """Показать окно и войти в цикл событий."""
        self.refresh()
        self.write_log(f"{LAUNCHER_TITLE} · Python {sys.version.split()[0]} · {sys.executable}")
        self.write_log(f"лог пишется в {log_path()}")
        self.root.after(120, self.poll)
        self.root.mainloop()


# ------------------------------------------------------- консоль / main ----
def fmt_table(states: Sequence[PackageState], python_info: Optional[PythonInfo],
              problem: Optional[str]) -> str:
    """Текстовая таблица «что нужно / что есть / чего не хватает» для --check."""
    lines = [f"{'ПАКЕТ':<16}{'ТРЕБУЕТСЯ':<16}{'ЕСТЬ':<16}СОСТОЯНИЕ"]
    have = python_info.version_text if python_info is not None else "—"
    lines.append(f"{'Python':<16}{('>=' + MIN_PYTHON_TEXT):<16}{have:<16}"
                 f"{'есть' if python_info is not None else 'нет подходящего'}")
    for state in states:
        item = state.requirement
        lines.append(f"{item.name:<16}{(item.spec or 'любая'):<16}"
                     f"{(state.version or '—'):<16}{state.state}")
    if problem:
        lines.append("")
        lines.append(problem)
    return "\n".join(lines)


def console_check() -> int:
    """Только проверить: код 0 — Python 3.15+ и все зависимости на месте."""
    found = detect_pythons()
    python_info = choose_python(found)
    problem = python_problem(found)
    requirements, path = read_requirements()
    states = collect_for_python(requirements, python_info)
    say(fmt_table(states, python_info, problem))
    if path is None:
        say(f"{REQUIREMENTS_NAME} не найден — список зависимостей пуст.")
    else:
        say(f"Зависимости: {path}")
    missing = missing_requirements(states)
    if problem or missing:
        if missing:
            say("ИТОГ: не хватает — " + ", ".join(item.name for item in missing))
        else:
            say("ИТОГ: нет подходящего Python")
        return 1
    say("ИТОГ: всё на месте — можно запускать.")
    return 0


def console_install() -> int:
    """Установить недостающее без окна; код 0 — после установки всё на месте."""
    found = detect_pythons()
    python_info = choose_python(found)
    if python_info is None:
        say(python_problem(found) or f"Требуется Python {MIN_PYTHON_TEXT}+.")
        return 1
    requirements, _path = read_requirements()
    todo = missing_requirements(collect_for_python(requirements, python_info))
    if not todo:
        say("Все зависимости уже установлены.")
        return 0
    say("Будут установлены: " + ", ".join(item.requirement for item in todo))
    run_pip(python_info, todo, on_line=say)
    states = collect_for_python(requirements, python_info)
    say(fmt_table(states, python_info, None))
    missing = missing_requirements(states)
    if missing:
        say("ИТОГ: не установились — " + ", ".join(item.name for item in missing))
        return 1
    say("ИТОГ: всё на месте.")
    return 0


def _fallback_message(text: str, error: bool = False) -> bool:
    """Окно сообщения без tkinter — на случай, если GUI не поднялся."""
    try:
        import ctypes
        flags = (0x10 if error else 0x40) | 0x00010000
        ctypes.windll.user32.MessageBoxW(None, text, LAUNCHER_TITLE, flags)
        return True
    except Exception:
        return False


def main(argv=None) -> int:
    """Точка входа: окно лаунчера или консольные режимы (--check/--install/...)."""
    args = {argument.lower() for argument in (sys.argv[1:] if argv is None else argv)}
    if args & {"--help", "-h", "/?", "help"}:
        say(__doc__ or LAUNCHER_TITLE)
        return 0
    if args & {"--version", "-v"}:
        say(f"{APP_TITLE} {APP_VERSION} ({APP_NAME})")
        return 0
    if "--check" in args:
        return console_check()
    if "--install" in args or "--no-gui" in args:
        return console_install()
    try:
        LauncherWindow().run()
        return 0
    except Exception as error:
        log_line(f"GUI не запустился: {error}")
        text = ("Окно лаунчера не открылось: " + str(error) + "\n\n"
                + f'Проверить из консоли:\n  "{Path(sys.argv[0]).name}" --check')
        if not _fallback_message(text, error=True):
            say(text)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
