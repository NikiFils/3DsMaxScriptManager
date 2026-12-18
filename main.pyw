import os
import sys
import re
import json
import ctypes
import atexit
import subprocess
import importlib.util
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List, Any, Tuple, Sequence

# --- Метаданные программы: единый источник для окон «О программе»/«Справка» ---
#     §18: импорт поднят выше проверок — заголовок диалога об ошибке берётся отсюда
from app_meta import APP_NAME, APP_TITLE, APP_AUTHOR, APP_VERSION

# --- Автоматическое получение прав администратора ---
def is_admin() -> bool:
    try:
        return os.getuid() == 0
    except AttributeError:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0

def run_as_admin():
    if not is_admin():
        script = os.path.abspath(sys.argv[0])
        params = ' '.join([f'"{arg}"' for arg in sys.argv[1:]])
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, f'"{script}" {params}', None, 1)
        sys.exit(0)

# --- §18: проверка версии Python и зависимостей — до импорта Qt, лока экземпляра и UAC ---
MIN_PYTHON = (3, 15)
MIN_PYTHON_TEXT = "3.15"
LAUNCHER_EXE_NAME = "3DSM_Launcher.exe"          # лаунчер (§18): проверяет и ставит зависимости
LAUNCHER_SCRIPT_NAME = "launcher.pyw"
REQUIREMENTS_FILE = Path(__file__).resolve().parent / "requirements.txt"
# pip-имя → имя модуля для import (у большинства совпадает)
PIP_TO_IMPORT = {"pyside6": "PySide6", "psutil": "psutil", "pillow": "PIL"}


def _module_present(name: str) -> bool:
    """Есть ли модуль (без его импорта: без PySide6 не работает даже сообщение об ошибке)."""
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def python_version_problem(version_info=None) -> Optional[str]:
    """§18: текст проблемы, если Python старее 3.15; None — версия подходит.

    `version_info` подменяется в тестах (по умолчанию — sys.version_info).
    """
    info = sys.version_info if version_info is None else version_info
    if tuple(info[:2]) >= MIN_PYTHON:
        return None
    running = ".".join(str(part) for part in tuple(info)[:3])
    return (f"Требуется Python {MIN_PYTHON_TEXT} или новее, а запущен Python {running}.\n"
            f"Установите Python {MIN_PYTHON_TEXT}+ и запустите программу снова — "
            f"лаунчер «{LAUNCHER_EXE_NAME}» проверяет версию Python и зависимости.")


def _requirement_entries(requirements_path=None) -> List[Tuple[str, str]]:
    """§18: пары (pip-имя, имя модуля) из requirements.txt (строки вида `Имя>=версия`).

    `#` — комментарий, строки-ключи (`-r`, `--index-url`) пропускаются; файла нет —
    список пуст (проверяются хотя бы PySide6 и psutil).
    """
    path = Path(requirements_path) if requirements_path is not None else REQUIREMENTS_FILE
    out: List[Tuple[str, str]] = []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return out
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        match = re.match(r"^([A-Za-z0-9][A-Za-z0-9._-]*)", line)
        if not match:
            continue
        pip_name = match.group(1)
        import_name = PIP_TO_IMPORT.get(pip_name.lower(), re.sub(r"[-.]+", "_", pip_name))
        out.append((pip_name, import_name))
    return out


def missing_dependencies(present=None, requirements_path=None) -> List[Tuple[str, str]]:
    """§18: чего не хватает — PySide6, psutil и пакеты из requirements.txt.

    `present` подменяется в тестах (по умолчанию — `_module_present`).
    """
    present = present or _module_present
    entries: List[Tuple[str, str]] = [("PySide6", "PySide6"), ("psutil", "psutil")]
    known = {import_name for _pip, import_name in entries}
    for pip_name, import_name in _requirement_entries(requirements_path):
        if import_name not in known:
            entries.append((pip_name, import_name))
            known.add(import_name)
    return [(pip_name, import_name) for pip_name, import_name in entries
            if not present(import_name)]


def missing_dependencies_message(missing: List[Tuple[str, str]]) -> str:
    """§18: сообщение «не хватает библиотек» + совет запустить лаунчер."""
    names = ", ".join(pip_name for pip_name, _import_name in missing)
    return (f"Не найдены зависимости: {names}.\n\n"
            f'Поставьте их: "{sys.executable}" -m pip install -r "{REQUIREMENTS_FILE}"\n'
            f"или запустите лаунчер «{LAUNCHER_EXE_NAME}» (или «{LAUNCHER_SCRIPT_NAME}»): "
            f"он проверит Python {MIN_PYTHON_TEXT}+ и зависимости и установит недостающее.")


def _show_fatal(msg: str) -> None:
    """§18: показать сообщение до старта GUI: stderr → Qt (если есть) → MessageBoxW."""
    print(f"❌ {msg}", file=sys.stderr)
    try:
        # Окно — только если Qt есть и QApplication можно создать:
        # QMessageBox без QApplication роняет процесс.
        from PySide6.QtWidgets import QApplication, QMessageBox
        app = QApplication.instance() or QApplication(sys.argv)
        QMessageBox.critical(None, APP_TITLE, msg)
        return
    except Exception:
        pass
    if os.name == "nt":
        try:
            ctypes.windll.user32.MessageBoxW(None, msg, APP_TITLE, 0x10)
        except Exception:
            pass


def _fail_missing_dependencies(missing: List[Tuple[str, str]]):
    """§18: сообщить о нехватке зависимостей (список + совет про лаунчер) и выйти."""
    _show_fatal(missing_dependencies_message(missing))
    sys.exit(1)


def _fail_missing_module(module: str):
    """Сказать, какого модуля не хватает и как его поставить тем же интерпретатором, и выйти."""
    _fail_missing_dependencies([(module, module)])


# §18: сначала версия Python, потом зависимости — обе проверки до импорта Qt и до UAC
_PYTHON_PROBLEM = python_version_problem()
if _PYTHON_PROBLEM:
    _show_fatal(_PYTHON_PROBLEM)
    sys.exit(1)

_MISSING_DEPENDENCIES = missing_dependencies()
if _MISSING_DEPENDENCIES:
    _fail_missing_dependencies(_MISSING_DEPENDENCIES)

import psutil  # noqa: E402

# --- Импорт Qt ---
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QListWidget, QComboBox, QProgressBar, QTextEdit, QCheckBox, QFileDialog,
    QMessageBox, QWidget, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QDialog, QDialogButtonBox, QTabWidget, QLineEdit, QSplitter, QSizePolicy
)
from PySide6.QtCore import Qt, QTimer, Signal, QThread, Slot, QObject, QEvent
from PySide6.QtGui import QDragEnterEvent, QAction, QKeySequence

# --- Метаданные программы (`app_meta`) импортированы выше, до проверок (§18) ---

# --- §16: ядро без Qt вынесено в пакет `deployer\` (логика не менялась, импорты относительные) ---
# Обработчики установки (§7) и удаления + техпроверка (§8) — `deployer\installers.py`
from deployer import installers
from deployer.installers import Target, MzpInstaller, install_file, uninstall_record, verify_install

# Реестр установленного (§8): атомарная запись — `deployer\registry_store.py`
from deployer import registry_store

# Скан установленного (B17), удаление «чужого» (§8) и §32 — фильтры/сортировка: `deployer\inventory.py`
from deployer import inventory
from deployer.inventory import remove_foreign

# Совместимость с выбранной версией Max (§9, B15): предупреждение, не запрет — `deployer\compat.py`
from deployer import compat

# Перетаскивание файлов в окно Max (§9, B15): подготовка папки — `deployer\maxdrop.py`
from deployer import maxdrop

# Один экземпляр программы (§14, B23-остаток): именованный мьютекс — `deployer\single_instance.py`
from deployer import single_instance

# Логи: дописывание и ротация по размеру (§14, B23-остаток) — `deployer\log_manager.py`
from deployer import log_manager

# Детект Max: отсев по имени папки, обход дисков с логами (§14, B25) — `deployer\max_detect.py`
from deployer import max_detect

# Окружение 3ds Max (B19, §11): рендеры, плагины, мосты, софт, патчи — `deployer\environment_scan.py`
from deployer import environment_scan

# Анализ сцены .max (B18, §12): 3dsmaxbatch.exe + MAXScript-зонд — `deployer\scene_analysis.py`
from deployer import scene_analysis

# Проверка работоспособности в запущенном Max (§12; §27 — ещё и мост 3dsmax-mcp): процесс, лог, файлы — `deployer\health_check.py`
from deployer import health_check

# Оценка системы под версию 3ds Max и под сцену .max (§13, B20): железо + справочник — `deployer\system_estimate.py`
from deployer import system_estimate

# Настройки интерфейса (§29): подсказки (tooltip) и ширины колонок — `deployer\ui_settings.py`
from deployer import ui_settings

# §33 B01: приём файлов из Проводника, когда окно запущено от администратора — `deployer\dragdrop.py`
from deployer import dragdrop

# §33 A01/A02: единая панель фильтров и сортировка по заголовку — `ui_widgets.py` (корень, Qt)
import ui_widgets

# Колонки таблицы «Окружение Max» (§11, B19)
ENV_COLUMNS = ["Имя", "Тип", "Вендор", "Версия", "3ds Max", "Путь", "Источник"]

# Колонки таблицы «Анализ сцены» (§12, B18): что требует сцена и чего не хватает
SCENE_COLUMNS = ["Плагин / файл", "Класс", "Класс (ID)", "Статус", "Что делать / примечание"]

# Колонки таблицы «Проверка работоспособности» (§12; §20 A04: + «своё/чужое» и «где искал»):
# 0 — флажок выбора, 1 — имя, 2 — тип, 3 — версия Max, 4 — своё/чужое, 5 — путь (где искали),
# 6 — статус, 7 — примечание
HEALTH_COLUMNS = ["", "Имя", "Тип", "3ds Max", "Своё/чужое", "Где искал (путь)",
                  "Статус", "Примечание"]

# Колонки таблицы «Оценка системы» (§13, B20): что требуется / что есть / вердикт
ESTIMATE_COLUMNS = ["Параметр", "Требуется", "Есть", "Оценка", "Примечание"]


def _stretch_table(table: QTableWidget, min_height: int = 140) -> None:
    """§20 A02: таблица растягивается по обеим осям, прокрутка читаемая (по пикселям)."""
    table.setMinimumHeight(min_height)
    table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    table.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    table.verticalHeader().setDefaultSectionSize(24)


# --- §29 A02: подсказки (tooltip) — отключаются галочкой «Показывать подсказки» ---
# Подсказки расставлены через `setToolTip` у виджетов (кнопки, поля, фильтры, таблицы,
# вкладки). §30: только содержательные — что делает элемент, зачем он и чем ограничен;
# повторы самой надписи на кнопке («Установить», «О программе», «Справка», «Обновить»)
# убраны. Галочка не стирает тексты, а глушит сами события подсказок
# (`QEvent.ToolTip`) фильтром на уровне приложения: выключено — ничего не всплывает
# ни у виджетов, ни у строк таблиц, вёрстка и тексты остаются как были.
class TooltipFilter(QObject):
    """Фильтр событий: пропускает или глушит подсказки всего приложения (§29 A02)."""

    def __init__(self, enabled: bool = True, parent=None):
        super().__init__(parent)
        self.enabled = bool(enabled)

    def eventFilter(self, watched, event):
        if not self.enabled and event.type() == QEvent.Type.ToolTip:
            return True                      # событие съедено — подсказка не показывается
        return super().eventFilter(watched, event)


# §29 A02: подсказки вкладок главного окна (порядок — как `self.tabs.addTab`)
TAB_TOOLTIPS: Tuple[str, ...] = (
    "Установка: перетащите файлы скриптов/плагинов, выберите версию 3ds Max и нажмите «Установить»",
    "Удаление: установленные скрипты (реестр программы и найденное сканом) — выберите и удалите",
    "Окружение Max: рендеры, плагины, мосты, софт и патчи вокруг 3ds Max (только чтение)",
    "Анализ сцены .max: какие плагины нужны сцене и каких не хватает",
    "Проверка: видит ли запущенный 3ds Max отмеченные скрипты и плагины (лог, файлы, мост 3dsmax-mcp)",
    "Оценка системы: потянет ли компьютер 3ds Max и сцену — оценка по справочнику, не гарантия",
)

# §29 D01: ширины колонок таблиц по умолчанию (дальше — мышью, сохраняются в ui_settings.json)
DEFAULT_COLUMN_WIDTHS: Dict[str, Tuple[int, ...]] = {
    ui_settings.TABLE_REPORT: (220, 100, 380, 280),
    ui_settings.TABLE_INSTALLED: (200, 100, 90, 420, 130, 170),
    ui_settings.TABLE_ENV: (210, 110, 150, 90, 90, 380, 190),
    ui_settings.TABLE_SCENE: (220, 140, 110, 170, 320),
    ui_settings.TABLE_HEALTH: (34, 200, 90, 80, 170, 380, 140, 260),
    ui_settings.TABLE_ESTIMATE: (170, 150, 150, 130, 320),
}


class ColumnKeeper(QObject):
    """§29 D01: сохраняет ширины колонок таблицы (после перетаскивания мышью)."""

    SAVE_DELAY_MS = 400                  # пауза после последнего движения мышью

    def __init__(self, table: QTableWidget, key: str, parent=None):
        super().__init__(parent)
        self.table = table
        self.key = str(key)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(self.SAVE_DELAY_MS)
        self._timer.timeout.connect(self.save)
        table.horizontalHeader().sectionResized.connect(self._on_resized)

    def _on_resized(self, *_args) -> None:
        self._timer.start()

    def widths(self) -> List[int]:
        """Текущие ширины колонок таблицы (по индексам)."""
        header = self.table.horizontalHeader()
        return [int(header.sectionSize(index)) for index in range(self.table.columnCount())]

    def save(self) -> bool:
        """Записать ширины в `ui_settings.json` (таблица `key`)."""
        return ui_settings.set_column_widths(self.key, self.widths())


def configure_table_columns(table: QTableWidget, key: str,
                            defaults: Sequence[int] = ()) -> ColumnKeeper:
    """§29 D01: колонки таблицы растягиваются мышью (ширина/перетаскивание) и сохраняются.

    Режим `Interactive` — ширину каждой колонки можно тянуть мышью; последняя колонка
    растягивается на остаток (`stretchLastSection`), поэтому растяжение §20 сохранено,
    а горизонтальная прокрутка появляется, только когда колонки не влезают в окно.
    Сохранённые ширины (`ui_settings.json`, ключ `key`) применяются при запуске.
    """
    header = table.horizontalHeader()
    header.setSectionResizeMode(QHeaderView.Interactive)
    header.setStretchLastSection(True)
    header.setMinimumSectionSize(40)
    saved = ui_settings.column_widths(key)
    fallback = list(defaults) or list(DEFAULT_COLUMN_WIDTHS.get(str(key), ()))
    for index in range(table.columnCount()):
        width = int(saved[index]) if index < len(saved) and saved[index] else 0
        if width <= 0 and index < len(fallback):
            width = int(fallback[index])
        if width > 0:
            table.setColumnWidth(index, width)
    return ColumnKeeper(table, key)

# §24 A01: кнопки «О программе» и «Справка» — визуально как кнопки (рамка, фон, ховер)
INFO_BUTTON_STYLE = (
    "QPushButton {background:#f3f3f3; border:1px solid #9aa0a6; border-radius:4px;"
    " padding:4px 12px; color:#202124;}"
    "QPushButton:hover {background:#e8f0fe; border-color:#3b82f6;}"
    "QPushButton:pressed {background:#d2e3fc;}"
)
# §24 A02: заголовки вкладок окна «О программе» / «Справка»
INFO_TAB_ABOUT = "О программе"
INFO_TAB_HELP = "Справка"

# §32: подписи колонки «Источник» таблицы «Удаление» переехали в ядро
# (`inventory.ORIGIN_OWN_LABEL` / `inventory.ORIGIN_FOREIGN_LABEL`)

# Что принимает очередь: прежние типы + плагины (§9, B15: .dlu, .dlt, .flt; §23, B28: .dlo, .dlr, .dle, .dla, .gup)
QUEUE_EXTENSIONS = ('.ms', '.mcr', '.py', '.dlm', '.dll', '.mzp', '.mse',
                    '.dlu', '.dlt', '.flt', '.dlo', '.dlr', '.dle', '.dla', '.gup')

# --- Один экземпляр программы (§14, B23-остаток): до UAC, чтобы второй запуск не поднимал
#     каскад запросов прав; лок — именованный мьютекс, освобождается при выходе ---
_INSTANCE_LOCK = single_instance.acquire(single_instance.default_name(APP_NAME))
if _INSTANCE_LOCK.already_running:
    single_instance.show_already_running(APP_TITLE)
    sys.exit(0)
