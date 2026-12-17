# -*- coding: utf-8 -*-
"""build_exe.py — сборка «3ds Max Script Manager» в EXE (§16).

На основе Starter Kit `_exe\\build_exe.py` (версия 1.0), адаптировано под проект:
цели, имена, `--add-data` и иконка заданы явно, диск не зашит (корень — папка
самого скрипта).

Что делает
----------
Собирает через PyInstaller в папку OUT\\ рядом со скриптом:

    main.pyw     -> OUT\\3Ds_Max_Script_Manager.exe  (оконное приложение)
    launcher.pyw -> OUT\\3DSM_Launcher.exe           (если файла нет — пропуск с сообщением)

Для приложения добавляются:

    * `--name 3Ds_Max_Script_Manager`, `--windowed`;
    * `--hidden-import PySide6`, `psutil` (+ сторонние модули из AST точки входа);
    * `--add-data "<корень>\\system_requirements.json;."` — справочник требований
      внутри `.exe` (в onefile он читается из `_MEIPASS`, см. `deployer\\system_estimate.py`);
    * `--icon` из `icon.ico` в корне проекта (§18: PNG→ICO через Pillow) — для обоих `.exe`;
      `GitHub\\icon\\*.ico` — запасное место, если `icon.ico` в корне нет.

Пакет `deployer\\` попадает в сборку сам — его импортирует `main.pyw`.

Сборщик ничего НЕ устанавливает через pip: PyInstaller и зависимости проекта
должны стоять в том же интерпретаторе, которым он запущен (Python 3.10 или
новее; на более старом сборщик сам перезапустится через `py -3`).

Как запускать
-------------
    двойной клик по build.bat        (в конце ждёт Enter, чтобы окно не закрылось)
    py -3 build_exe.py
    py -3 build_exe.py --dry-run     # показать план и команды, ничего не создавая
    py -3 build_exe.py --only app    # только приложение, без лончера
    py -3 build_exe.py --only launcher
    py -3 build_exe.py --clean-all   # удалить build\\temp и build\\spec
    py -3 build_exe.py --no-pause    # не ждать Enter в конце (для CI)

Логи
----
    OUT\\build.log   полный вывод PyInstaller (UTF-8, перезаписывается при сборке)
    консоль          короткие шаги [1/5] … [5/5]

Первая строка — `# -*- coding: utf-8 -*-`, без shebang.
"""
import argparse
import ast
import datetime
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve()
PROJECT_ROOT = SCRIPT_PATH.parent

# Минимальная версия Python для сборки (проверка «не ниже»): 3.10, 3.12, 3.15
# подходят одинаково; перезапуск нужен только для более старого интерпретатора.
MIN_PYTHON = (3, 10)
MIN_PYTHON_TEXT = "3.10"

# Метка «этот процесс уже перезапускали» — защита от бесконечного цикла.
RELAUNCH_ENV = "STARTERKIT_BUILD_RELAUNCHED"
# Явное указание корня проекта (нестандартная раскладка, автотесты).
ROOT_ENV = "STARTERKIT_PROJECT_ROOT"

OUT_DIR_NAME = "OUT"
BUILD_DIR_NAME = "build"
LOG_NAME = "build.log"

# 3221225786 == 0xC0000142 == STATUS_DLL_INIT_FAILED: процесс PyInstaller
# (или его изолированный подпроцесс) не смог инициализироваться.
EXIT_DLL_INIT_FAILED = 3221225786

# --- §16: цели сборки этого проекта ---
APP_SCRIPT_NAME = "main.pyw"
APP_EXE_NAME = "3Ds_Max_Script_Manager"
APP_HIDDEN_IMPORTS = ("PySide6", "psutil")
LAUNCHER_SCRIPT_NAME = "launcher.pyw"
LAUNCHER_EXE_NAME = "3DSM_Launcher"
LAUNCHER_HIDDEN_IMPORTS = ("tkinter",)
# Файлы-данные корня: попадают в .exe как `--add-data "<файл>;."`.
EXTRA_DATA_FILES = ("system_requirements.json",)
LAUNCHER_MISSING_TEXT = "launcher.pyw не найден, пропуск"