if _INSTANCE_LOCK.error:
    print(f"⚠️ Защита от второго экземпляра недоступна: {_INSTANCE_LOCK.error}", file=sys.stderr)
atexit.register(_INSTANCE_LOCK.release)

# --- Права администратора: после проверок, чтобы ошибки зависимостей были видны до UAC ---
run_as_admin()

# --- Конфигурация и пути (§14: каталог данных — профиль пользователя, логи — его подпапка `logs`) ---
APP_DIR = Path(__file__).parent.resolve()
DATA_DIR = log_manager.data_dir()        # %LOCALAPPDATA%\AutoDeploy (или 3DSM_DATA_DIR): реестр, DropToMax
DATA_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR = log_manager.log_dir()          # %LOCALAPPDATA%\AutoDeploy\logs (создаётся при записи)

LOG_FILE = LOG_DIR / "install_log.txt"
DEBUG_LOG_FILE = LOG_DIR / "install_debug.log"
ERROR_LOG_FILE = LOG_DIR / "error_log.txt"
REGISTRY_FILE = DATA_DIR / "registry.json"
SELECTED_VERSION_FILE = DATA_DIR / "version_selection.json"   # §10: выбранная версия Max

# --- Логирование (§14: дописываем, не стираем; ротация по размеру — `log_manager`) ---
def log_message(msg: str, level: str = "INFO"):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{ts}] {level}: {msg}\n"
    print(entry.strip())
    log_manager.append(LOG_FILE, entry)
    log_manager.append(DEBUG_LOG_FILE, entry)

def log_error(msg: str):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{ts}] ERROR: {msg}\n"
    log_manager.append(ERROR_LOG_FILE, entry)