# Иконка: `--icon` -> корень проекта (`icon.ico`, §18) -> `GitHub\icon\*.ico`.
ICON_DIR = Path("GitHub") / "icon"
ICON_CANDIDATES = ("icon.ico", "app.ico", "logo.ico")

# Импорт любого из этих модулей означает оконное приложение: .exe собирается
# без окна консоли, даже если точка входа — обычный .py.
GUI_MODULES = frozenset({
    "tkinter", "customtkinter", "flet", "kivy", "pygame", "PySimpleGUI",
    "PyQt5", "PyQt6", "PySide2", "PySide6", "wx", "dearpygui", "toga",
    "pystray", "webview",
})

# Библиотеки, которые PyInstaller не всегда выводит из кода сам (плагины,
# ленивая загрузка, импорт по строке). Добавляются, только если имя модуля
# реально встречается в тексте точки входа и модуль установлен.
COMMON_HIDDEN_IMPORTS = ("pillow_heif", "pillow_avif", "pyheif", "openpyxl",
                         "fitz", "gspread", "tkinter", "certifi",
                         "charset_normalizer")

PY = sys.executable or "python"


class BuildError(Exception):
    """Ошибка, после которой сборку продолжать нельзя."""


def _fix_console_encoding():
    """UTF-8 в консоли и в перенаправленном выводе (иначе кракозябры)."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def say(text="", log=None):
    print(text, flush=True)
    if log is not None:
        log.write(text + "\n")
        log.flush()


def close_log(log):
    """Закрыть лог, если он открывался (`--dry-run` файл лога не создаёт)."""
    if log is not None:
        log.close()


def pause_if_interactive(no_pause):
    """Ждать Enter в конце, только если окно консоли живое."""
    if no_pause:
        return
    try:
        if sys.stdin is not None and sys.stdin.isatty():
            input("\nГотово. Нажмите Enter, чтобы закрыть окно…")
    except Exception:
        pass


def child_env():
    """Окружение для дочерних процессов.

    Унаследованные PYTHONHOME / PYTHONPATH ломают изолированные подпроцессы
    PyInstaller: те не стартуют и возвращают 3221225786 (0xC0000142,
    STATUS_DLL_INIT_FAILED). Поэтому они снимаются, а кодировка фиксируется.
    """
    env = {k: v for k, v in os.environ.items()
           if k not in ("PYTHONHOME", "PYTHONPATH", "PYTHONSTARTUP")}
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


# Лончер `py` умеет выбирать интерпретатор: `py -3` — самый новый Python 3,
# дальше — конкретные версии на случай, если лончер не знает `-3`.
PY_LAUNCHER_FLAGS = ("-3", "-3.14", "-3.13", "-3.12", "-3.11", "-3.10")
PY_PROBE = ("-c", "import sys; print('%d.%d' % sys.version_info[:2]); "
                  "print(sys.executable)")


def find_newer_python():
    """Путь к установленному Python не ниже MIN_PYTHON (через лончер `py`) или None."""
    for flag in PY_LAUNCHER_FLAGS:
        cmd = ["py", flag, *PY_PROBE]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        except Exception:
            continue
        if r.returncode != 0:
            continue
        lines = [line.strip().strip('"')
                 for line in (r.stdout or "").splitlines() if line.strip()]
        if len(lines) < 2:
            continue
        try:
            major, minor = (int(part) for part in lines[0].split(".")[:2])
        except ValueError:
            continue
        if (major, minor) < MIN_PYTHON:
            continue
        if Path(lines[1]).exists():
            return lines[1]
    return None


def ensure_supported_python(argv):
    """Проверка интерпретатора САМЫМ первым делом.

    None  — версия подходит (не ниже MIN_PYTHON), работаем в этом процессе;
    число — код выхода: либо скрипт перезапущен на подходящем Python
            (возвращаем код дочернего процесса), либо подходящий не найден (1).
    """
    _fix_console_encoding()
    if sys.version_info[:2] >= MIN_PYTHON:
        return None

    running = sys.version.split()[0]
    if os.environ.get(RELAUNCH_ENV) == "1":
        print(f"Для сборки нужен Python {MIN_PYTHON_TEXT} или новее.")
        print(f"Перезапуск не помог: сейчас запущен Python {running} "
              f"({sys.executable}).")
        pause_if_interactive("--no-pause" in argv)
        return 1

    exe = find_newer_python()
    if not exe:
        print(f"Для сборки нужен Python {MIN_PYTHON_TEXT} или новее.")
        print(f"Сейчас запущен Python {running} ({sys.executable}).")
        print("Подходящий Python не найден: `py -3 -V` не отвечает.")
        print(f"Установите Python {MIN_PYTHON_TEXT}+ и запустите скрипт снова.")
        pause_if_interactive("--no-pause" in argv)
        return 1

    print(f"Запущен Python {running}, а для сборки нужен "
          f"Python {MIN_PYTHON_TEXT} или новее.")
    print(f"Перезапускаю этот же скрипт на подходящем интерпретаторе: {exe}")
    print("", flush=True)
    env = child_env()
    env[RELAUNCH_ENV] = "1"
    try:
        return subprocess.call([exe, str(SCRIPT_PATH), *argv], env=env)
    except Exception as ex:
        print(f"Для сборки нужен Python {MIN_PYTHON_TEXT} или новее.")
        print(f"Перезапуск через {exe} не удался: {ex}")
        pause_if_interactive("--no-pause" in argv)
        return 1


def module_installed(name):
    """Есть ли модуль (без его импорта)."""
    try:
        return importlib.util.find_spec(name) is not None
    except Exception:
        return False


# --------------------------------------------------------------------------
# Корень проекта и помощники
# --------------------------------------------------------------------------

def detect_project_root(explicit=None):
    """(корень проекта, откуда он взялся).

    Порядок: `--root` -> STARTERKIT_PROJECT_ROOT -> папка самого скрипта
    (скрипт лежит в корне проекта).
    """
    if explicit:
        return Path(explicit).expanduser().resolve(), "ключ --root"

    env_value = os.environ.get(ROOT_ENV)
    if env_value:
        candidate = Path(env_value).expanduser()
        if candidate.is_dir():
            return candidate.resolve(), f"переменная окружения {ROOT_ENV}"

    return PROJECT_ROOT, "папка скрипта (__file__)"


def safe_filename(text):
    """Имя файла из произвольной строки: «PixForge Converter» -> PixForge_Converter."""
    cleaned = re.sub(r"[^\w\-. ]+", "", text or "", flags=re.UNICODE).strip()
    cleaned = re.sub(r"[\s.]+", "_", cleaned)
    cleaned = cleaned.strip("-_")
    return cleaned or "app"


def scan_imports(path):
    """Верхнеуровневые имена модулей, которые импортирует файл (через ast)."""
    modules = set()
    try:
        source = path.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(source)
    except Exception:
        return modules
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                modules.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                modules.add(node.module.split(".")[0])
    return modules


def local_modules(root):
    """Модули и пакеты самого проекта: их не нужно добавлять в --hidden-import."""
    names = set()
    for pattern in ("*.py", "*.pyw"):
        for path in root.glob(pattern):
            names.add(path.stem)
    try:
        for child in root.iterdir():
            if child.is_dir() and (child / "__init__.py").exists():
                names.add(child.name)
    except OSError:
        pass
    return names


# --------------------------------------------------------------------------
# Цели сборки
# --------------------------------------------------------------------------

@dataclass
class Target:
    """Одна сборка: один скрипт -> один .exe."""
    kind: str                      # "app" или "launcher"
    label: str                     # «Приложение» / «Лончер» — для консоли
    script: Path
    name: str                      # имя .exe без расширения
    windowed: bool                 # без окна консоли
    collect: list = field(default_factory=list)
    hidden: list = field(default_factory=list)
    data: list = field(default_factory=list)   # --add-data: файлы-данные корня


def want_windowed(opts, script, imports):
    """Собирать без окна консоли?

    .pyw — всегда оконное приложение; .py — оконное, если импортирует
    GUI-библиотеку; иначе консольное. Ключи --windowed / --console сильнее.
    """
    if opts.windowed:
        return True
    if opts.console:
        return False
    if script.suffix.lower() == ".pyw":
        return True
    return bool(imports & GUI_MODULES)


def make_target(kind, label, script, name, opts, root, hidden_base=()):
    """Описание одной цели: имя .exe, --hidden-import, --collect-all."""
    imports = scan_imports(script)
    project_modules = local_modules(root)

    third_party = sorted(
        module for module in imports
        if module not in sys.stdlib_module_names
        and module not in project_modules
        and not module.startswith("_")
        and module_installed(module))

    hidden = []
    collect = []
    for module in hidden_base:
        if module not in hidden:
            hidden.append(module)

    # Библиотеки, которые PyInstaller не выводит из кода сам: берём только те,
    # чьё имя реально упоминается в точке входа и которые установлены.
    try:
        text = script.read_text(encoding="utf-8", errors="replace").lower()
    except Exception:
        text = ""
    for module in COMMON_HIDDEN_IMPORTS:
        if module not in hidden and module not in collect:
            if module.lower() in text and module_installed(module):
                hidden.append(module)

    for module in third_party:
        if module not in hidden and module not in collect:
            hidden.append(module)

    for module in opts.hidden:
        if module not in hidden:
            hidden.append(module)
    for module in opts.collect:
        if module not in collect:
            collect.append(module)

    return Target(kind=kind,
                  label=label,
                  script=script,
                  name=name,
                  windowed=want_windowed(opts, script, imports),
                  collect=collect,
                  hidden=hidden)


def build_targets(root, opts):
    """(список целей, сообщения для пользователя). Ошибки — BuildError.

    §16, цели фиксированные:

    * `main.pyw` -> `OUT\\3Ds_Max_Script_Manager.exe` (или `--name`);
    * `launcher.pyw` -> `OUT\\3DSM_Launcher.exe`, если файл есть; иначе —
      сообщение «launcher.pyw не найден, пропуск».
    """
    notes = []
    targets = []

    want_app = opts.only in ("app", "both")
    want_launcher = opts.only in ("launcher", "both")

    if want_app:
        app_script = root / APP_SCRIPT_NAME
        if not app_script.is_file():
            raise BuildError(f"Нет файла-точки входа: {app_script}")
        app_name = safe_filename(opts.name) if opts.name else APP_EXE_NAME
        app_target = make_target("app", "Приложение", app_script, app_name,
                                 opts, root, hidden_base=APP_HIDDEN_IMPORTS)
        for file_name in EXTRA_DATA_FILES:
            path = root / file_name
            if path.is_file():
                app_target.data.append(path)
            else:
                notes.append(f"        [!] данные не найдены, --add-data не добавлен: "
                             f"{file_name}")
        targets.append(app_target)

    if want_launcher:
        launcher_script = root / LAUNCHER_SCRIPT_NAME
        if launcher_script.is_file():
            targets.append(make_target("launcher", "Лончер", launcher_script,
                                       LAUNCHER_EXE_NAME, opts, root,
                                       hidden_base=LAUNCHER_HIDDEN_IMPORTS))
        else:
            notes.append("        " + LAUNCHER_MISSING_TEXT)

    return targets, notes


# --------------------------------------------------------------------------
# Сборка
# --------------------------------------------------------------------------

def pyinstaller_available():
    try:
        result = subprocess.run([PY, "-c", "import PyInstaller"],
                                capture_output=True, text=True)
        return result.returncode == 0
    except Exception:
        return False


def pyinstaller_version():
    try:
        result = subprocess.run([PY, "-m", "PyInstaller", "--version"],
                                capture_output=True, text=True)
        return "PyInstaller " + (result.stdout or result.stderr).strip()
    except Exception:
        return "PyInstaller (версию не определить)"


def check_pyinstaller(log):
    """Есть ли PyInstaller в текущем интерпретаторе. Ничего НЕ устанавливает."""
    if pyinstaller_available():
        say(f"        {pyinstaller_version()} — уже установлен", log)
        return True
    say("[ОШИБКА] PyInstaller не установлен в этом интерпретаторе — собирать "
        "нечем. Сборщик сам ничего не ставит; установите вручную:", log)
    say(f'        "{PY}" -m pip install pyinstaller', log)
    return False


def icon_search_dirs(root):
    """Где искать иконку: сначала корень проекта, затем `GitHub\\icon`."""
    return (root, root / ICON_DIR)


def find_icon(root, name, opts, log=None):
    """Иконка для .exe (§16: `GitHub\\icon\\*.ico`, если есть).

    Порядок поиска:

    1. явный `--icon` (путь относительно корня проекта) — если файла нет,
       предупреждаем и собираем без иконки;
    2. корень проекта и `GitHub\\icon`: сначала `<Имя>.ico`, `icon.ico`,
       `app.ico`, `logo.ico`, затем любой первый `*.ico` в папке;
    3. иконки нет — собираем без иконки молча.
    """
    if opts.icon:
        raw = Path(opts.icon).expanduser()
        path = raw if raw.is_absolute() else root / raw
        if path.is_file():
            return path
        say(f"[ВНИМАНИЕ] Иконка не найдена. Сборка будет выполнена без иконки. "
            f"Указан --icon {opts.icon}, проверен путь {path}", log)
        return None
    for directory in icon_search_dirs(root):
        if not directory.is_dir():
            continue
        icons = sorted(p for p in directory.glob("*.ico") if p.is_file())
        if not icons:
            continue
        for wanted in (name + ".ico", *ICON_CANDIDATES):
            for path in icons:
                if path.name.lower() == wanted.lower():
                    return path
        return icons[0]
    return None


def pyinstaller_args(target, opts, root, log=None):
    """Аргументы PyInstaller для одной цели."""
    args = ["--noconfirm", "--clean"]
    args.append("--onedir" if opts.onedir else "--onefile")
    args.append("--windowed" if target.windowed else "--console")
    args += ["--name", target.name]
    for module in target.collect:
        args += ["--collect-all", module]
    for module in target.hidden:
        args += ["--hidden-import", module]
    for item in target.data:
        args += ["--add-data", f"{item}{os.pathsep}."]
    icon = find_icon(root, target.name, opts, log)
    if icon:
        args += ["--icon", str(icon)]
    return args


def full_command(target, opts, root, log=None):
    """Полная команда сборки одной цели."""
    return [PY, "-m", "PyInstaller",
            *pyinstaller_args(target, opts, root, log),
            "--distpath", str(root / OUT_DIR_NAME),
            "--workpath", str(root / BUILD_DIR_NAME / "temp"),
            "--specpath", str(root / BUILD_DIR_NAME / "spec"),
            str(target.script)]


def format_cmd(cmd):
    """Команда одной строкой, как её можно скопировать в консоль."""
    return " ".join(f'"{part}"' if " " in part or "&" in part else part
                    for part in cmd)


def exe_path_for(target, root, onedir):
    """Где PyInstaller положит .exe для этой цели."""
    out_dir = root / OUT_DIR_NAME
    if onedir:
        return out_dir / target.name / (target.name + ".exe")
    return out_dir / (target.name + ".exe")


def run_pyinstaller(cmd, log_file, root):
    """Запустить PyInstaller, дописав его вывод в OUT\\build.log."""
    started = time.time()
    with open(log_file, "a", encoding="utf-8", errors="replace") as raw:
        raw.write("\n" + "=" * 78 + "\n")
        raw.write(f"$ {format_cmd(cmd)}\n")
        raw.write("=" * 78 + "\n")
        raw.flush()
        result = subprocess.run(cmd, stdout=raw, stderr=subprocess.STDOUT,
                                cwd=str(root), env=child_env())
    return result.returncode, time.time() - started


def build_one(target, opts, root, log, log_file, index, total):
    """Собрать одну цель. True — .exe на месте."""
    if not target.script.is_file():
        say(f"[ОШИБКА] Нет файла {target.script}", log)
        return False

    target_exe = exe_path_for(target, root, opts.onedir)
    cmd = full_command(target, opts, root, log)
    say(f"[4/5] ({index}/{total}) {target.label}: {target.script.name}  ->  "
        f"{OUT_DIR_NAME}\\{target.name}"
        f"{'.exe' if not opts.onedir else '\\' + target.name + '.exe'}", log)
    say("    команда: " + format_cmd(cmd), log)

    code, spent = run_pyinstaller(cmd, log_file, root)
    if code == EXIT_DLL_INIT_FAILED:
        # 0xC0000142: процесс PyInstaller (или его изолированный подпроцесс)
        # не инициализировался. Один повтор на чистом окружении.
        say(f"[!] PyInstaller упал с кодом 3221225786 (0xC0000142, "
            f"STATUS_DLL_INIT_FAILED) за {spent:.0f} с. Повторяю с чистым "
            f"окружением (без PYTHONHOME/PYTHONPATH, UTF-8)…", log)
        code, spent = run_pyinstaller(cmd, log_file, root)
    if code != 0:
        hint = ""
        if code == EXIT_DLL_INIT_FAILED:
            hint = (" Код 3221225786 = 0xC0000142: не стартует процесс. "
                    "Проверьте, что сборка не запускается из другой копии "
                    "Python (PYTHONHOME/PYTHONPATH) и что антивирус не "
                    "блокирует build\\temp\\*.")
        say(f"[ОШИБКА] PyInstaller вернул код {code} ({spent:.0f} с).{hint} "
            f"Подробности: {log_file}", log)
        return False
    if not target_exe.exists():
        say(f"[ОШИБКА] {target_exe.name} не появился в {OUT_DIR_NAME}. "
            f"Подробности: {log_file}", log)
        return False

    size = target_exe.stat().st_size
    say(f"    готово за {spent:.0f} с: {OUT_DIR_NAME}\\{target_exe.name} — "
        f"{size:,} байт".replace(",", " "), log)
    return True


# --------------------------------------------------------------------------
# Аргументы командной строки
# --------------------------------------------------------------------------

def parse_args(argv):
    parser = argparse.ArgumentParser(
        description="Сборка «3ds Max Script Manager» в EXE (на основе Starter Kit `_exe`).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=("Цели фиксированные: main.pyw -> OUT\\3Ds_Max_Script_Manager.exe,\n"
                "launcher.pyw -> OUT\\3DSM_Launcher.exe (нет файла — пропуск).\n"
                "Сборка идёт на Python 3.10 или новее, и сборщик ничего не\n"
                "устанавливает через pip: зависимости ставятся заранее.\n"
                "\n"
                "Примеры:\n"
                "  build_exe.py                      собрать всё в OUT\\\n"
                "  build_exe.py --dry-run            показать план и команды\n"
                "  build_exe.py --only app           только приложение\n"
                "  build_exe.py --only launcher      только лончер\n"))
    parser.add_argument("--root", metavar="ПУТЬ",
                        help="корень проекта (по умолчанию — папка скрипта)")
    parser.add_argument("--name", metavar="ИМЯ",
                        help="имя .exe приложения (по умолчанию 3Ds_Max_Script_Manager)")
    parser.add_argument("--only", choices=("app", "launcher", "both"), default="both",
                        help="что собирать (по умолчанию оба .exe)")
    parser.add_argument("--onedir", action="store_true",
                        help="папка с файлами вместо одного файла")
    window = parser.add_mutually_exclusive_group()
    window.add_argument("--windowed", action="store_true",
                        help="все .exe без окна консоли")
    window.add_argument("--console", action="store_true",
                        help="все .exe с окном консоли")
    parser.add_argument("--icon", metavar="ФАЙЛ.ico", help="иконка для .exe")
    parser.add_argument("--hidden-import", action="append", default=[],
                        dest="hidden", metavar="МОДУЛЬ",
                        help="дополнительный --hidden-import (можно несколько)")
    parser.add_argument("--collect-all", action="append", default=[],
                        dest="collect", metavar="ПАКЕТ",
                        help="дополнительный --collect-all (можно несколько)")
    parser.add_argument("--clean-all", action="store_true",
                        help="удалить build\\temp и build\\spec перед сборкой")
    parser.add_argument("--dry-run", action="store_true",
                        help="показать план и выйти, ничего не собирая")
    parser.add_argument("--no-pause", action="store_true",
                        help="не ждать Enter в конце")
    return parser.parse_args(argv)


def main(argv=None):
    _fix_console_encoding()
    opts = parse_args(argv if argv is not None else sys.argv[1:])

    root, origin = detect_project_root(opts.root)
    if not root.is_dir():
        print(f"[ОШИБКА] Корень проекта не найден: {root}")
        pause_if_interactive(opts.no_pause)
        return 1

    out_dir = root / OUT_DIR_NAME
    work_dir = root / BUILD_DIR_NAME / "temp"
    spec_dir = root / BUILD_DIR_NAME / "spec"
    log_file = out_dir / LOG_NAME

    # `--dry-run` не должен оставлять на диске ни одной новой папки или файла:
    # OUT\, build\temp, build\spec и OUT\build.log создаются только тогда,
    # когда сборка действительно будет выполняться.
    log = None
    if not opts.dry_run:
        for directory in (out_dir, work_dir, spec_dir):
            directory.mkdir(parents=True, exist_ok=True)
        log = open(log_file, "w", encoding="utf-8", errors="replace")

    say("=" * 60, log)
    say(" Сборка проекта в EXE — build_exe.py (на основе Starter Kit `_exe`, версия 1.0)", log)
    say(f" Проект : {root}", log)
    say(f" Вывод  : {out_dir}", log)
    say(f" Лог    : {log_file}" if log is not None
        else " Лог    : не создаётся (--dry-run)", log)
    say(f" Дата   : {datetime.datetime.now():%d.%m.%Y %H:%M:%S}", log)
    say("=" * 60, log)

    # Сюда мы попадаем уже на подходящем Python (не ниже MIN_PYTHON), иначе
    # скрипт перезапустил бы себя в ensure_supported_python. pip не вызывается.
    say(f"[1/5] Python {sys.version.split()[0]}  ({PY})", log)
    say(f"[2/5] Корень проекта ({origin}): {root}", log)

    try:
        targets, notes = build_targets(root, opts)
    except BuildError as error:
        say("[ОШИБКА] " + str(error), log)
        close_log(log)
        pause_if_interactive(opts.no_pause)
        return 1

    for note in notes:
        say(note, log)
    say(f"        целей сборки: {len(targets)}", log)
    for target in targets:
        mode = "без консоли" if target.windowed else "с консолью"
        say(f"        - {target.label}: {target.script.name} -> "
            f"{OUT_DIR_NAME}\\{target.name}.exe  ({mode}, "
            f"hidden-import: {len(target.hidden)}, "
            f"collect-all: {len(target.collect)}, "
            f"add-data: {len(target.data)})", log)

    if opts.dry_run:
        say("[dry-run] ничего не собирается. Команды:", log)
        for target in targets:
            say("        " + format_cmd(full_command(target, opts, root, log)), log)
        if opts.clean_all:
            say("        (--clean-all при --dry-run не выполняется: папки "
                "build\\temp и build\\spec не тронуты)", log)
        close_log(log)
        pause_if_interactive(opts.no_pause)
        return 0

    if opts.clean_all:
        for directory in (work_dir, spec_dir):
            if directory.exists():
                say(f"        удаляю {directory}", log)
                shutil.rmtree(directory, ignore_errors=True)
            directory.mkdir(parents=True, exist_ok=True)

    say("[3/5] Проверяю пакеты и данные…", log)
    for target in targets:
        for item in target.data:
            say(f"        данные: {item.name} -> .", log)
    if not check_pyinstaller(log):
        close_log(log)
        pause_if_interactive(opts.no_pause)
        return 1

    ok = True
    for index, target in enumerate(targets, start=1):
        ok = build_one(target, opts, root, log, log_file,
                       index, len(targets)) and ok

    say("", log)
    say("[5/5] Итог", log)
    if ok:
        say(f"Готово. Файлы в папке {OUT_DIR_NAME}:", log)
        for target in targets:
            produced = exe_path_for(target, root, opts.onedir)
            if produced.exists():
                size = produced.stat().st_size
                relative = produced.relative_to(root)
                say("      " + str(relative)
                    + f" — {size:,} байт".replace(",", " "), log)
        say("", log)
        say(f"Лог сборки: {log_file}", log)
        if targets:
            say(f"Запуск: {OUT_DIR_NAME}\\{targets[0].name}.exe", log)
    else:
        say("[ОШИБКА] Сборка завершилась с ошибкой. Смотрите лог:", log)
        say(f"        {log_file}", log)
        say("        «модуль не найден» -> добавьте --hidden-import МОДУЛЬ.", log)

    close_log(log)
    pause_if_interactive(opts.no_pause)
    return 0 if ok else 1


if __name__ == "__main__":
    # Самая первая проверка: версия Python не ниже MIN_PYTHON (3.10). Если
    # интерпретатор старше, скрипт сам перезапустит себя на подходящем и
    # вернёт код уже дочернего процесса. pip не вызывается нигде.
    _exit_code = ensure_supported_python(sys.argv[1:])
    if _exit_code is None:
        sys.exit(main())
    sys.exit(_exit_code)