def start_log_session():
    """§14: новая сессия дописывается в логи, старые записи сохраняются (было: `clear_logs()` стирал)."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_manager.append_marker(LOG_FILE, f"НОВАЯ СЕССИЯ: {now}")
    log_manager.append_marker(DEBUG_LOG_FILE, f"НОВАЯ СЕССИЯ: {now}")
    log_manager.append_marker(ERROR_LOG_FILE, f"ERRORS: {now}")

# --- §10 (B16): выбранная пользователем версия 3ds Max — сохраняется между запусками ---
NO_MAX_MESSAGE = "❌ 3ds Max не найден — нажмите «Обновить список версий»"
NO_MAX_DETAIL = ("3ds Max не обнаружен на этом компьютере.\n\n"
                 "Проверьте, что 3ds Max установлен, и нажмите «Обновить список версий» "
                 "(поиск идёт по реестру, списку установленных программ и дискам).")


def load_selected_version() -> Dict[str, Any]:
    """Сохранённый выбор версии Max (`version_selection.json`): `{version, path}` или `{}`."""
    try:
        data = json.loads(SELECTED_VERSION_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save_selected_version(version: str, path: str) -> None:
    """Записать выбор версии Max в `version_selection.json` (ошибка записи не роняет программу)."""
    try:
        SELECTED_VERSION_FILE.write_text(
            json.dumps({"version": str(version), "path": str(path)}, ensure_ascii=False),
            encoding="utf-8")
    except OSError as error:
        print(f"⚠️ Не удалось сохранить выбор версии: {error}", file=sys.stderr)

# --- Работа с реестром установленных компонентов (§8: `registry_store`, атомарная запись) ---
def get_registry() -> Dict[str, Any]:
    return registry_store.load(REGISTRY_FILE)

def save_registry(reg: Dict[str, Any]):
    registry_store.save(REGISTRY_FILE, reg)

def add_to_registry(name: str, ftype: str, path: Path, version: str,
                    paths: Optional[List[Path]] = None, origin: str = registry_store.OWN_ORIGIN):
    """Записать установленное: главный путь + все пути (`Report.dest`) в `registry.json`."""
    return registry_store.add(REGISTRY_FILE, name, ftype, path, version, paths=paths, origin=origin)

def remove_from_registry(key: str):
    return registry_store.remove(REGISTRY_FILE, key)

def is_already_installed(filename: str, version: str) -> bool:
    return registry_store.is_installed(REGISTRY_FILE, filename, version)

# --- Проверка запущенного 3ds Max ---
def is_max_running() -> bool:
    for proc in psutil.process_iter(['name']):
        try:
            name = proc.info['name'].lower()
            if name.startswith("3dsmax") and name.endswith(".exe"):
                return True
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return False

# --- Получение списка логических дисков (§14: реализация — `max_detect.drives`) ---
def get_logical_drives():
    return max_detect.drives()

# --- Детектор версий 3ds Max (§10, B16: универсальный детект — ядро без Qt `max_detect.py`,
#     матрица «внутренний номер ↔ год ↔ битность ↔ пути» — `max_versions.py`) ---
class MaxDetector:
    """Версии 3ds Max на этом компьютере: любое количество, без хардкода годов.

    §10 (B16): реестр (`Autodesk\\3dsMax`, `3dsMaxDesign`, `WOW6432Node`, `Uninstall`),
    `MAX-n:409`, обход дисков (логируемый), пользовательские папки, 32/64-bit, локали,
    пакеты `ApplicationPlugins` — всё в `max_detect.detect_versions`; здесь только кэш.
    """
    _cache: Optional[List[Dict[str, Any]]] = None
    # §14 (B25): слова-ключи — по имени папки установки (не по всему пути), по границе слова
    EXCLUDE_KEYWORDS = max_detect.EXCLUDE_KEYWORDS

    @classmethod
    def _is_valid_max_root(cls, max_root: Path) -> bool:
        """Годная установка Max: есть `3dsmax.exe`, имя папки не отсеяно словом-ключом (B25)."""
        return max_detect.is_valid_max_root(max_root)

    # Внутренний номер версии → год релиза: 12.0 = 3ds Max 2010, 16.0 = 2014, 24.0 = 2022, 26.0 = 2024
    INTERNAL_YEAR_OFFSET = 1998

    @classmethod
    def _to_year(cls, ver: str) -> str:
        """'26.0' → '2024' (внутренний номер), '2024' → '2024' (год), иначе — как есть."""
        return max_detect.internal_to_year(ver)

    @classmethod
    def _user_locale_dir(cls, ver: str) -> Tuple[Path, str]:
        """Папка настроек пользователя и язык (§10: схемы путей — `max_detect.user_locale_dir`):
        `<год> - 64bit` / `- 32bit` / `<год>` / `<внутренний>…`; локаль — три буквы, приоритет ENU."""
        locale_dir, language, _bits = max_detect.user_locale_dir(cls._to_year(ver))
        return locale_dir, language

    @classmethod
    def get_versions(cls, force_refresh: bool = False) -> List[Dict[str, Any]]:
        """§10 (B16): универсальный детект — `max_detect.detect_versions` (реестр `Autodesk\3dsMax`,
        `3dsMaxDesign`, `WOW6432Node`, `Uninstall`, `MAX-n:409`, обход дисков, пользовательские
        папки, 32/64-bit, локали, пакеты `ApplicationPlugins`; любое количество, новые сверху)."""
        if cls._cache is not None and not force_refresh:
            return cls._cache
        cls._cache = max_detect.detect_versions(force_refresh=force_refresh,
                                                log=log_message, log_error=log_error)
        return cls._cache

        # (удалено §10: реестр, Uninstall, обход дисков и удаление дубликатов — в `max_detect.detect_versions`)

# --- Поток для установки (исправлено уведомление) ---
class InstallWorker(QThread):
    progress = Signal(int)
    log = Signal(str)
    report = Signal(str, str, str, bool, str)
    finished = Signal(int)

    def __init__(self, files: List[str], target_version: Dict[str, Any], block_if_running: bool, overwrite_flags: Dict[str, bool],
                 check_compat: bool = True):
        super().__init__()
        self.files = files
        self.target = target_version
        self.target_obj = Target.from_dict(target_version)
        self.block_if_running = block_if_running
        self.overwrite_flags = overwrite_flags
        self.check_compat = check_compat   # §9: анализ совместимости (только предупреждение)

    def _handle_mzp(self, src: Path, max_root: Path, usermacros: Optional[Path], version: str) -> Tuple[bool, List[str]]:
        """Точка совместимости (§7): распаковка MZP перенесена в `MzpInstaller`.

        Возвращает реальный результат распаковки (`ok`, список путей), а не всегда `True`.
        Подпись сохранена, чтобы старые вызовы продолжали работать.
        """
        report = MzpInstaller().install(src, self.target_obj)
        for line in report.logs:
            self.log.emit(line)
        return report.ok, [str(path) for path in report.dest]

    def run(self):
        success_count = 0
        installed_names = []

        scripts_system = self.target.get("scripts")
        plugins_system = self.target.get("plugins")
        usermacros = self.target.get("usermacros")
        startup = self.target.get("startup")
        version = self.target.get("version")

        if not scripts_system:
            self.log.emit("❌ Не найдена папка scripts для выбранной версии!")
            self.finished.emit(0)
            return

        Path(scripts_system).mkdir(parents=True, exist_ok=True)
        if plugins_system:
            Path(plugins_system).mkdir(parents=True, exist_ok=True)
        if usermacros:
            Path(usermacros).mkdir(parents=True, exist_ok=True)

        total = len(self.files)
        for idx, src_path in enumerate(self.files):
            src = Path(src_path)
            if not src.exists():
                self.report.emit(src.name, "неизвестно", "", False, "Файл не найден")
                self.log.emit(f"❌ Файл не найден: {src.name}")
                self.progress.emit(idx + 1)
                continue

            if self.block_if_running and is_max_running():
                # §14 (B26): не молчаливый `break`, а строки отчёта на остаток + фиксация отката
                self._abort_for_running_max(idx, total, success_count, installed_names)
                break

            # Проверка перезаписи: если файл уже установлен, но флаг перезаписи True, то всё равно устанавливаем
            already_installed = is_already_installed(src.name, version)
            if already_installed and not self.overwrite_flags.get(src.name, False):
                self.report.emit(src.name, "пропущено", "", False, "Уже установлено")
                self.log.emit(f"⚠️ Пропущен (уже установлен): {src.name}")
                self.progress.emit(idx + 1)
                continue

            ext = src.suffix.lower()

            # §9: анализ совместимости — только предупреждение, установка НЕ блокируется
            compat_warning = ""
            if self.check_compat:
                verdict = compat.check(src, str(version or ""))
                line = verdict.log_line(src.name)
                if line:
                    self.log.emit(line)
                if verdict.is_warning:
                    compat_warning = verdict.message

            try:
                # §7: выбор обработчика по расширению/содержимому (реестр `HANDLERS`), fallback при ok=False
                result = install_file(src, self.target_obj)
                for line in result.logs:
                    self.log.emit(line)
                if result.ok:
                    if result.registry_type:
                        add_to_registry(src.name, result.registry_type,
                                        result.registry_path or result.dest_dir or src, version,
                                        paths=result.dest)
                    # §8: техническая проверка после установки (файлы, обёртка, Startup, реестр)
                    checked, problems = verify_install(
                        result, self.target_obj,
                        REGISTRY_FILE if result.registry_type else None)
                    if checked:
                        self.report.emit(src.name, result.kind, str(result.dest_dir or ""), True,
                                         compat_warning)
                        success_count += 1
                        installed_names.append(src.name)
                        # §32: памятка «где искать в Max» — в журнал (и в подсказку отчёта)
                        self.log.emit("🧭 " + src.name + ": где искать в Max — "
                                      + installers.where_to_find(src.name))
                    else:
                        reason = "; ".join(problems)
                        self.report.emit(src.name, result.kind, str(result.dest_dir or ""), False,
                                         f"проверка не пройдена: {reason}")
                        self.log.emit(f"❌ Проверка после установки {src.name}: {reason}")
                else:
                    self.report.emit(src.name, ext or result.kind, str(result.dest_dir or ""), False, result.message)
                    self.log.emit(f"❌ Ошибка установки {src.name}: {result.message}")

            except Exception as e:
                self.report.emit(src.name, ext, "", False, str(e))
                self.log.emit(f"❌ Ошибка установки {src.name}: {e}")

            self.progress.emit(idx + 1)

        # ВАЖНО: создаём уведомление всегда, если были успешные установки (включая перезапись)
        if success_count > 0 and startup:
            self._create_notification_script(startup, installed_names)

        self.finished.emit(success_count)

    # §14 (B26): причина в «Отчёте установки» для файлов, до которых не дошли
    ABORT_REASON = "не установлено: 3ds Max запущен — установка прервана"

    def _abort_for_running_max(self, index: int, total: int, success_count: int,
                               installed_names: List[str]):
        """§14 (B26): прерывание при запущенном Max — без молчаливого обрыва.

        На каждый оставшийся файл — строка «Отчёта установки» с причиной, прогресс
        доводится до максимума. Уже установленное до прерывания не откатывается:
        каждый файл установлен целиком и прошёл техпроверку (`verify_install`) —
        это явно фиксируется в «Журнале» (было: `break` без строк и без фиксации).
        """
        remaining = max(total - index, 0)
        self.log.emit(f"⛔ Установка прервана: 3ds Max запущен. "
                      f"Не установлено файлов: {remaining} (с позиции {index + 1} из {total}).")
        for rest_index in range(index, total):
            rest_name = Path(self.files[rest_index]).name
            ext = Path(rest_name).suffix.lower() or "неизвестно"
            self.report.emit(rest_name, ext, "", False, self.ABORT_REASON)
            self.progress.emit(rest_index + 1)
        if success_count > 0:
            names = ", ".join(installed_names)
            self.log.emit(f"ℹ️ Откат не требуется: до прерывания установлено и проверено "
                          f"файлов — {success_count} ({names}); они записаны полностью "
                          f"и остаются в системе.")
        else:
            self.log.emit("ℹ️ До прерывания ничего не установлено — откат не требуется.")
        self.log.emit("ℹ️ Закройте 3ds Max и повторите установку оставшихся файлов.")

    def _create_notification_script(self, startup_dir: Path, installed_files: List[str]):
        """§32: плашка `AutoDeploy_Notification_<ts>.ms` — без `local` верхнего уровня.

        Баг прежней версии (`Compile error: no local declarations at top level: installedFiles`)
        исправлен: текст плашки собирает ядро (`installers.build_notification_script`) — весь
        код в блоке `( … )`, `local` объявлены внутри. Перед записью из `Startup` убираются
        сломанные плашки прежних запусков (`installers.remove_broken_notifications`).
        Текст: «Установлен / обновлён: `<имя>` — искать в Customize → Category AutoDeploy».
        """
        for removed in installers.remove_broken_notifications([self.target_obj]):
            self.log.emit(f"🧹 Удалён сломанный скрипт уведомления: {removed}")
        script_path = installers.write_notification(startup_dir, installed_files)
        if script_path is None:
            self.log.emit(f"⚠️ Не удалось записать скрипт уведомления в {startup_dir}")
            return
        self.log.emit(f"✅ Создан скрипт уведомления: {script_path}")

# --- Окна «О программе» и «Справка» (данные — из app_meta.py) ---
def about_text() -> str:
    """Текст окна «О программе»: название, версия и автор — из app_meta.py."""
    return "\n".join([
        APP_TITLE,
        "",
        f"Версия: {APP_VERSION}",
        f"Автор: {APP_AUTHOR}",
        f"Код программы: {APP_NAME}",
        "",
        "Установка и развёртывание скриптов в 3ds Max.",
    ])


def help_text() -> str:
    """Текст окна «Справка»: назначение программы и основные действия."""
    return "\n".join([
        f"{APP_TITLE} — справка",
        "",
        "Назначение: установка и развёртывание скриптов в 3ds Max.",
        "",
        "Терминология: «скрипты» — общее название для скриптов, плагинов, макросов,",
        "архивов и всего остального, что устанавливает программа.",
        "",
        "Вкладка «Установка» (скрипты в 3ds Max):",
        "1. Перетащите файлы (" + ", ".join(QUEUE_EXTENSIONS) + ") в верхнюю область вкладки",
        "   «Установка» или нажмите на неё и выберите файлы.",
        "2. Выберите версию 3ds Max в списке «Версия 3ds Max».",
        "3. При необходимости включите «Блок если Max запущен» — пока 3ds Max открыт,",
        "   установка не идёт.",
        "4. Нажмите «Установить». Результат по каждому файлу — в таблице «Отчёт установки».",
        "   Очередь, отчёт и таблицы растягиваются мышью (у таблиц есть прокрутка).",
        "5. Где искать установленное в Max — строка «🧭 … где искать в Max» в журнале и",
        "   подсказка у строки отчёта: .ms/.mse/.py → Customize → Customize User Interface →",
        "   Category «AutoDeploy» (наша .mcr-обёртка), плагины (.dlu/.dlt/.flt…) → Customize →",
        "   Plug-in Manager (или Utilities). При запуске Max один раз покажется плашка",
        "   «Установлен / обновлён: <имя> — искать в Customize → Category AutoDeploy».",
        "",
        "Вкладка «Удаление» (установленные скрипты):",
        "1. Таблица «Установленные скрипты»: свои (записи реестра программы) и найденные",
        "   сканом по стандартным папкам 3ds Max с пометкой «вне программы (вручную)».",
        "   Счётчики (сколько своих / чужих) — в строке над таблицей.",
        "   Фильтры: «Показать» (все / только своё / только чужое), «Версия Max», «Тип»,",
        "   поиск по имени и пути; сортировка: имя, тип, версия Max, дата, источник.",
        "2. «Обновить» — перечитать реестр и просканировать стандартные папки Max.",
        "3. «Удалить выбранное» удаляет выбранные компоненты: файлы, .mcr-обёртки,",
        "   Startup-скрипты и записи реестра. Для установленного вручную — предупреждение и",
        "   попытка найти/удалить по стандартным путям и имени (вычищено может быть не всё).",
        "   При запущенном 3ds Max удаление заблокировано — закройте Max.",
        "",
        "Журнал — один на все вкладки: он внизу главного окна; границу журнала можно",
        "потянуть мышью (сплиттер), текст прокручивается.",
        "",
        "Вкладка «Окружение Max» (что стоит вокруг 3ds Max):",
        "  • рендеры (V-Ray, Corona, Chaos Vantage, Arnold/MAXtoA, Redshift, Octane, FStorm),",
        "    плагины и пакеты, мосты (Chaos Cosmos, Substance 3D, Quixel Bridge, HDR Light",
        "    Studio, DirectConnect / Revit / Inventor), вспомогательный софт (Chaos License",
        "    Server, Unified Login, Backburner), патчи 3ds Max (SP5/SP6 и т.п.);",
        "  • источники: список установленных программ Windows (Uninstall), известные папки",
        "    вендоров (Program Files\\Chaos Group\\V-Ray и т.п.), пакеты ApplicationPlugins",
        "    (PackageContents.xml); скан только читает — ничего не устанавливает и не меняет;",
        "  • «🎯 Версия Max для скана»: «Вся система» или выбранная версия — тогда остаются",
        "    компоненты этой версии и общие для системы (Vantage, Deadline, Cosmos…);",
        "  • фильтр: поиск (имя/вендор/путь) и тип; сортировка: тип → имя, вендор → имя, имя,",
        "    версия; в сводке — сколько показано из найденного;",
        "  • «🔄 Обновить окружение» — пересканировать; «💾 Экспорт отчёта» — сохранить",
        "    список в .txt или .json (перенос на другой ПК, оценка чужого компьютера);",
        "  • это не скан установленных скриптов в папках Max (он — на вкладке «Удаление»);",
        "    сама 3ds Max и посторонние программы в список не попадают.",
        "",
        "Вкладка «Анализ сцены» (что нужно сцене .max):",
        "  • «Выбрать .max» → «Проверить сцену» (закрытая сцена): программа находит MaxFind.exe",
        "    в папке 3ds Max и разбирает файл сцены офлайн — список «Used Plug-Ins» (имена DLL",
        "    плагинов, которые использует сцена) и сводку (число узлов); Max НЕ запускается и",
        "    сцена не сохраняется; 3dsmaxbatch.exe не используется (без лицензии он не работает);",
        "  • каждой сцене — свой вердикт по плагину: «есть в Max» (файл в plugins/stdplugs),",
        "    «не хватает», «стоит для другой версии Max», «стоит, но не загружен»;",
        "  • «🧿 Открытая сцена (мост)» — спросить запущенный 3ds Max через мост 3dsmax-mcp:",
        "    SceneMissingPlugIns (чего не хватает) + pluginManager (что стоит) + узлы и классы;",
        "    путь из поля не нужен — сцена, открытая в Max, берётся из моста;",
        "  • «Сравнивать с установленным» — сверка с «Окружением Max» и папками plugins/stdplugs;",
        "  • нет 3ds Max или нет MaxFind.exe — понятное сообщение «MaxFind не найден — анализ",
        "    сцены невозможен» (без падений); мост недоступен — «мост 3dsmax-mcp недоступен»;",
        "  • если в Max открыта ДРУГАЯ сцена — программа спрашивает: анализировать открытую",
        "    (мост), открыть выбранную в Max, открыть её в MaxFind.exe или разобрать офлайн.",
        "",
        "Вкладка «Проверка работоспособности» (3ds Max должен быть ЗАПУЩЕН):",
        "  • 1) запустите 3ds Max; 2) отметьте скрипты (или «Выбрать все»); 3) «Проверить отмеченные»;",
        "  • таблица показывает, откуда взят компонент: «Своё/чужое» (запись реестра программы",
        "    или установлено вручную) и «Где искал (путь)» — путь, по которому его нашли;",
        "    это реестр программы (registry.json) + скан стандартных папок 3ds Max;",
        "  • фильтр: «Показать» (все / только своё / только чужое), «Тип», поиск по имени/пути;",
        "    сортировка: имя, тип, версия 3ds Max, своё/чужое;",
        "  • «🎯 Версия Max (лог)» — какой лог смотреть: как при установке (выбранная версия),",
        "    все версии (любой лог Max) или конкретная версия;",
        "  • проверяется: процесс 3dsmax.exe, лог Max (…\\Network\\Max.log), файлы на диске,",
        "    мост 3dsmax-mcp (если запущенный Max его поднял): плагин — по классам Max",
        "    (list_max_classes), макросы и скрипты — по списку макросов Max (macros.list());",
        "  • статусы: «загружен» (имя есть в логе Max, или плагин/макрос «виден в 3ds Max» через мост),",
        "    «не видно» (Max запущен, имени в логе нет), «файлы на месте» (Max не запущен),",
        "    «нужна визуальная проверка» (макросы/Startup/скрипты), «файлы не найдены»;",
        "  • это обратная сторона блокировки установки: установка и удаление требуют закрытого Max,",
        "    а проверка — запущенного; автоматическая техпроверка после установки остаётся как была.",
        "",
        "Вкладка «Оценка системы» (потянет ли компьютер 3ds Max; это оценка, не гарантия):",
        "  • железо читается только на чтение: ОС и сборка, RAM, CPU (ядра/потоки), видеокарта",
        "    (реестр Windows: модель и VRAM; виртуальные адаптеры RDP/зеркал отбрасываются),",
        "    свободное место на дисках; кнопка «Обновить железо» перечитывает данные;",
        "  • «Версия 3ds Max» → «Оценить систему»: вердикт «потянет / на пределе / не потянет /",
        "    нет данных» и таблица «Параметр / Требуется / Есть / Оценка / Примечание»;",
        "  • требования — справочник system_requirements.json (документация Autodesk по версиям;",
        "    онлайн-сверка не выполнялась — пометка «по документации»); версии 2015–2020 и",
        "    2025–2027 добавлены как оценка по аналогии (пометка «оценка» в вердикте:",
        "    «требования: оценка»); версии нет в справочнике — честно «нет данных»;",
        "    порог по числу ядер CPU — оценка (Autodesk число ядер не задаёт);",
        "  • «Оценить сцену» — по последнему результату вкладки «Анализ сцены» (узлы, классы",
        "    объектов, недостающие плагины): класс нагрузки (лёгкая / средняя / тяжёлая) и ориентир",
        "    по оперативной памяти; анализа сцены нет — «недостаточно данных»; это эвристика, а не",
        "    замер потребления памяти.",
        "",
        "Проверка совместимости (предупреждение, не запрет):",
        "  • у пакета читается PackageContents.xml (SeriesMin/SeriesMax) и сравнивается",
        "    с выбранной версией 3ds Max;",
        "  • у .ms/.mse — эвристика: maxVersion() в скрипте и упоминание года Max;",
        "  • у плагина без PackageContents.xml — общее предупреждение;",
        "  • предупреждение попадает в «Журнал» и в «Отчёт установки» (⚠️ рядом с «Успешно»),",
        "    установка при этом продолжается. Флажок «Проверять совместимость» отключает",
        "    проверку целиком.",
        "",
        "Куда устанавливается:",
        "  • .ms, .mse — в папку scripts выбранной версии 3ds Max (+ .mcr-обёртка в usermacros);",
        "  • .py — в scripts + .mcr-обёртка в usermacros (макрос «<имя>_py», категория",
        "    AutoDeploy): вызывает python.ExecuteFile — .py в 3ds Max запускает Python-хост,",
        "    а не fileIn;",
        "  • .mcr — в usermacros;",
        "  • .dll, .dlm — в plugins;",
        "  • .dlu, .dlt, .flt, .dlo, .dlr, .dle, .dla, .gup — в plugins; если рядом есть",
        "    PackageContents.xml — пакет целиком ставится в ApplicationPlugins",
        "    (ProgramData → Program Files → %APPDATA%); .gup — плагины GUP 3ds Max;",
        "  • .mzp — распаковка по папкам архива (scripts, plugins, macroscripts, ui, ...).",
        "",
        "Перетаскивание в окно 3ds Max:",
        "  • «Подготовить перетаскивание в Max» копирует файлы очереди (.ms, .mcr, .mzp)",
        "    в папку %LOCALAPPDATA%\\AutoDeploy\\DropToMax и открывает её: перетащите файл",
        "    в окно 3ds Max вручную. Программа перетаскивание не эмулирует — надёжного",
        "    программного способа бросить файл в окно Max нет.",
        "",
        "Прочее:",
        "  • «Обновить» — обновить таблицу «Установленные скрипты» и повторно просканировать",
        "    стандартные папки 3ds Max;",
        "  • «Обновить список версий» — повторный поиск установленных версий 3ds Max;",
        "  • версии 3ds Max определяются по реестру, списку установленных программ и обходу",
        "    дисков: любое количество версий (старые до 2013 и новые, 32/64-bit, разные языки),",
        "    список — новые сверху; выбранная версия запоминается;",
        "  • «Открыть папку скриптов» — открыть папку scripts выбранной версии;",
        "  • логи: %LOCALAPPDATA%\\AutoDeploy\\logs (install_log.txt, install_debug.log,",
        "    error_log.txt); реестр установок и DropToMax: %LOCALAPPDATA%\\AutoDeploy;",
        "    каталог данных можно перенести переменной окружения 3DSM_DATA_DIR;",
        "  • логи при перезапуске не стираются: сессия дописывается, старые файлы ротируются",
        "    (3 архивные копии по 1 МБ);",
        "  • второй экземпляр программы не запускается — показывается сообщение;",
        "  • внизу главного окна — футер: название, код, версия и автор (из app_meta.py);",
        "  • шапка окна — две строки: сверху справа — галочка «Показывать подсказки» и две",
        "    кнопки «О программе» и «Справка» (открывают одно окно с двумя вкладками;",
        "    «Справка» открывается ещё и по F1), ниже — 6 вкладок на всю ширину окна;",
        "  • подсказки (tooltip) — по делу: при наведении мыши на кнопки, поля, фильтры,",
        "    вкладки и таблицы; настройка сохраняется (ui_settings.json);",
        "    снята галочка — подсказки не показываются;",
        "  • ширину колонок во всех таблицах можно менять мышью (потянуть границу в заголовке);",
        "    ширины сохраняются и применяются при следующем запуске.",
        "",
        "Фильтры и сортировка (одинаково во всех шести вкладках):",
        "  • над каждой таблицей — одна строка: «🔎 Поиск» (слева, растягивается), затем",
        "    комбобоксы-фильтры вкладки, последними — «Сортировка» и кнопка направления ↑/↓;",
        "  • фильтры у вкладок свои: «Установка» — тип и статус «Отчёта установки»;",
        "    «Удаление» — своё/чужое, версия Max, тип; «Окружение Max» — версия Max, тип;",
        "    «Анализ сцены» — статус (вердикт) и тип (плагин/утилита/фильтр/gup);",
        "    «Проверка работоспособности» — какой лог смотреть, своё/чужое, тип;",
        "    «Оценка системы» — оценка (в норме / на пределе / не потянет / нет данных);",
        "  • сортировка — по клику на заголовок столбца: первый клик — по возрастанию,",
        "    повторный — по убыванию, в заголовке стрелка ▲/▼; числа, версии и даты",
        "    сравниваются по смыслу («10» после «9», «6.10» после «6.9»), а не строкой;",
        "  • выпадающая «Сортировка» и клик по заголовку не конфликтуют: главнее тот выбор,",
        "    что сделан последним; выбранная сортировка и направление запоминаются",
        "    (ui_settings.json) и применяются при следующем запуске;",
        "  • счётчики «показано: N из M» — в строке-сводке вкладки.",
        "",
        "Перетаскивание файлов в окно программы:",
        "  • файлы из Проводника можно перетащить прямо в окно программы — даже когда она",
        "    запущена от администратора (UAC): программа разрешает окну принимать сообщения",
        "    оболочки Windows (WM_DROPFILES, WM_COPYDATA, 0x0049 — обход UIPI), забирает пути",
        "    файлов и ставит их в очередь так же, как кнопка выбора файлов;",
        "  • кнопка выбора файлов (клик по области «Перетащите файлы») работает как раньше.",
        "",
        "Горячие клавиши:",
        "  F1 — эта справка.",
        "",
        f"Версия программы: {APP_VERSION}",
    ])


class InfoDialog(QDialog):
    """Окно «О программе» и «Справка» — две вкладки и кнопка «Закрыть» (§24 A02).

    Вкладки «О программе» и «Справка» в одном окне; заголовок окна — по активной
    вкладке: «О программе — <название>» / «Справка — <название>» (данные — из
    app_meta.py). Открывается на нужной вкладке: `InfoDialog(parent, tab=0)` —
    «О программе», `tab=1` — «Справка».
    """

    def __init__(self, parent=None, tab: int = 0):
        super().__init__(parent)
        self.resize(680, 560)
        layout = QVBoxLayout(self)
        self.info_tabs = QTabWidget(self)
        self.about_view = QTextEdit(self)
        self.about_view.setReadOnly(True)
        self.about_view.setPlainText(about_text())
        self.help_view = QTextEdit(self)
        self.help_view.setReadOnly(True)
        self.help_view.setPlainText(help_text())
        self.info_tabs.addTab(self.about_view, INFO_TAB_ABOUT)
        self.info_tabs.addTab(self.help_view, INFO_TAB_HELP)
        self.info_tabs.currentChanged.connect(self._update_title)
        layout.addWidget(self.info_tabs)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText("Закрыть")
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.info_tabs.setCurrentIndex(1 if int(tab) else 0)
        self._update_title()

    def _update_title(self, _index: int = -1) -> None:
        """Заголовок окна — по активной вкладке (как у прежних отдельных окон)."""
        name = self.info_tabs.tabText(self.info_tabs.currentIndex())
        self.setWindowTitle(f"{name} — {APP_TITLE}")


def build_about_dialog(parent=None) -> QDialog:
    """Собрать окно «О программе» (вкладка «О программе»; заголовок — из app_meta.py)."""
    return InfoDialog(parent, tab=0)


def build_help_dialog(parent=None) -> QDialog:
    """Собрать окно «Справка» (вкладка «Справка»; заголовок — из app_meta.py)."""
    return InfoDialog(parent, tab=1)


# --- §12 (B18) / §32: анализ сцены .max в отдельном потоке (MaxFind/мост — не мгновенно) ---
class SceneAnalysisWorker(QThread):
    """Запускает `scene_analysis.analyze_scene` (или `analyze_open_scene`) вне UI-потока.

    §32: `open_scene=True` — «анализировать открытую сцену»: сцена берётся из моста
    `3dsmax-mcp`, путь из поля интерфейса не нужен (Max отвечает через мост).
    """

    finished_result = Signal(object)
    log = Signal(str)

    def __init__(self, scene_path: str, max_version: str = "", compare: bool = True,
                 open_scene: bool = False):
        super().__init__()
        self.scene_path = scene_path
        self.max_version = max_version
        self.compare = compare
        self.open_scene = bool(open_scene)
        self.result: Optional[scene_analysis.SceneAnalysisResult] = None

    def run(self):
        try:
            if self.open_scene:
                self.result = scene_analysis.analyze_open_scene(
                    compare=self.compare, max_version=self.max_version, log=self.log.emit)
            else:
                self.result = scene_analysis.analyze_scene(
                    self.scene_path, max_version=self.max_version, compare=self.compare,
                    log=self.log.emit)
        except Exception as error:                 # анализ не должен ронять окно
            self.result = scene_analysis.SceneAnalysisResult(
                scene=str(self.scene_path), status=scene_analysis.STATUS_ERROR,
                message=str(error))
        self.finished_result.emit(self.result)


# --- Главное окно (возвращён диалог перезаписи) ---
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        # Заголовок — из app_meta.py; пометка администратора, как и раньше
        admin_note = " (Администратор)" if is_admin() else ""
        self.setWindowTitle(f"{APP_TITLE}{admin_note}")
        self.resize(1100, 900)
        # §29: подсказки (настройка из ui_settings.json) и хранители ширин колонок
        self._tooltips_enabled = ui_settings.tooltips_enabled()
        self._column_keepers: Dict[str, ColumnKeeper] = {}
        self._tooltip_filter: Optional[TooltipFilter] = None
        self.setup_ui()
        # §29 A02: фильтр событий подсказок — на всё приложение (выключатель галочкой)
        app = QApplication.instance()
        if app is not None:
            self._tooltip_filter = TooltipFilter(self._tooltips_enabled, self)
            app.installEventFilter(self._tooltip_filter)
        self.load_versions()
        self.refresh_estimate_versions()      # §13 (B20): список версий для «Оценки системы»
        self.refresh_installed_table()
        self.refresh_environment_table()      # §11 (B19): вкладка «Окружение Max»
        self.refresh_health_table()           # §12: вкладка «Проверка работоспособности»
        self.refresh_system_estimate()        # §13 (B20): железо для вкладки «Оценка системы»
        self.run_system_estimate(verbose=False)   # §13: сразу показать оценку выбранной версии
        self.timer = QTimer()
        self.timer.timeout.connect(self.check_max_state)
        self.timer.start(1000)
        start_log_session()
        log_message("Программа запущена с правами администратора", "SYSTEM")
        self.check_max_state()
        self.worker: Optional[InstallWorker] = None
        # §33 B01: приём файлов из Проводника (обход UIPI) — как только окно создано
        self._drag_drop_ready = False
        QTimer.singleShot(0, self.setup_drag_and_drop)

    def setup_ui(self):
        # --- §30: меню QMenuBar убрано — «О программе»/«Справка» открываются кнопками
        #     в шапке справа; F1 остаётся горячей клавишей (QAction на окне, без полосы меню) ---
        self.action_help = QAction("Справка", self)
        self.action_help.setShortcut(QKeySequence("F1"))
        self.action_help.triggered.connect(self.show_help)
        self.addAction(self.action_help)

        central = QWidget()
        self.setCentralWidget(central)
        # §20 A01: вкладки «Установка» и «Удаление» разделены; журнал — один, внизу окна
        root_layout = QVBoxLayout(central)
        # §30: шапка — две строки. Верхняя: справа галочка «Показывать подсказки» (§29) и
        # кнопки «О программе»/«Справка» (§24, визуально как кнопки); нижняя: полоса 6 вкладок
        # на всю ширину. Раньше они были corner-виджетом вкладок и отнимали у полосы ширину —
        # последняя вкладка обрезалась.
        header = QWidget()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 4, 0)
        header_layout.setSpacing(6)
        header_layout.addStretch()
        self.chk_tooltips = QCheckBox("Показывать подсказки")
        self.chk_tooltips.setChecked(self._tooltips_enabled)
        self.chk_tooltips.setToolTip("Вкл/выкл подсказки при наведении мыши; настройка сохраняется")
        self.chk_tooltips.toggled.connect(self.on_tooltips_toggled)
        header_layout.addWidget(self.chk_tooltips)
        self.btn_about = QPushButton("О программе")
        self.btn_about.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_about.setStyleSheet(INFO_BUTTON_STYLE)
        self.btn_about.clicked.connect(self.show_about)
        self.btn_help = QPushButton("Справка")
        self.btn_help.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_help.setStyleSheet(INFO_BUTTON_STYLE)
        self.btn_help.clicked.connect(self.show_help)
        header_layout.addWidget(self.btn_about)
        header_layout.addWidget(self.btn_help)
        root_layout.addWidget(header)
        self.main_splitter = QSplitter(Qt.Orientation.Vertical)
        self.main_splitter.setChildrenCollapsible(False)
        root_layout.addWidget(self.main_splitter)
        self.tabs = QTabWidget()
        self.main_splitter.addWidget(self.tabs)
        # §20: футер — название, код, версия и автор только из app_meta.py (без литералов)
        self.footer = QLabel(f"{APP_TITLE} · {APP_NAME} · версия {APP_VERSION} · автор {APP_AUTHOR}")
        self.footer.setStyleSheet("color:#555; padding:2px;")
        root_layout.addWidget(self.footer)

        # --- §20 A01/A02: вкладка «Установка» — файлы, очередь, версия, отчёт ---
        install_page = QWidget()
        main_layout = QVBoxLayout(install_page)
        self.tabs.addTab(install_page, "📥 Установка")

        self.drop = QLabel("📥 Перетащите файлы\n(" + ", ".join(QUEUE_EXTENSIONS) + ")\n\n💡 Если перетаскивание не работает, нажмите сюда для выбора файлов")
        self.drop.setAlignment(Qt.AlignCenter)
        self.drop.setMinimumHeight(90)
        self.drop.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.drop.setStyleSheet("QLabel{border:2px dashed #888;padding:14px;background:#f5f5f5;}")
        self.drop.mousePressEvent = self.browse_via_label
        main_layout.addWidget(self.drop)
        self.setAcceptDrops(True)

        self.list = QListWidget()
        self.list.setMinimumHeight(80)
        self.list.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        main_layout.addWidget(QLabel("📋 Очередь:"))
        main_layout.addWidget(self.list, 1)

        self.max_status = QLabel("⏳ Проверка...")
        self.max_status.setStyleSheet("font-weight:bold; color:#555;")
        self.max_status.setToolTip("Запущен ли 3ds Max сейчас — обновляется каждую секунду")
        main_layout.addWidget(self.max_status)

        row = QHBoxLayout()
        self.ver = QComboBox()
        # §10: выбранная версия запоминается (между обновлениями списка и запусками программы)
        self.ver.currentIndexChanged.connect(self._remember_version_selection)
        self.ver.setToolTip("Версия 3ds Max, в папки которой ставится очередь; выбор запоминается")
        row.addWidget(QLabel("🎯 Версия 3ds Max:"))
        row.addWidget(self.ver)
        row.addStretch()
        self.chk_max = QCheckBox("🛑 Блок если Max запущен")
        self.chk_max.setChecked(True)
        self.chk_max.setToolTip("Не даёт установить/удалить, пока открыт 3ds Max (файлы могут быть заняты)")
        row.addWidget(self.chk_max)
        self.btn_deploy = QPushButton("🚀 Установить")
        self.btn_deploy.setEnabled(False)
        self.btn_deploy.setStyleSheet("QPushButton{background:#4CAF50;color:white;padding:8px;}")
        self.btn_deploy.clicked.connect(self.start_deploy)
        row.addWidget(self.btn_deploy)
        main_layout.addLayout(row)

        btn_row = QHBoxLayout()
        btn_scan = QPushButton("🔍 Обновить список версий")
        btn_scan.setToolTip("Найти установленные версии 3ds Max заново: реестр, список программ, диски")
        btn_scan.clicked.connect(lambda: self.load_versions(force_refresh=True, interactive=True))
        btn_row.addWidget(btn_scan)
        btn_folder = QPushButton("📁 Открыть папку скриптов")
        btn_folder.clicked.connect(self.open_folder)
        btn_row.addWidget(btn_folder)
        # §9: минимальный drag-and-drop в окно Max — подготовить папку и открыть её
        self.btn_dropmax = QPushButton("📂 Подготовить перетаскивание в Max")
        self.btn_dropmax.setToolTip("Скопировать файлы в папку и открыть её — перетащите в окно Max вручную")
        self.btn_dropmax.clicked.connect(self.prepare_drop_to_max)
        btn_row.addWidget(self.btn_dropmax)
        btn_row.addStretch()
        # §9: анализ совместимости (предупреждение, установку не блокирует)
        self.chk_compat = QCheckBox("🔎 Проверять совместимость")
        self.chk_compat.setChecked(True)
        self.chk_compat.setToolTip("Предупреждать, если скрипт заявлен под другую версию "
                                   "(не блокирует установку)")
        btn_row.addWidget(self.chk_compat)
        main_layout.addLayout(btn_row)

        self.prog = QProgressBar()
        main_layout.addWidget(self.prog)

        main_layout.addWidget(QLabel("📊 Отчёт установки:"))
        report_buttons = QHBoxLayout()
        self.btn_clear_report = QPushButton("🗑 Очистить отчёт")
        self.btn_clear_report.clicked.connect(self.clear_report_table)
        report_buttons.addWidget(self.btn_clear_report)
        report_buttons.addStretch()
        main_layout.addLayout(report_buttons)

        # §33 A01: единая панель фильтров «Отчёта установки»: поиск → тип → статус → сортировка
        self.report_bar = ui_widgets.FilterBar()
        self.report_search = self.report_bar.set_search(
            "файл, куда установлено…", "Поиск по имени файла, папке установки и статусу")
        self.report_kind = self.report_bar.add_filter(
            "Тип:", [("все типы", "")], "Фильтр по типу установленного файла (.ms, .dll, .mzp…)")
        self.report_status = self.report_bar.add_filter(
            "Статус:", [("все статусы", "")], "Фильтр по результату установки: успешно, пропущено, ошибка")
        self.report_sort = self.report_bar.add_sort(
            [(ui_widgets.REPORT_SORT_LABELS[key], key) for key in ui_widgets.REPORT_SORT_KEYS],
            "Сортировка «Отчёта установки»: файл, тип, куда установлено, статус")
        main_layout.addWidget(self.report_bar)

        self.report_table = QTableWidget()
        self.report_table.setColumnCount(4)
        self.report_table.setHorizontalHeaderLabels(["Файл", "Тип", "Куда установлено", "Статус"])
        # §29 D01: колонки тянутся мышью, ширины сохраняются
        self._column_keepers[ui_settings.TABLE_REPORT] = configure_table_columns(
            self.report_table, ui_settings.TABLE_REPORT)
        self.report_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        _stretch_table(self.report_table, 150)
        main_layout.addWidget(self.report_table, 2)
        # §33 A02: сортировка по клику на заголовок + согласование с панелью фильтров
        self._report_rows: List[Dict[str, Any]] = []
        self.report_header = ui_widgets.HeaderSort(self.report_table, ui_widgets.REPORT_SORT_KEYS)
        self._wire_filter_bar(self.report_bar, self.report_header, self.apply_report_filters,
                              ui_settings.TABLE_REPORT)

        # --- §20 A01: вкладка «Удаление» — установленные скрипты, скан, счётчики ---
        delete_page = QWidget()
        delete_layout = QVBoxLayout(delete_page)
        self.tabs.addTab(delete_page, "🗑 Удаление")
        self.installed_summary = QLabel("📦 Установленные скрипты: таблица ещё не обновлялась")
        self.installed_summary.setWordWrap(True)
        self.installed_summary.setToolTip("Сколько компонентов найдено: своих (реестр программы) "
                                          "и вне программы (скан папок 3ds Max)")
        delete_layout.addWidget(self.installed_summary)
        tbl_btn_layout = QHBoxLayout()
        self.btn_refresh_table = QPushButton("🔄 Обновить")
        self.btn_refresh_table.setToolTip("Перечитать реестр программы и просканировать "
                                          "стандартные папки 3ds Max")
        self.btn_refresh_table.clicked.connect(self.refresh_installed_table)
        self.btn_delete_selected = QPushButton("❌ Удалить выбранное")
        self.btn_delete_selected.setToolTip("Удалить отмеченные компоненты: файлы, .mcr-обёртки, "
                                            "Startup-скрипты и записи реестра")
        self.btn_delete_selected.clicked.connect(self.delete_selected)
        tbl_btn_layout.addWidget(self.btn_refresh_table)
        tbl_btn_layout.addWidget(self.btn_delete_selected)
        tbl_btn_layout.addStretch()
        delete_layout.addLayout(tbl_btn_layout)

        # §32 C01 / §33 A01: единая панель фильтров «Удаления»:
        # поиск → своё/чужое → версия Max → тип → сортировка (↑/↓)
        self.del_bar = ui_widgets.FilterBar()
        self.del_search = self.del_bar.set_search(
            "имя, путь…", "Поиск по имени и пути установленного компонента")
        self.del_origin = self.del_bar.add_filter(
            "Показать:", [("все", ""), ("только своё", inventory.ORIGIN_OWN),
                          ("только чужое", inventory.ORIGIN_FOREIGN)],
            "Фильтр «своё / чужое»: запись реестра программы или найденное сканом папок 3ds Max")
        self.del_version = self.del_bar.add_filter(
            "Max:", [("все версии", "")],
            "Фильтр по версии 3ds Max, в чьих папках лежит компонент")
        self.del_kind = self.del_bar.add_filter(
            "Тип:", [("все типы", "")],
            "Фильтр по типу компонента: скрипт, плагин, макрос, Startup, пакет, тип записи реестра")
        self.del_sort = self.del_bar.add_sort(
            [(inventory.SORT_LABELS.get(sort_key, sort_key), sort_key)
             for sort_key in inventory.SORT_KEYS],
            "Сортировка: имя, тип, версия Max, дата, источник")
        delete_layout.addWidget(self.del_bar)

        self.installed_table = QTableWidget()
        self.installed_table.setColumnCount(6)
        self.installed_table.setHorizontalHeaderLabels(
            ["Имя", "Тип", "Версия Max", "Путь", "Дата", "Источник"])
        # §29 D01: колонки тянутся мышью, ширины сохраняются
        self._column_keepers[ui_settings.TABLE_INSTALLED] = configure_table_columns(
            self.installed_table, ui_settings.TABLE_INSTALLED)
        self.installed_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.installed_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        _stretch_table(self.installed_table, 180)
        delete_layout.addWidget(self.installed_table, 1)
        # §33 A02: сортировка по заголовку (столбец «Путь» — без ключа сортировки)
        self.installed_header = ui_widgets.HeaderSort(self.installed_table, [
            inventory.SORT_NAME, inventory.SORT_KIND, inventory.SORT_VERSION, None,
            inventory.SORT_DATE, inventory.SORT_ORIGIN])
        self._wire_filter_bar(self.del_bar, self.installed_header, self.apply_installed_filters,
                              ui_settings.TABLE_INSTALLED)
        # §32 C01: все строки (до фильтров) и счётчики для сводки вкладки «Удаление»
        self._installed_rows: List[inventory.InstalledRow] = []
        self._installed_registry_count = 0
        self._installed_targets_count = 0

        # --- §20 A01/A02: журнал — один на все вкладки, внизу окна, в сплиттере ---
        log_panel = QWidget()
        log_layout = QVBoxLayout(log_panel)
        log_layout.setContentsMargins(0, 4, 0, 0)
        log_layout.addWidget(QLabel("📜 Журнал (общий для всех вкладок):"))
        self.log_view = QTextEdit()
        self.log_view.setToolTip("Границу журнала можно потянуть мышью (сплиттер); текст прокручивается")
        self.log_view.setReadOnly(True)
        self.log_view.setMinimumHeight(90)
        self.log_view.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        log_layout.addWidget(self.log_view, 1)
        self.main_splitter.addWidget(log_panel)
        self.main_splitter.setStretchFactor(0, 4)
        self.main_splitter.setStretchFactor(1, 1)
        self.main_splitter.setSizes([620, 160])

        # --- §11 (B19) / §20 A03: «Окружение Max» — фильтры, сортировка, выбор версии ---
        env_page = QWidget()
        env_layout = QVBoxLayout(env_page)
        self.env_summary = QLabel("🌍 Окружение 3ds Max: скан ещё не выполнялся")
        self.env_summary.setWordWrap(True)
        env_layout.addWidget(self.env_summary)

        # §33 A01 / §20 A03: единая панель фильтров «Окружения Max»:
        # поиск → версия Max → тип → сортировка (↑/↓)
        self.env_bar = ui_widgets.FilterBar()
        self.env_search = self.env_bar.set_search("имя, вендор, путь…",
                                                  "Поиск по имени, вендору и пути")
        self.env_version = self.env_bar.add_filter(
            "Max:", [(environment_scan.SYSTEM_VERSION_LABEL, "")],
            "Скан окружения для выбранной версии 3ds Max или для всей системы")
        self.env_version.currentIndexChanged.connect(self.on_env_scan_changed)
        self.env_kind = self.env_bar.add_filter(
            "Тип:", [("все типы", "")] + [(environment_scan.KIND_LABELS.get(kind, kind), kind)
                                          for kind in environment_scan.KIND_ORDER],
            "Фильтр по типу компонента")
        self.env_sort = self.env_bar.add_sort(
            [(environment_scan.SORT_LABELS.get(sort_key, sort_key), sort_key)
             for sort_key in environment_scan.SORT_KEYS],
            "Сортировка: по типу, вендору, имени, версии или версии 3ds Max")
        env_layout.addWidget(self.env_bar)

        env_buttons = QHBoxLayout()
        self.btn_env_refresh = QPushButton("🔄 Обновить окружение")
        self.btn_env_refresh.setToolTip("Пересканировать список установленных программ, "
                                        "папки вендоров и ApplicationPlugins (только чтение)")
        self.btn_env_refresh.clicked.connect(
            lambda: self.refresh_environment_table(verbose=True))
        env_buttons.addWidget(self.btn_env_refresh)
        self.btn_env_export = QPushButton("💾 Экспорт отчёта (txt/json)")
        self.btn_env_export.setToolTip("Сохранить отчёт «Окружение Max» — для переноса на другой "
                                       "компьютер или оценки чужого ПК")
        self.btn_env_export.clicked.connect(self.export_environment_report)
        env_buttons.addWidget(self.btn_env_export)
        env_buttons.addStretch()
        env_layout.addLayout(env_buttons)

        self.env_table = QTableWidget()
        self.env_table.setColumnCount(len(ENV_COLUMNS))
        self.env_table.setHorizontalHeaderLabels(ENV_COLUMNS)
        # §29 D01: колонки тянутся мышью, ширины сохраняются
        self._column_keepers[ui_settings.TABLE_ENV] = configure_table_columns(
            self.env_table, ui_settings.TABLE_ENV)
        self.env_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.env_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        _stretch_table(self.env_table, 200)
        env_layout.addWidget(self.env_table, 1)
        # §33 A02: сортировка по заголовку (ключи — как у комбобокса «Сортировка»)
        self.env_header = ui_widgets.HeaderSort(self.env_table, [
            environment_scan.SORT_NAME, environment_scan.SORT_KIND, environment_scan.SORT_VENDOR,
            environment_scan.SORT_VERSION, environment_scan.SORT_MAXVERSION, None, None])
        self._wire_filter_bar(self.env_bar, self.env_header, self.apply_environment_filters,
                              ui_settings.TABLE_ENV)
        self.tabs.addTab(env_page, "🌍 Окружение Max")
        self._environment_components: List[environment_scan.EnvComponent] = []

        # --- §12 (B18): вкладка «Анализ сцены» — .max → какие плагины нужны и чего не хватает ---
        scene_page = QWidget()
        scene_layout = QVBoxLayout(scene_page)
        self.scene_summary = QLabel("🎬 Анализ сцены .max: файл не выбран")
        scene_layout.addWidget(self.scene_summary)

        scene_path_row = QHBoxLayout()
        scene_path_row.addWidget(QLabel("Сцена .max:"))
        self.scene_path_edit = QLineEdit()
        self.scene_path_edit.setReadOnly(True)
        self.scene_path_edit.setPlaceholderText("выберите файл сцены 3ds Max (*.max)")
        scene_path_row.addWidget(self.scene_path_edit)
        self.btn_scene_browse = QPushButton("📁 Выбрать .max")
        self.btn_scene_browse.clicked.connect(self.choose_scene_file)
        scene_path_row.addWidget(self.btn_scene_browse)
        scene_layout.addLayout(scene_path_row)

        scene_buttons = QHBoxLayout()
        self.chk_scene_compare = QCheckBox(
            "🔎 Сравнивать с установленным («требуется сцене» vs «стоит у нас»)")
        self.chk_scene_compare.setChecked(True)
        self.chk_scene_compare.setToolTip(
            "Сравнивать плагины сцены с установленным (папки плагинов Max и скан окружения). "
            "Снято — только список плагинов, которые использует сцена")
        scene_buttons.addWidget(self.chk_scene_compare)
        scene_buttons.addStretch()
        # §32: «анализировать открытую сцену» — через мост 3dsmax-mcp, путь из поля не нужен
        self.btn_scene_open = QPushButton("🧿 Открытая сцена (мост)")
        self.btn_scene_open.setToolTip(
            "Спросить запущенный 3ds Max (мост 3dsmax-mcp) про уже открытую сцену: "
            "недостающие плагины (SceneMissingPlugIns) и сводку pluginManager; "
            "сцена не загружается и не сохраняется")
        self.btn_scene_open.clicked.connect(self.start_open_scene_analysis)
        scene_buttons.addWidget(self.btn_scene_open)
        self.btn_scene_analyze = QPushButton("🔍 Проверить сцену")
        self.btn_scene_analyze.setToolTip(
            "Закрытая сцена: MaxFind.exe из папки 3ds Max + офлайн-разбор .max (список "
            "«Used Plug-Ins»), сверка с папками плагинов и окружением. Max не запускается "
            "и сцена не сохраняется; нет Max/MaxFind — понятное сообщение")
        self.btn_scene_analyze.setEnabled(False)
        self.btn_scene_analyze.clicked.connect(self.start_scene_analysis)
        scene_buttons.addWidget(self.btn_scene_analyze)
        scene_layout.addLayout(scene_buttons)

        # §33 A01: единая панель фильтров «Анализа сцены» (и для открытой, и для закрытой):
        # поиск → статус (вердикт) → тип (категория файла) → сортировка (↑/↓)
        self.scene_bar = ui_widgets.FilterBar()
        self.scene_search = self.scene_bar.set_search("плагин, класс, примечание…",
                                                      "Поиск по плагину, классу и примечанию")
        self.scene_verdict = self.scene_bar.add_filter(
            "Статус:", [("все статусы", "")],
            "Фильтр по вердикту: не хватает, есть в Max, файл есть но не загружен, "
            "стоит для другой версии Max")
        self.scene_kind = self.scene_bar.add_filter(
            "Тип:", [("все типы", "")],
            "Фильтр по типу файла плагина: плагин (.dll/.dlm/.dlo…), утилита (.dlu/.dlt), "
            "фильтр (.flt), материал (.bmi/.bms), gup")
        self.scene_sort = self.scene_bar.add_sort(
            [(scene_analysis.PLUGIN_SORT_LABELS.get(sort_key, sort_key), sort_key)
             for sort_key in scene_analysis.PLUGIN_SORT_KEYS],
            "Сортировка: плагин / файл, класс, класс (ID), статус, примечание")
        scene_layout.addWidget(self.scene_bar)

        self.scene_table = QTableWidget()
        self.scene_table.setColumnCount(len(SCENE_COLUMNS))
        self.scene_table.setHorizontalHeaderLabels(SCENE_COLUMNS)
        # §29 D01: колонки тянутся мышью, ширины сохраняются
        self._column_keepers[ui_settings.TABLE_SCENE] = configure_table_columns(
            self.scene_table, ui_settings.TABLE_SCENE)
        self.scene_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        _stretch_table(self.scene_table, 180)
        scene_layout.addWidget(self.scene_table, 1)
        # §33 A02: сортировка по заголовку
        self.scene_header = ui_widgets.HeaderSort(self.scene_table,
                                                  scene_analysis.PLUGIN_SORT_KEYS)
        self._wire_filter_bar(self.scene_bar, self.scene_header, self.apply_scene_filters,
                              ui_settings.TABLE_SCENE)
        self.tabs.addTab(scene_page, "🎬 Анализ сцены")
        self._scene_result: Optional[scene_analysis.SceneAnalysisResult] = None
        self._scene_worker: Optional[SceneAnalysisWorker] = None
        self._scene_plugins: List[scene_analysis.MissingPlugin] = []

        # --- §12/§20 A04: «Проверка работоспособности» (Max ЗАПУЩЕН пользователем) ---
        health_page = QWidget()
        health_layout = QVBoxLayout(health_page)
        health_layout.addWidget(QLabel("🩺 " + health_check.HINT_TEXT))
        self.health_status = QLabel("3ds Max: проверка не выполнялась")
        health_layout.addWidget(self.health_status)

        # §33 A01 / §20 A04: единая панель фильтров «Проверки работоспособности»:
        # поиск → лог Max → своё/чужое → тип → сортировка (↑/↓)
        self.health_bar = ui_widgets.FilterBar()
        self.health_search = self.health_bar.set_search("имя, путь…",
                                                        "Поиск по имени и пути")
        self.health_version = self.health_bar.add_filter(
            "Max (лог):",
            [("Как при установке (выбранная версия)", None),
             ("Все версии (любой лог Max)", "")],
            "Какой лог 3ds Max смотреть при проверке: как при установке (выбранная версия), "
            "любой (все версии) или конкретная версия")
        self.health_origin = self.health_bar.add_filter(
            "Показать:", [("все", health_check.ORIGIN_ALL),
                          ("только своё", health_check.ORIGIN_OWN),
                          ("только чужое", health_check.ORIGIN_FOREIGN)],
            "Фильтр «своё / чужое»: запись реестра программы или найденное сканом вне программы")
        self.health_kind = self.health_bar.add_filter(
            "Тип:", [("все типы", "")] + [(label, label)
                                          for label in sorted(set(health_check.KIND_LABELS.values()))],
            "Фильтр по виду компонента")
        self.health_sort = self.health_bar.add_sort(
            [(health_check.SORT_LABELS.get(sort_key, sort_key), sort_key)
             for sort_key in health_check.SORT_KEYS],
            "Сортировка: имя, тип, версия Max, своё/чужое")
        health_layout.addWidget(self.health_bar)

        health_buttons = QHBoxLayout()
        self.btn_health_all = QPushButton("✅ Выбрать все")
        self.btn_health_all.clicked.connect(lambda: self.set_all_health_checked(True))
        health_buttons.addWidget(self.btn_health_all)
        self.btn_health_none = QPushButton("⬜ Снять выбор")
        self.btn_health_none.clicked.connect(lambda: self.set_all_health_checked(False))
        health_buttons.addWidget(self.btn_health_none)
        self.btn_health_refresh = QPushButton("🔄 Обновить список")
        self.btn_health_refresh.clicked.connect(self.refresh_health_table)
        health_buttons.addWidget(self.btn_health_refresh)
        health_buttons.addStretch()
        self.btn_health_check = QPushButton("🩺 Проверить отмеченные")
        self.btn_health_check.setToolTip(
            "Проверить отмеченные скрипты в запущенном 3ds Max: процесс, лог Max, файлы")
        self.btn_health_check.clicked.connect(self.run_health_check)
        health_buttons.addWidget(self.btn_health_check)
        health_layout.addLayout(health_buttons)

        self.health_table = QTableWidget()
        self.health_table.setColumnCount(len(HEALTH_COLUMNS))
        self.health_table.setHorizontalHeaderLabels(HEALTH_COLUMNS)
        # §29 D01: колонки тянутся мышью, ширины сохраняются
        self._column_keepers[ui_settings.TABLE_HEALTH] = configure_table_columns(
            self.health_table, ui_settings.TABLE_HEALTH)
        self.health_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.health_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        _stretch_table(self.health_table, 200)
        health_layout.addWidget(self.health_table, 1)
        # §33 A02: сортировка по заголовку (флажок, «где искал», статус и примечание — без ключа)
        self.health_header = ui_widgets.HeaderSort(self.health_table, [
            None, health_check.SORT_NAME, health_check.SORT_KIND, health_check.SORT_VERSION,
            health_check.SORT_ORIGIN, None, None, None])
        self._wire_filter_bar(self.health_bar, self.health_header, self.apply_health_filters,
                              ui_settings.TABLE_HEALTH)
        self.health_summary = QLabel("Проверено: 0")
        health_layout.addWidget(self.health_summary)
        self.tabs.addTab(health_page, "🩺 Проверка работоспособности")
        self._health_items: List[health_check.CheckItem] = []
        self._health_all_items: List[health_check.CheckItem] = []
        self._health_results: List[health_check.CheckResult] = []

        # --- §13 (B20): вкладка «Оценка системы» — железо под версию Max и под сцену .max ---
        self._system_info: Optional[system_estimate.SystemInfo] = None
        self._system_estimate: Optional[system_estimate.SystemEstimate] = None
        self._scene_estimate: Optional[system_estimate.SceneEstimate] = None
        estimate_page = QWidget()
        estimate_layout = QVBoxLayout(estimate_page)
        self.system_summary = QLabel("🖥 Оценка системы: железо ещё не читалось")
        self.system_summary.setWordWrap(True)
        estimate_layout.addWidget(self.system_summary)

        estimate_buttons = QHBoxLayout()
        estimate_buttons.addWidget(QLabel("🎯 Версия 3ds Max:"))
        self.estimate_version = QComboBox()
        self.estimate_version.setToolTip(
            "Версия 3ds Max для оценки: установленные на компьютере и версии из справочника")
        self.estimate_version.currentIndexChanged.connect(self.on_estimate_version_changed)
        estimate_buttons.addWidget(self.estimate_version)
        self.btn_estimate_refresh = QPushButton("🔄 Обновить железо")
        self.btn_estimate_refresh.setToolTip(
            "Перечитать характеристики компьютера (ОС, RAM, CPU, GPU, диски) — только чтение")
        self.btn_estimate_refresh.clicked.connect(
            lambda: self.refresh_system_estimate(verbose=True))
        estimate_buttons.addWidget(self.btn_estimate_refresh)
        estimate_buttons.addStretch()
        self.btn_estimate_run = QPushButton("🧮 Оценить систему")
        self.btn_estimate_run.setToolTip(
            "Сравнить компьютер со справочником системных требований Autodesk для выбранной версии")
        self.btn_estimate_run.clicked.connect(lambda: self.run_system_estimate(verbose=True))
        estimate_buttons.addWidget(self.btn_estimate_run)
        estimate_layout.addLayout(estimate_buttons)

        self.estimate_verdict = QLabel("Вердикт: —")
        self.estimate_verdict.setStyleSheet("font-weight:bold;")
        self.estimate_verdict.setWordWrap(True)
        estimate_layout.addWidget(self.estimate_verdict)

        # §33 A01: единая панель фильтров «Оценки системы»: поиск → оценка → сортировка (↑/↓)
        self.estimate_bar = ui_widgets.FilterBar()
        self.estimate_search = self.estimate_bar.set_search(
            "параметр, примечание…", "Поиск по параметру, значениям и примечанию")
        self.estimate_level = self.estimate_bar.add_filter(
            "Оценка:", [("все оценки", "")],
            "Фильтр по уровню проверки: в норме, на пределе, не потянет, нет данных")
        self.estimate_sort = self.estimate_bar.add_sort(
            [(system_estimate.DETAIL_SORT_LABELS.get(sort_key, sort_key), sort_key)
             for sort_key in system_estimate.DETAIL_SORT_KEYS],
            "Сортировка таблицы параметров: параметр или оценка")
        estimate_layout.addWidget(self.estimate_bar)

        self.estimate_table = QTableWidget()
        self.estimate_table.setColumnCount(len(ESTIMATE_COLUMNS))
        self.estimate_table.setHorizontalHeaderLabels(ESTIMATE_COLUMNS)
        # §29 D01: колонки тянутся мышью, ширины сохраняются
        self._column_keepers[ui_settings.TABLE_ESTIMATE] = configure_table_columns(
            self.estimate_table, ui_settings.TABLE_ESTIMATE)
        self.estimate_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.estimate_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        _stretch_table(self.estimate_table, 180)
        estimate_layout.addWidget(self.estimate_table, 2)
        # §33 A02: сортировка по заголовку («Параметр» и «Оценка»)
        self._estimate_details: List[system_estimate.CheckDetail] = []
        self.estimate_header = ui_widgets.HeaderSort(self.estimate_table, [
            system_estimate.DETAIL_SORT_PARAM, None, None, system_estimate.DETAIL_SORT_LEVEL, None])
        self._wire_filter_bar(self.estimate_bar, self.estimate_header, self.apply_estimate_filters,
                              ui_settings.TABLE_ESTIMATE)

        estimate_layout.addWidget(QLabel(
            "🎬 Оценка сцены .max (по последнему результату вкладки «Анализ сцены»):"))
        scene_estimate_row = QHBoxLayout()
        self.scene_estimate_label = QLabel("Сцена: анализ ещё не выполнялся")
        self.scene_estimate_label.setWordWrap(True)
        scene_estimate_row.addWidget(self.scene_estimate_label)
        scene_estimate_row.addStretch()
        self.btn_scene_estimate = QPushButton("🎬 Оценить сцену")
        self.btn_scene_estimate.setToolTip(
            "Оценить нагрузку сцены по последнему «Анализу сцены» и сравнить с железом")
        self.btn_scene_estimate.clicked.connect(lambda: self.run_scene_estimate(verbose=True))
        scene_estimate_row.addWidget(self.btn_scene_estimate)
        estimate_layout.addLayout(scene_estimate_row)

        self.scene_estimate_view = QTextEdit()
        self.scene_estimate_view.setReadOnly(True)
        self.scene_estimate_view.setMinimumHeight(80)
        self.scene_estimate_view.setSizePolicy(QSizePolicy.Policy.Expanding,
                                               QSizePolicy.Policy.Expanding)
        estimate_layout.addWidget(self.scene_estimate_view, 1)

        self.estimate_disclaimer = QLabel("ℹ️ " + system_estimate.DISCLAIMER)
        self.estimate_disclaimer.setStyleSheet("color:#555;")
        self.estimate_disclaimer.setWordWrap(True)
        estimate_layout.addWidget(self.estimate_disclaimer)

        self.tabs.addTab(estimate_page, "🖥 Оценка системы")
        # §29 A02: подсказки вкладок главного окна
        for index, text in enumerate(TAB_TOOLTIPS):
            if index < self.tabs.count():
                self.tabs.setTabToolTip(index, text)

    def on_tooltips_toggled(self, checked: bool) -> None:
        """§29 A02: галочка «Показывать подсказки» — включить/выключить и запомнить."""
        self._tooltips_enabled = bool(checked)
        if self._tooltip_filter is not None:
            self._tooltip_filter.enabled = self._tooltips_enabled
        saved = ui_settings.set_tooltips(self._tooltips_enabled)
        state = "включены" if self._tooltips_enabled else "выключены"
        self.log_msg(f"Подсказки (tooltip) {state}" + ("" if saved else " — настройка не сохранилась"))

    # --- §33 A01/A02: единая панель фильтров и сортировка по заголовку -------------------
    def _wire_filter_bar(self, bar, header, apply, table_key: str) -> None:
        """§33: связать панель фильтров и сортировку по заголовку с перерисовкой таблицы.

        Порядок правил (последний выбор пользователя — приоритет):
        выбор в панели (поиск/фильтр/«Сортировка»/↑↓) снимает сортировку по заголовку;
        клик по заголовку синхронизирует панель (ключ и направление) и перерисовывает.
        Сортировка и направление запоминаются в `ui_settings.json` (`sort`).
        """
        bar.changed.connect(lambda *_: self._on_filter_changed(header, apply))
        header.changed.connect(lambda *_: self._on_header_sorted(header, bar, apply))
        bar.sortChanged.connect(lambda *_: self._remember_sort_state(bar, table_key))
        self._restore_sort_state(bar, table_key)

    def _on_filter_changed(self, header, apply) -> None:
        """§33 A02: выбор в панели фильтров — последний; сортировка по заголовку снимается."""
        header.clear()
        apply()

    def _on_header_sorted(self, header, bar, apply) -> None:
        """§33 A02: клик по заголовку — последний выбор; панель синхронизируется без сигналов."""
        bar.set_sort_key(header.key)
        bar.set_descending(header.descending)
        apply()

    def _restore_sort_state(self, bar, table_key: str) -> None:
        """§33: сохранённая сортировка таблицы (`ui_settings.json`) — в панель."""
        state = ui_settings.table_sort(table_key)
        if not state:
            return
        if state.get("key"):
            bar.set_sort_key(state.get("key"))
        bar.set_descending(bool(state.get("descending")))

    def _remember_sort_state(self, bar, table_key: str) -> None:
        """§33: запомнить выбор сортировки таблицы (`ui_settings.json`)."""
        ui_settings.set_table_sort(table_key, bar.sort_key() or "", bar.descending)

    @staticmethod
    def _fill_filter_combo(combo: QComboBox, items: Sequence[Tuple[str, Any]]) -> None:
        """§33: перезаполнить комбобокс-фильтр значениями, сохранив выбор пользователя."""
        current = combo.currentData()
        combo.blockSignals(True)
        combo.clear()
        for text, data in items:
            combo.addItem(str(text), userData=data)
        index = combo.findData(current if current is not None else "")
        combo.setCurrentIndex(index if index >= 0 else 0)
        combo.blockSignals(False)

    def show_about(self):
        """Окно «О программе» (данные — из app_meta.py)."""
        dialog = build_about_dialog(self)
        dialog.exec()

    def show_help(self):
        """Окно «Справка» (данные — из app_meta.py)."""
        dialog = build_help_dialog(self)
        dialog.exec()

    def browse_via_label(self, event):
        self.browse_files()

    def browse_files(self):
        masks = " ".join(f"*{ext}" for ext in QUEUE_EXTENSIONS)
        allowed_ext = f"Поддерживаемые файлы ({masks});;Все файлы (*)"
        files, _ = QFileDialog.getOpenFileNames(self, "Выбор файлов", "", allowed_ext)
        self.add_files_to_queue(files)

    def add_files_to_queue(self, paths: Sequence[str]) -> int:
        """Файлы → очередь (§9, §33 B01): общий путь кнопки выбора, dropEvent и WM_DROPFILES.

        Поддерживаемые расширения (`QUEUE_EXTENSIONS`) добавляются в очередь списка,
        остальные — пропуск с записью в «Журнал». Возвращает, сколько файлов добавлено.
        """
        added = 0
        for raw in paths or ():
            file_path = str(raw or "").strip().strip('"')
            if not file_path:
                continue
            if Path(file_path).suffix.lower() in QUEUE_EXTENSIONS:
                self.list.addItem(file_path)
                added += 1
            else:
                self.log_msg(f"⚠️ Пропущен неподдерживаемый файл: {Path(file_path).name}")
        if added:
            self.update_deploy_button_state()
        return added

    def dragEnterEvent(self, e: QDragEnterEvent):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        self.add_files_to_queue([url.toLocalFile() for url in e.mimeData().urls()])

    # --- §33 B01: файлы из Проводника, когда окно запущено от администратора (UIPI) ---
    def setup_drag_and_drop(self) -> None:
        """§33 B01: разрешить окну принимать `WM_DROPFILES` из Проводника (обход UIPI).

        Вызывается один раз после создания окна (`QTimer.singleShot(0, ...)`):
        `ChangeWindowMessageFilterEx` для `WM_DROPFILES`/`WM_COPYDATA`/`0x0049`,
        `RevokeDragDrop`, `DragAcceptFiles(hwnd, True)`. Итог — в «Журнал»; при неудаче
        остаётся кнопка выбора файлов и прежний `setAcceptDrops`/`dropEvent`.
        """
        try:
            hwnd = int(self.winId())
        except (TypeError, ValueError):
            hwnd = 0
        result = dragdrop.enable_drag_and_drop(hwnd)
        self._drag_drop_ready = bool(result.ok)
        if result.ok:
            self.log_msg("📥 Drag-and-drop из Проводника включён (окно от администратора: "
                         "WM_DROPFILES разрешён, DragAcceptFiles, RevokeDragDrop)")
        else:
            for line in result.log_lines():
                self.log_msg(line)

    def nativeEvent(self, eventType, message):
        """§33 B01: `WM_DROPFILES` из Проводника → пути файлов → очередь (как кнопка выбора).

        Qt отдаёт `eventType` строкой байтов (`windows_generic_MSG`) и `message` — указатель
        на `MSG`. Наше сообщение обрабатываем и возвращаем `(True, 0)`; остальные — `(False, 0)`
        («не обработано», Qt обработает сам). `super().nativeEvent(...)` не зовём: в PySide6
        базовый метод принимает `message` только как `shiboken6.VoidPtr` и падает на `int`.
        """
        if getattr(self, "list", None) is not None:
            files = dragdrop.handle_native_message(message)
            if files is not None:
                added = self.add_files_to_queue(files)
                if added:
                    self.log_msg(f"📥 Перетащено в окно из Проводника: файлов — {added}")
                return True, 0
        return False, 0

    def clear_report_table(self):
        """§33: очистить «Отчёт установки» (и его строки-фильтры/сортировку)."""
        self._report_rows = []
        self.report_table.setRowCount(0)
        self._refresh_report_filters()
        self.log_msg("Отчёт очищен")

    def add_report_row(self, filename: str, filetype: str, dest_path: str, status: bool, error_msg: str = ""):
        """Добавить строку «Отчёта установки» (§33: с фильтрами и сортировкой панели/заголовка).

        §32 D01: памятка «где искать в Max» остаётся подсказкой у строки отчёта.
        """
        self._report_rows.append(ui_widgets.report_row(
            filename, filetype, dest_path, status, error_msg,
            hint=installers.where_to_find(filename)))
        self._refresh_report_filters()
        self.apply_report_filters()

    def _refresh_report_filters(self) -> None:
        """§33: значения фильтров «Тип» и «Статус» «Отчёта установки» — по строкам отчёта."""
        kinds = ui_widgets.report_kinds(self._report_rows)
        self._fill_filter_combo(self.report_kind,
                                [("все типы", "")] + [(kind, kind) for kind in kinds])
        present = [key for key in (ui_widgets.REPORT_STATUS_OK, ui_widgets.REPORT_STATUS_SKIPPED,
                                   ui_widgets.REPORT_STATUS_ERROR)
                   if any(row["status_key"] == key for row in self._report_rows)]
        self._fill_filter_combo(self.report_status,
                                [("все статусы", "")]
                                + [(ui_widgets.REPORT_STATUS_LABELS[key], key) for key in present])

    def _fill_report_table(self, rows: Sequence[Dict[str, Any]]) -> None:
        """§33: показать строки «Отчёта установки» (после фильтров и сортировки)."""
        self.report_table.setRowCount(len(rows))
        for row, record in enumerate(rows):
            values = (record["name"], record["kind"], record["dest"], record["status"])
            for column, value in enumerate(values):
                cell = QTableWidgetItem(str(value))
                if record.get("hint"):
                    cell.setToolTip("Где искать в Max: " + record["hint"])
                self.report_table.setItem(row, column, cell)

    def apply_report_filters(self) -> None:
        """§33 A01/A02: поиск/тип/статус и сортировка «Отчёта установки»."""
        rows = ui_widgets.filter_report_rows(
            self._report_rows, query=self.report_search.text(),
            kind=self.report_kind.currentData() or "",
            status=self.report_status.currentData() or "")
        key, descending = self.report_header.sort_choice(*self.report_bar.sort_choice())
        self._fill_report_table(ui_widgets.sort_report_rows(rows, key, descending))

    def _install_targets(self) -> List[Target]:
        """Цели (версии Max) для скана и удаления — из кэша детектора."""
        return [Target.from_dict(v) for v in MaxDetector.get_versions()]

    def refresh_installed_table(self):
        """Таблица «Установленные скрипты»: реестр + скан «чужого» (§32: с фильтрами)."""
        reg = get_registry()
        targets = self._install_targets()
        # §32 C01: строки собирает ядро (`inventory.installed_rows`) — то же, что было в UI
        self._installed_rows = inventory.installed_rows(reg, targets)
        self._installed_registry_count = len(reg)
        self._installed_targets_count = len(targets)
        self._refresh_installed_filter_lists()
        self.apply_installed_filters()
        foreign_count = sum(1 for row in self._installed_rows
                            if row.origin_key == inventory.ORIGIN_FOREIGN)
        self.log_msg(f"Таблица обновлена: {len(reg)} записей реестра, "
                     f"{foreign_count} вне программы")

    def _refresh_installed_filter_lists(self) -> None:
        """§32 C01: значения фильтров «Версия Max» и «Тип» — по текущим строкам."""
        rows = self._installed_rows
        for combo, values, prefix in (
                (self.del_version, inventory.installed_versions(rows), "3ds Max "),
                (self.del_kind, inventory.installed_kinds(rows), "")):
            current = combo.currentData()
            combo.blockSignals(True)
            combo.clear()
            combo.addItem("все версии" if combo is self.del_version else "все типы",
                          userData="")
            for value in values:
                combo.addItem(prefix + value, userData=value)
            index = combo.findData(current if current is not None else "")
            combo.setCurrentIndex(index if index >= 0 else 0)
            combo.blockSignals(False)

    def apply_installed_filters(self) -> None:
        """§32 C01 / §33: фильтры (своё/чужое, версия, тип, поиск) и сортировка «Удаления»."""
        key, descending = self.installed_header.sort_choice(*self.del_bar.sort_choice())
        rows = inventory.sort_installed(
            inventory.filter_installed(
                self._installed_rows,
                query=self.del_search.text(),
                version=str(self.del_version.currentData() or ""),
                origin=str(self.del_origin.currentData() or ""),
                kind=str(self.del_kind.currentData() or "")),
            key or inventory.SORT_NAME, reverse=descending)
        self.installed_table.setRowCount(len(rows))
        for row, item_row in enumerate(rows):
            values = (item_row.name, item_row.kind_display, item_row.version or "—",
                      item_row.path, item_row.date, item_row.origin)
            for column, value in enumerate(values):
                cell = QTableWidgetItem(str(value))
                cell.setToolTip(str(value))
                if column == 0:
                    cell.setData(Qt.UserRole, item_row.meta)
                self.installed_table.setItem(row, column, cell)
        # §20 A01: счётчики на вкладке «Удаление» (+ сколько показано после фильтров)
        total = len(self._installed_rows)
        shown = "" if len(rows) == total else f"; показано: {len(rows)} из {total}"
        self.installed_summary.setText(
            f"📦 Установленные скрипты: всего {total} — своих (реестр программы) "
            f"{self._installed_registry_count}, вне программы "
            f"{total - self._installed_registry_count}; версий 3ds Max в скане: "
            f"{self._installed_targets_count}{shown}")

    # --- §11 (B19) / §20 A03: окружение 3ds Max — рендеры, плагины, мосты, софт, патчи ---
    def refresh_max_choice_lists(self) -> None:
        """§20: списки версий Max — для скана «Окружения» и лога проверки работоспособности."""
        years: List[str] = []
        for version in MaxDetector.get_versions():
            year = str(version.get("version") or "").strip()
            if year and year not in years:
                years.append(year)
        years.sort(key=lambda year: int(year) if year.isdigit() else 0, reverse=True)

        current = self.env_version.currentData()
        self.env_version.blockSignals(True)
        self.env_version.clear()
        self.env_version.addItem(environment_scan.SYSTEM_VERSION_LABEL, userData="")
        for year in years:
            self.env_version.addItem(f"3ds Max {year}", userData=year)
        index = self.env_version.findData(current if current is not None else "")
        self.env_version.setCurrentIndex(index if index >= 0 else 0)
        self.env_version.blockSignals(False)

        current_health = self.health_version.currentData()
        self.health_version.blockSignals(True)
        self.health_version.clear()
        self.health_version.addItem("Как при установке (выбранная версия)", userData=None)
        self.health_version.addItem("Все версии (любой лог Max)", userData="")
        for year in years:
            self.health_version.addItem(f"только 3ds Max {year}", userData=year)
        if current_health is None:
            self.health_version.setCurrentIndex(0)
        else:
            index = self.health_version.findData(current_health)
            self.health_version.setCurrentIndex(index if index >= 0 else 0)
        self.health_version.blockSignals(False)

    def on_env_scan_changed(self, _index: int = -1) -> None:
        """§20 A03: смена версии Max в списке — пересканировать окружение заново."""
        self.refresh_environment_table()

    def refresh_environment_table(self, verbose: bool = False) -> None:
        """Пересканировать окружение Max (только чтение) для выбранной версии/системы."""
        version = str(self.env_version.currentData() or "")
        components = environment_scan.scan_environment(
            max_version=version, log=self.log_msg if verbose else None)
        self._environment_components = components
        self.apply_environment_filters()
        if verbose:
            suffix = f" (срез: 3ds Max {version} + общие для системы)" if version else ""
            self.log_msg(f"🔄 Таблица «Окружение Max» обновлена: {len(components)}{suffix}")

    def apply_environment_filters(self) -> None:
        """§20 A03 / §33: фильтр (поиск/тип/версия) и сортировка (тип/вендор/имя/версия)."""
        components = self._environment_components
        key, descending = self.env_header.sort_choice(*self.env_bar.sort_choice())
        shown = environment_scan.sort_components(
            environment_scan.filter_components(
                components,
                query=self.env_search.text(),
                kind=self.env_kind.currentData() or "",
                max_version=str(self.env_version.currentData() or "")),
            key or environment_scan.SORT_KIND, reverse=descending)
        self.env_table.setRowCount(len(shown))
        for row, component in enumerate(shown):
            extra = f" (+{len(component.paths) - 1})" if len(component.paths) > 1 else ""
            values = (component.name,
                      component.kind_label,
                      component.vendor or "—",
                      component.version or "—",
                      component.max_version or "—",
                      (component.path or "—") + extra,
                      component.source or "—")
            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setToolTip(str(value))
                self.env_table.setItem(row, column, item)
        suffix = ""
        if len(shown) != len(components):
            suffix += f"; показано: {len(shown)} из {len(components)}"
        version = str(self.env_version.currentData() or "")
        if version:
            suffix += f"; срез: 3ds Max {version} (+ общие для системы)"
        self.env_summary.setText("🌍 " + environment_scan.summary_line(shown) + suffix)

    def export_environment_report(self) -> None:
        """Экспорт отчёта «Окружение Max» (txt/json) — перенос на ПК и оценка чужого ПК."""
        if not self._environment_components:
            self.refresh_environment_table()
        path, selected = QFileDialog.getSaveFileName(
            self, "Экспорт отчёта «Окружение Max»",
            str(DATA_DIR / "environment_report.txt"),
            "Текстовый отчёт (*.txt);;JSON (*.json)")
        if not path:
            return
        fmt = "json" if ("json" in str(selected or "").lower()
                         or path.lower().endswith(".json")) else "txt"
        if not path.lower().endswith((".txt", ".json")):
            path += f".{fmt}"
        try:
            target = environment_scan.write_report(
                self._environment_components, Path(path), fmt)
        except OSError as error:
            self.log_msg(f"❌ Не удалось сохранить отчёт «Окружение Max»: {error}")
            QMessageBox.warning(self, "Экспорт отчёта",
                                f"Не удалось сохранить файл:\n{error}")
            return
        self.log_msg(f"💾 Отчёт «Окружение Max» сохранён: {target}")
        QMessageBox.information(self, "Экспорт отчёта",
                                f"Отчёт сохранён:\n{target}\n\n"
                                f"Компонентов в отчёте: {len(self._environment_components)}")

    # --- §12 (B18): анализ сцены .max — выбрать → проверить → отчёт «требуется / стоит / не хватает» ---
    def choose_scene_file(self) -> None:
        """Выбрать файл сцены `.max` для анализа (диалог выбора файла)."""
        path, _filter = QFileDialog.getOpenFileName(
            self, "Выбрать сцену 3ds Max", "", "Сцены 3ds Max (*.max);;Все файлы (*)")
        if path:
            self.set_scene_path(path)

    def set_scene_path(self, path: str) -> None:
        """Запомнить выбранную сцену и включить кнопку «Проверить сцену»."""
        self.scene_path_edit.setText(str(path))
        self.btn_scene_analyze.setEnabled(bool(str(path).strip()))
        self.scene_summary.setText(
            f"🎬 Анализ сцены .max: {Path(str(path)).name} — нажмите «Проверить сцену»")

    # §32: что выбрал пользователь, когда в Max открыта другая сцена
    SCENE_ACTION_OPEN_SCENE = "open_scene"     # анализировать открытую сцену (мост)
    SCENE_ACTION_OPEN_IN_MAX = "open_in_max"   # открыть выбранную сцену в Max (мост)
    SCENE_ACTION_MAXFIND = "maxfind"           # открыть выбранную в MaxFind.exe
    SCENE_ACTION_ANALYZE = "analyze"           # анализировать выбранный файл офлайн
    SCENE_ACTION_CANCEL = "cancel"

    def ask_other_scene(self, opened: str, chosen: str) -> str:
        """§32: в Max открыта другая сцена — спросить, что делать (диалог, а не молча)."""
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle("Анализ сцены")
        box.setText("В 3ds Max открыта другая сцена.")
        box.setInformativeText(
            f"В Max: {opened}\nВыбрана: {chosen}\n\n"
            "«Анализировать открытую» — через мост 3dsmax-mcp (ничего не загружается); "
            "«Открыть выбранную в Max» заменит открытую сцену (несохранённые изменения "
            "могут потеряться); «Открыть в MaxFind» — внешняя утилита MaxFind.exe; "
            "«Анализировать выбранную (офлайн)» — MaxFind-разбор файла без Max.")
        open_scene_btn = box.addButton("Анализировать открытую", QMessageBox.ButtonRole.AcceptRole)
        open_in_max_btn = box.addButton("Открыть выбранную в Max",
                                        QMessageBox.ButtonRole.ActionRole)
        maxfind_btn = box.addButton("Открыть в MaxFind", QMessageBox.ButtonRole.ActionRole)
        analyze_btn = box.addButton("Анализировать выбранную (офлайн)",
                                    QMessageBox.ButtonRole.DestructiveRole)
        box.addButton("Отмена", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        clicked = box.clickedButton()
        if clicked is open_scene_btn:
            return self.SCENE_ACTION_OPEN_SCENE
        if clicked is open_in_max_btn:
            return self.SCENE_ACTION_OPEN_IN_MAX
        if clicked is maxfind_btn:
            return self.SCENE_ACTION_MAXFIND
        if clicked is analyze_btn:
            return self.SCENE_ACTION_ANALYZE
        return self.SCENE_ACTION_CANCEL

    def _open_in_maxfind(self, scene_path: str) -> bool:
        """§32: открыть сцену во внешней утилите MaxFind.exe (GUI из папки Max)."""
        data = self.ver.currentData()
        version = str(data.get("version", "")) if data else ""
        root, _version = scene_analysis.resolve_max(None, version)
        maxfind = scene_analysis.find_maxfind(root) if root else None
        if maxfind is None:
            self.log_msg(f"⚠️ {scene_analysis.MAXFIND_NOT_FOUND_MESSAGE}: MaxFind.exe не найден")
            QMessageBox.warning(self, "MaxFind", scene_analysis.MAXFIND_NOT_FOUND_MESSAGE)
            return False
        try:
            subprocess.Popen([str(maxfind), str(scene_path)], cwd=str(Path(maxfind).parent))
        except OSError as error:
            self.log_msg(f"❌ Не удалось запустить MaxFind.exe: {error}")
            return False
        self.log_msg(f"🧿 Сцена открыта в MaxFind: {scene_path}")
        return True

    def _open_scene_in_max(self, scene_path: str) -> bool:
        """§32: открыть выбранную сцену в запущенном Max через мост (сцена заменяется)."""
        answer = QMessageBox.question(
            self, "Открыть сцену в 3ds Max",
            "Открыть выбранную сцену в запущенном 3ds Max?\n\n"
            "Текущая сцена в Max будет заменена — несохранённые изменения потеряются.\n"
            "Сцена загружается тихо (quiet:true). Продолжить?",
            QMessageBox.Yes | QMessageBox.No)
        if answer != QMessageBox.Yes:
            return False
        code = "loadMaxFile " + scene_analysis._maxscript_string(scene_path) + " quiet:true"
        try:
            result = scene_analysis.mcp_bridge.execute_maxscript(code, read_only=False)
        except scene_analysis.mcp_bridge.BridgeError as error:
            self.log_msg(f"❌ Мост 3dsmax-mcp: не удалось открыть сцену — {error}")
            QMessageBox.warning(self, "3ds Max", f"Не удалось открыть сцену:\n{error}")
            return False
        ok = isinstance(result, dict) and result.get("success") is not False
        self.log_msg(("✅ Сцена открыта в Max: " if ok else "⚠️ Max ответил ошибкой: ")
                     + scene_path)
        return ok

    def start_open_scene_analysis(self) -> None:
        """§32: «анализировать открытую сцену» — через мост, путь из поля не нужен."""
        if self._scene_worker is not None and self._scene_worker.isRunning():
            self.log_msg("⏳ Анализ сцены уже идёт — дождитесь результата")
            return
        data = self.ver.currentData()
        version = str(data.get("version", "")) if data else ""
        self.scene_summary.setText(
            "⏳ Анализ открытой сцены… (мост 3dsmax-mcp: SceneMissingPlugIns + pluginManager)")
        self.scene_table.setRowCount(0)
        self._scene_result = None
        self._scene_plugins = []
        self._scene_worker = SceneAnalysisWorker(
            "", max_version=version, compare=self.chk_scene_compare.isChecked(),
            open_scene=True)
        self._scene_worker.log.connect(self.log_msg)
        self._scene_worker.finished_result.connect(self.on_scene_analysis_finished)
        self._scene_worker.start()

    def start_scene_analysis(self) -> None:
        """Запустить анализ сцены `.max`: MaxFind/мост, без 3dsmaxbatch (§32)."""
        scene_path = self.scene_path_edit.text().strip()
        if not scene_path:
            self.log_msg("⚠️ Сцена .max не выбрана")
            return
        if self._scene_worker is not None and self._scene_worker.isRunning():
            self.log_msg("⏳ Анализ сцены уже идёт — дождитесь результата")
            return
        # §32: в Max может быть открыта другая сцена — спрашиваем, а не решаем молча
        decision, opened = scene_analysis.bridge_scene_decision(scene_path)
        if decision == scene_analysis.BRIDGE_DECISION_OTHER_SCENE:
            self.log_msg(f"ℹ️ В 3ds Max открыта другая сцена: {opened}")
            action = self.ask_other_scene(opened, scene_path)
            if action == self.SCENE_ACTION_OPEN_SCENE:
                self.start_open_scene_analysis()
                return
            if action == self.SCENE_ACTION_OPEN_IN_MAX:
                if self._open_scene_in_max(scene_path):
                    self.start_open_scene_analysis()
                return
            if action == self.SCENE_ACTION_MAXFIND:
                self._open_in_maxfind(scene_path)
                return
            if action == self.SCENE_ACTION_CANCEL:
                self.log_msg("ℹ️ Анализ сцены отменён")
                return
            # SCENE_ACTION_ANALYZE — продолжаем офлайн-анализ выбранного файла
        data = self.ver.currentData()
        version = str(data.get("version", "")) if data else ""
        self.btn_scene_analyze.setEnabled(False)
        self.scene_summary.setText(
            "⏳ Анализ сцены… (MaxFind.exe + офлайн-разбор .max; Max не запускается)")
        self.scene_table.setRowCount(0)
        self._scene_result = None
        self._scene_plugins = []
        self._scene_worker = SceneAnalysisWorker(scene_path, max_version=version,
                                                 compare=self.chk_scene_compare.isChecked())
        self._scene_worker.log.connect(self.log_msg)
        self._scene_worker.finished_result.connect(self.on_scene_analysis_finished)
        self._scene_worker.start()

    @Slot(object)
    def on_scene_analysis_finished(self, result) -> None:
        """Показать результат анализа сцены: сводка, таблица «плагин → статус», журнал."""
        self._scene_result = result
        if result.scene and not self.scene_path_edit.text().strip():
            self.scene_path_edit.setText(str(result.scene))   # §32: сцена из моста
        self.btn_scene_analyze.setEnabled(bool(self.scene_path_edit.text().strip()))
        self._fill_scene_table(result)
        for line in scene_analysis.format_report(result).splitlines():
            if line.strip():
                self.log_msg(line)
        self.run_scene_estimate(verbose=False)   # §13 (B20): оценка сцены на вкладке «Оценка системы»

    # --- §33 A01/A02: фильтры и сортировка таблицы «Анализ сцены» ---
    def _fill_scene_table(self, result) -> None:
        """Таблица анализа сцены: что требует сцена, чего не хватает, что делать.

        §33: строки хранятся в `_scene_plugins`, показ — через `apply_scene_filters`
        (поиск/статус/тип + сортировка панели или заголовка).
        """
        self._scene_plugins = list(result.missing or ())
        self._refresh_scene_filters()
        self.apply_scene_filters()

    def _refresh_scene_filters(self) -> None:
        """§33: значения фильтров «Статус» и «Тип» — по плагинам сцены."""
        plugins = self._scene_plugins
        self._fill_filter_combo(self.scene_verdict,
                                [("все статусы", "")]
                                + [(label, label)
                                   for label in scene_analysis.plugin_verdicts(plugins)])
        self._fill_filter_combo(self.scene_kind,
                                [("все типы", "")]
                                + [(label, label)
                                   for label in scene_analysis.plugin_categories(plugins)])

    def _update_scene_summary(self) -> None:
        """§33: сводка вкладки — результат анализа + «показано: N из M» после фильтров."""
        if self._scene_result is None:
            return
        text = "🎬 " + self._scene_result.summary()
        shown = self.scene_table.rowCount()
        total = len(self._scene_plugins)
        if shown != total:
            text += f"; показано: {shown} из {total}"
        self.scene_summary.setText(text)

    def apply_scene_filters(self) -> None:
        """§33 A01/A02: поиск/статус/тип и сортировка таблицы «Анализ сцены»."""
        key, descending = self.scene_header.sort_choice(*self.scene_bar.sort_choice())
        plugins = scene_analysis.sort_plugins(
            scene_analysis.filter_plugins(
                self._scene_plugins,
                query=self.scene_search.text(),
                verdict=self.scene_verdict.currentData() or "",
                category=self.scene_kind.currentData() or ""),
            key or scene_analysis.SORT_NAME, reverse=descending)
        self.scene_table.setRowCount(len(plugins))
        for row, plugin in enumerate(plugins):
            note = plugin.verdict_note or ""
            if plugin.matched:
                note = (note + f" [{plugin.matched}]").strip()
            values = (plugin.title, plugin.class_name or "—", plugin.class_id or "—",
                      plugin.verdict_label, note or "—")
            for column, value in enumerate(values):
                cell = QTableWidgetItem(str(value))
                cell.setToolTip(str(value))
                self.scene_table.setItem(row, column, cell)
        self._update_scene_summary()

    # --- §12 / §20 A04: проверка работоспособности (3ds Max ЗАПУЩЕН пользователем) ---
    def refresh_health_table(self) -> None:
        """Список для проверки: записи реестра программы + найденное сканом «вне программы»."""
        items = health_check.collect_items(get_registry(), self._install_targets())
        self._health_all_items = items
        self._health_results = []
        self.apply_health_filters()
        self.health_summary.setText(f"Проверено: 0 (в списке: {len(items)})")
        self.health_status.setText("3ds Max: проверка не выполнялась")
        self.log_msg(f"🩺 Список для проверки обновлён: {len(items)} "
                     f"(где искали: {health_check.SOURCES_TEXT})")

    def apply_health_filters(self) -> None:
        """§20 A04 / §33: фильтр (своё/чужое, вид, поиск) и сортировка списка проверки."""
        key, descending = self.health_header.sort_choice(*self.health_bar.sort_choice())
        items = health_check.sort_items(
            health_check.filter_items(
                self._health_all_items,
                origin=self.health_origin.currentData() or health_check.ORIGIN_ALL,
                kind=self.health_kind.currentData() or "",
                query=self.health_search.text()),
            key or health_check.SORT_NAME, reverse=descending)
        self._health_items = items
        self.health_table.setRowCount(len(items))
        for row, item in enumerate(items):
            check_cell = QTableWidgetItem("")
            check_cell.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
            check_cell.setCheckState(Qt.CheckState.Unchecked)
            self.health_table.setItem(row, 0, check_cell)
            # 1 — имя, 2 — тип, 3 — версия Max, 4 — своё/чужое, 5 — где искал,
            # 6 — статус (заполняется проверкой), 7 — примечание
            values = (item.name, item.kind_label, item.version or "—", item.origin_label,
                      item.path_label, "", "")
            for offset, value in enumerate(values):
                cell = QTableWidgetItem(str(value))
                cell.setToolTip(str(value))
                self.health_table.setItem(row, offset + 1, cell)

    def set_all_health_checked(self, checked: bool) -> None:
        """Отметить все / снять все флажки в таблице проверки."""
        state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        for row in range(self.health_table.rowCount()):
            cell = self.health_table.item(row, 0)
            if cell is not None:
                cell.setCheckState(state)

    def _health_checked_items(self) -> List[health_check.CheckItem]:
        """Отмеченные флажками компоненты (в порядке таблицы)."""
        selected: List[health_check.CheckItem] = []
        for row in range(min(self.health_table.rowCount(), len(self._health_items))):
            cell = self.health_table.item(row, 0)
            if cell is not None and cell.checkState() == Qt.CheckState.Checked:
                selected.append(self._health_items[row])
        return selected

    def _health_selected_version(self) -> str:
        """§20 A04: какой лог Max смотреть — выбранная версия, любая или конкретная."""
        data = self.health_version.currentData()
        if data is None:                       # «Как при установке (выбранная версия)»
            ver = self.ver.currentData()
            return str(ver.get("version", "")) if ver else ""
        return str(data)

    def run_health_check(self) -> None:
        """Проверить отмеченные скрипты: процесс 3ds Max, его лог и файлы на диске."""
        items = self._health_checked_items()
        if not items:
            self.health_summary.setText(
                "Проверено: 0 — отметьте скрипты (или «Выбрать все»)")
            self.log_msg("⚠️ Проверка не запущена: не отмечено ни одного скрипта")
            return
        version = self._health_selected_version()
        context = health_check.build_context(version=version)
        results = health_check.check_items(items, context)
        self._health_results = results
        row_of = {id(item): row for row, item in enumerate(self._health_items)}
        for result in results:
            row = row_of.get(id(result.item))
            if row is None:
                continue
            self.health_table.setItem(row, 6, QTableWidgetItem(result.status_label))
            self.health_table.setItem(row, 7, QTableWidgetItem(result.message))
        status = f"{context.processes_label} · {context.log_label} · {context.bridge_label}"
        if context.note:
            status += f" · {context.note}"
        self.health_status.setText(status)
        self.health_summary.setText(health_check.summary_line(results))
        for line in health_check.format_report(results, context).splitlines():
            self.log_msg(line)

    # --- §13 (B20): оценка системы — железо под версию 3ds Max и под сцену .max ---
    def refresh_estimate_versions(self) -> None:
        """Список версий для оценки: установленные Max + версии из справочника требований."""
        current = self.estimate_version.currentData()
        installed: List[str] = []
        for version in MaxDetector.get_versions():
            year = str(version.get("version") or "").strip()
            if year and year not in installed:
                installed.append(year)
        years = sorted(set(installed) | set(system_estimate.available_versions()),
                       key=lambda year: int(year) if year.isdigit() else 0, reverse=True)
        self.estimate_version.blockSignals(True)
        self.estimate_version.clear()
        for year in years:
            label = f"3ds Max {year}"
            label += " (установлена)" if year in installed else " (справочник)"
            self.estimate_version.addItem(label, userData=year)
        if current in years:
            self.estimate_version.setCurrentIndex(years.index(current))
        self.estimate_version.blockSignals(False)

    def refresh_system_estimate(self, verbose: bool = False) -> None:
        """Перечитать железо (только чтение) и показать сводку в строке вкладки."""
        try:
            info = system_estimate.collect_system()
        except Exception as error:              # чтение железа не должно ронять окно
            self._system_info = None
            self.system_summary.setText(
                f"🖥 Оценка системы: не удалось прочитать железо — {error}")
            return
        self._system_info = info
        self.system_summary.setText("🖥 " + info.summary_line())
        if verbose:
            self.log_msg("🖥 Железо перечитано: " + info.summary_line())

    @Slot(int)
    def on_estimate_version_changed(self, _index: int = -1) -> None:
        """Смена версии в списке — сразу пересчитать оценку (без записи в журнал)."""
        if self.estimate_version.currentData():
            self.run_system_estimate(verbose=False)

    def run_system_estimate(self, verbose: bool = True) -> None:
        """Оценка системы для выбранной версии Max: вердикт + таблица «что / требуется / есть»."""
        year = self.estimate_version.currentData()
        if not year:
            year = str(self.estimate_version.currentText()).strip()
        if self._system_info is None:
            self.refresh_system_estimate()
        estimate = system_estimate.estimate_for_max(year, system=self._system_info)
        self._system_estimate = estimate
        evidence = (estimate.requirements_evidence or "").strip()
        evidence_note = f"; требования: {evidence}" if evidence else ""
        self.estimate_verdict.setText(
            f"Вердикт: {estimate.verdict_label} — {estimate.message} "
            f"(оценка, не гарантия{evidence_note})")
        # §33 A01/A02: строки оценки — в модель, показ через фильтры и сортировку
        self._estimate_details = list(estimate.details)
        self._refresh_estimate_filters()
        self.apply_estimate_filters()
        if verbose:
            for line in system_estimate.format_system_estimate(estimate).splitlines():
                self.log_msg(line)

    # --- §33 A01/A02: фильтры и сортировка таблицы «Оценка системы» ---
    def _refresh_estimate_filters(self) -> None:
        """§33: значения фильтра «Оценка» — по строкам таблицы параметров."""
        self._fill_filter_combo(self.estimate_level,
                                [("все оценки", "")]
                                + [(label, label) for label in
                                   system_estimate.detail_levels(self._estimate_details)])

    def apply_estimate_filters(self) -> None:
        """§33 A01/A02: поиск/оценка и сортировка таблицы «Оценка системы»."""
        key, descending = self.estimate_header.sort_choice(*self.estimate_bar.sort_choice())
        details = system_estimate.sort_details(
            system_estimate.filter_details(
                self._estimate_details, query=self.estimate_search.text(),
                level=self.estimate_level.currentData() or ""),
            key or system_estimate.DETAIL_SORT_PARAM, reverse=descending)
        self.estimate_table.setRowCount(len(details))
        for row, detail in enumerate(details):
            values = (detail.title, detail.required, detail.actual,
                      detail.level_label, detail.note or "—")
            for column, value in enumerate(values):
                cell = QTableWidgetItem(str(value))
                cell.setToolTip(str(value))
                self.estimate_table.setItem(row, column, cell)

    def run_scene_estimate(self, verbose: bool = True) -> None:
        """Оценка сцены .max по последнему результату «Анализа сцены» и железу компьютера."""
        if self._system_info is None:
            self.refresh_system_estimate()
        estimate = system_estimate.estimate_for_scene(self._scene_result,
                                                      system=self._system_info)
        self._scene_estimate = estimate
        self.scene_estimate_label.setText("🎬 " + estimate.summary_line())
        self.scene_estimate_view.setPlainText("\n".join(estimate.detail_lines()))
        if verbose:
            for line in system_estimate.format_scene_estimate(estimate).splitlines():
                self.log_msg(line)

    def delete_selected(self):
        """Полное удаление выбранного (§8): файлы, обёртки, Startup и запись реестра.

        При запущенном 3ds Max — блокировка. Для «чужого» (вне программы) — предупреждение
        и попытка найти/удалить по стандартным путям и имени (с логированием результата).
        """
        selected_rows = sorted({item.row() for item in self.installed_table.selectedItems()})
        if not selected_rows:
            QMessageBox.information(self, "Удаление", "Не выбрано ни одной записи.")
            return
        if is_max_running():
            QMessageBox.warning(self, "⚠️ Max запущен",
                                "Закройте 3ds Max перед удалением: файлы могут быть заняты.")
            self.log_msg("⛔ Удаление отменено: 3ds Max запущен")
            return

        metas: List[Dict[str, Any]] = []
        for row in selected_rows:
            item = self.installed_table.item(row, 0)
            metas.append((item.data(Qt.UserRole) if item else None) or {})
        own = [meta for meta in metas if meta.get("kind") == "registry"]
        foreign = [meta for meta in metas if meta.get("kind") == "foreign"]

        text = (f"Удалить выбранные компоненты ({len(metas)} шт.)?\n"
                "Будут удалены установленные файлы, .mcr-обёртки, Startup-скрипты и записи реестра.")
        if foreign:
            text += ("\n\n⚠️ Среди выбранных есть установленные вне программы (вручную).\n"
                     "Вычищено может быть не всё, пути неизвестны (устанавливалось вручную);\n"
                     "программа попытается найти и удалить по стандартным путям и имени.")
        reply = QMessageBox.question(self, "Подтверждение удаления", text,
                                     QMessageBox.Yes | QMessageBox.No)
        if reply != QMessageBox.Yes:
            return

        reg = get_registry()
        targets = self._install_targets()
        removed_count = 0
        for meta in own:
            key = str(meta.get("key", ""))
            entry = reg.get(key)
            if entry is None:
                continue
            report = uninstall_record(key, entry, targets)
            for line in report.logs:
                self.log_msg(line)
            if report.ok:
                remove_from_registry(key)
                removed_count += len(report.dest)
                self.log_msg(f"🗑 Удалено «{key}» (файлов/папок: {len(report.dest)})")
            elif report.handler == "UnknownInstaller":
                remove_from_registry(key)
                self.log_msg(f"⚠️ {report.message}: «{key}» — запись реестра удалена")
            else:
                self.log_msg(f"❌ Не удалось удалить «{key}»: {report.message}")
        for meta in foreign:
            component = meta.get("component")
            if component is None:
                continue
            result = remove_foreign(component, targets, REGISTRY_FILE)
            for line in result.logs:
                self.log_msg(line)
            removed_count += len(result.removed)
            if result.failed:
                self.log_msg(f"❌ «{component.name}»: не удалось удалить объектов — "
                             f"{len(result.failed)}")
        self.refresh_installed_table()
        self.log_msg(f"Удаление завершено. Удалено файлов/папок: {removed_count}")
        QMessageBox.information(self, "Удаление",
                                f"Удалено файлов/папок: {removed_count}\n"
                                "Подробности — в «Журнале».")

    def check_max_state(self):
        running = is_max_running()
        if running:
            self.max_status.setText("⛔ 3ds Max ЗАПУЩЕН")
            self.max_status.setStyleSheet("font-weight:bold; color:#e74c3c;")
        else:
            self.max_status.setText("✅ 3ds Max ВЫКЛЮЧЕН")
            self.max_status.setStyleSheet("font-weight:bold; color:#27ae60;")
        self.update_deploy_button_state()

    def update_deploy_button_state(self):
        has_files = self.list.count() > 0
        has_version = self.ver.currentData() is not None
        max_ok = not (is_max_running() and self.chk_max.isChecked())
        self.btn_deploy.setEnabled(has_files and has_version and max_ok)

    def _version_label(self, version: Dict[str, Any]) -> str:
        """§10: подпись версии в комбобоксе — «3ds Max 2024 (ENU)», для 32-bit — «(DEU, 32-bit)»."""
        label = f"3ds Max {version['version']} ({version.get('language', 'ENU')}"
        if version.get("bits") == 32:
            label += ", 32-bit"
        return label + ")"

    def _remember_version_selection(self, _index: int = -1) -> None:
        """§10: запомнить выбор пользователя (`version_selection.json`)."""
        data = self.ver.currentData()
        if data:
            save_selected_version(str(data.get("version", "")), str(data.get("path", "")))

    @staticmethod
    def _selection_index(versions: List[Dict[str, Any]], saved: Optional[Dict[str, Any]]) -> int:
        """§10: индекс сохранённого выбора — сначала версия+путь, затем версия, иначе 0."""
        if saved:
            want_version = str(saved.get("version") or "")
            want_path = str(saved.get("path") or "")
            for index, version in enumerate(versions):
                if (str(version.get("version")) == want_version
                        and str(version.get("path")) == want_path):
                    return index
            for index, version in enumerate(versions):
                if str(version.get("version")) == want_version:
                    return index
        return 0

    def load_versions(self, force_refresh: bool = False, interactive: bool = False):
        """§10 (B16): все найденные версии Max (новые сверху), выбор пользователя сохраняется.

        `interactive=True` (кнопка «Обновить список версий») — при 0 версий показывается
        поясняющее окно; при запуске программы — только строка в комбобоксе (без модального
        окна до показа главного окна).
        """
        current = self.ver.currentData()
        if current:
            saved: Optional[Dict[str, Any]] = {"version": current.get("version", ""),
                                               "path": current.get("path", "")}
        else:
            saved = load_selected_version() or None
        self.ver.blockSignals(True)
        self.ver.clear()
        versions = MaxDetector.get_versions(force_refresh)
        if not versions:
            self.ver.addItem(NO_MAX_MESSAGE, userData=None)
            self.log_msg("❌ 3ds Max не найден — установите 3ds Max и нажмите «Обновить список версий»")
        else:
            for version in versions:
                self.ver.addItem(self._version_label(version), userData=version)
            self.ver.setCurrentIndex(self._selection_index(versions, saved))
        self.ver.blockSignals(False)
        if versions:
            self._remember_version_selection()
        elif interactive:
            QMessageBox.information(self, "3ds Max не найден", NO_MAX_DETAIL)
        self.refresh_max_choice_lists()   # §20: версии Max для «Окружения» и проверки
        self.update_deploy_button_state()

    def open_folder(self):
        data = self.ver.currentData()
        if data:
            scripts_path = data.get("scripts")
            if scripts_path:
                Path(scripts_path).mkdir(parents=True, exist_ok=True)
                os.startfile(str(scripts_path))
            else:
                QMessageBox.warning(self, "Нет папки", "Путь к папке scripts не определён.")
        else:
            QMessageBox.warning(self, "Ошибка", "Не выбрана версия 3ds Max")

    def prepare_drop_to_max(self):
        """Минимальный drag-and-drop в окно Max (§9): собрать файлы очереди в папку и открыть её.

        Перетаскивание программа не эмулирует (аудит — `maxdrop.py` и
        `requirements-audit.md` §5.10): файлы копируются в `…\\AutoDeploy\\DropToMax`,
        пользователь перетаскивает их в окно 3ds Max сам.
        """
        files = [Path(self.list.item(i).text()) for i in range(self.list.count())]
        if not files:
            QMessageBox.information(self, "Нет файлов",
                                    "Очередь пуста — добавьте файлы (.ms, .mcr, .mzp), "
                                    "которые нужно перетащить в 3ds Max.")
            return
        prep = maxdrop.prepare_drop_folder(files)
        for line in prep.logs:
            self.log_msg(line)
        if prep.folder is None:
            QMessageBox.warning(self, "Перетаскивание в 3ds Max",
                                "Не удалось создать папку для перетаскивания — "
                                "подробности в «Журнале».")
            return
        try:
            os.startfile(str(prep.folder))
        except OSError as e:
            self.log_msg(f"⚠️ Не удалось открыть папку {prep.folder}: {e}")
        QMessageBox.information(self, "Перетаскивание в 3ds Max",
                                f"Файлов подготовлено: {len(prep.copied)}\n"
                                f"Папка: {prep.folder}\n\n"
                                "Перетащите нужный файл из этой папки в окно 3ds Max.\n"
                                "Программа перетаскивание не эмулирует: надёжного программного "
                                "способа бросить файл в окно Max нет — файл обработает сам Max.")

    def log_msg(self, msg: str):
        self.log_view.append(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")
        log_message(msg)

    def start_deploy(self):
        data = self.ver.currentData()
        if not data:
            QMessageBox.warning(self, "Ошибка", "Не выбрана версия 3ds Max!")
            return

        if is_max_running() and self.chk_max.isChecked():
            QMessageBox.warning(self, "⚠️ Max запущен", "Закройте 3ds Max перед установкой.")
            return

        files = [self.list.item(i).text() for i in range(self.list.count())]
        if not files:
            QMessageBox.information(self, "Нет файлов", "Очередь пуста.")
            return

        version = data['version']
        overwrite_flags = {}
        # Проверяем каждый файл на уже установленный и запрашиваем перезапись
        for file_path in files:
            filename = Path(file_path).name
            if is_already_installed(filename, version):
                reply = QMessageBox.question(
                    self,
                    "Файл уже установлен",
                    f"Файл '{filename}' уже установлен для 3ds Max {version}.\nПерезаписать?",
                    QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel
                )
                if reply == QMessageBox.Cancel:
                    return  # Отмена всей установки
                overwrite_flags[filename] = (reply == QMessageBox.Yes)
            else:
                overwrite_flags[filename] = True  # Не установлен, можно устанавливать

        self.clear_report_table()
        self.log_msg("🚀 Начало установки...")
        self.btn_deploy.setEnabled(False)
        self.prog.setMaximum(len(files))
        self.prog.setValue(0)

        self.worker = InstallWorker(files, data, self.chk_max.isChecked(), overwrite_flags,
                                    check_compat=self.chk_compat.isChecked())
        self.worker.progress.connect(self.prog.setValue)
        self.worker.log.connect(self.log_msg)
        self.worker.report.connect(self.add_report_row)
        self.worker.finished.connect(self.on_install_finished)
        self.worker.start()

    @Slot(int)
    def on_install_finished(self, success_count: int):
        self.list.clear()
        self.btn_deploy.setEnabled(True)
        self.prog.reset()
        self.refresh_installed_table()
        QMessageBox.information(self, "✅ Готово",
            f"Успешно установлено: {success_count}\n"
            "Перезапустите 3ds Max. При запуске появится уведомление.\n"
            "Если устанавливался MZP-архив, установочный скрипт выполнится автоматически при следующем запуске.")
        self.log_msg(f"Установка завершена. Успешно: {success_count}")
        self.check_max_state()
        self.worker = None

    def closeEvent(self, event):
        # §29 D01: дописать незаписанные ширины колонок (таймер мог не успеть)
        for keeper in self._column_keepers.values():
            try:
                keeper.save()
            except Exception:
                pass
        if self._scene_worker is not None and self._scene_worker.isRunning():
            self._scene_worker.wait(5000)     # §12: дождаться анализа сцены (3dsmaxbatch)
        if self.worker and self.worker.isRunning():
            reply = QMessageBox.question(self, "Установка выполняется",
                                         "Прервать установку и выйти?",
                                         QMessageBox.Yes | QMessageBox.No)
            if reply == QMessageBox.Yes:
                self.worker.terminate()
                self.worker.wait()
                _INSTANCE_LOCK.release()
                event.accept()
            else:
                event.ignore()
        else:
            _INSTANCE_LOCK.release()
            event.accept()

# --- Точка входа ---
if __name__ == "__main__":
    try:
        app = QApplication(sys.argv)
        window = MainWindow()
        window.show()
        sys.exit(app.exec())
    except Exception as e:
        print(f"❌ КРИТИЧЕСКАЯ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()
        if sys.stdin is not None and sys.stdin.isatty():
            input("Нажмите Enter для выхода...")