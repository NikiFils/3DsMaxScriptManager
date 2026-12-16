import os
import sys
import winreg
import re
import ctypes
import importlib.util
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, List, Any, Tuple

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

# --- Проверка зависимостей (до импорта Qt: без PySide6 не работает даже сообщение об ошибке) ---
def _module_present(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def _fail_missing_module(module: str):
    """Сказать, какого модуля не хватает и как его поставить тем же интерпретатором, и выйти."""
    hint = f'"{sys.executable}" -m pip install {module}'
    msg = f"Не найден модуль {module}.\nУстановите: {hint}"
    print(f"❌ {msg}", file=sys.stderr)
    try:
        # Окно — только если Qt есть и QApplication можно создать:
        # QMessageBox без QApplication роняет процесс.
        from PySide6.QtWidgets import QApplication, QMessageBox
        app = QApplication.instance() or QApplication(sys.argv)
        QMessageBox.critical(None, "Ошибка", msg)
    except Exception:
        pass
    sys.exit(1)


for _required_module in ("PySide6", "psutil"):
    if not _module_present(_required_module):
        _fail_missing_module(_required_module)

import psutil  # noqa: E402

# --- Импорт Qt ---
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QListWidget, QComboBox, QProgressBar, QTextEdit, QCheckBox, QFileDialog,
    QMessageBox, QWidget, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QDialog, QDialogButtonBox
)
from PySide6.QtCore import Qt, QTimer, Signal, QThread, Slot
from PySide6.QtGui import QDragEnterEvent, QAction, QKeySequence

# --- Метаданные программы: единый источник для окон «О программе»/«Справка» ---
from app_meta import APP_NAME, APP_TITLE, APP_AUTHOR, APP_VERSION

# --- Обработчики установки (§7) и удаления + техпроверка (§8): ядро без Qt — `installers.py` ---
from installers import Target, MzpInstaller, install_file, uninstall_record, verify_install

# --- Реестр установленного (§8): атомарная запись — `registry_store.py` ---
import registry_store

# --- Скан установленного (B17) и удаление «чужого» (§8): ядро без Qt — `inventory.py` ---
from inventory import KIND_LABELS, scan_installed, remove_foreign

# --- Совместимость с выбранной версией Max (§9, B15): предупреждение, не запрет — `compat.py` ---
import compat

# --- Перетаскивание файлов в окно Max (§9, B15): подготовка папки — `maxdrop.py` ---
import maxdrop

# Подписи колонки «Источник» таблицы «Установленные скрипты» (§8)
ORIGIN_OWN_LABEL = "установлено программой"
ORIGIN_FOREIGN_LABEL = "вне программы (вручную)"

# Что принимает очередь: прежние типы + новые плагины (§9, B15: .dlu, .dlt, .flt)
QUEUE_EXTENSIONS = ('.ms', '.mcr', '.py', '.dlm', '.dll', '.mzp', '.mse',
                    '.dlu', '.dlt', '.flt')

# --- Права администратора: после проверок, чтобы ошибки зависимостей были видны до UAC ---
run_as_admin()

# --- Конфигурация и пути ---
APP_DIR = Path(__file__).parent.resolve()
LOG_DIR = Path(os.environ["LOCALAPPDATA"]) / "AutoDeploy"
LOG_DIR.mkdir(parents=True, exist_ok=True)

LOG_FILE = LOG_DIR / "install_log.txt"
DEBUG_LOG_FILE = LOG_DIR / "install_debug.log"
ERROR_LOG_FILE = LOG_DIR / "error_log.txt"
REGISTRY_FILE = LOG_DIR / "registry.json"

# --- Логирование ---
def log_message(msg: str, level: str = "INFO"):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{ts}] {level}: {msg}\n"
    print(entry.strip())
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(entry)
        with open(DEBUG_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(entry)
    except Exception:
        pass

def log_error(msg: str):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{ts}] ERROR: {msg}\n"
    try:
        with open(ERROR_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(entry)
    except Exception:
        pass

def clear_logs():
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    header = f"=== НОВАЯ СЕССИЯ: {ts} ===\n{'='*60}\n"
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        f.write(header)
    with open(DEBUG_LOG_FILE, "w", encoding="utf-8") as f:
        f.write(header)
    with open(ERROR_LOG_FILE, "w", encoding="utf-8") as f:
        f.write(f"=== ERRORS: {ts} ===\n")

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

# --- Получение списка логических дисков ---
def get_logical_drives():
    drives = []
    bitmask = ctypes.windll.kernel32.GetLogicalDrives()
    for letter in range(26):
        if bitmask & (1 << letter):
            drives.append(chr(65 + letter) + ":\\")
    return drives

# --- Детектор версий 3ds Max (§6: все версии, год из внутреннего номера, папка «- 64bit») ---
class MaxDetector:
    _cache: Optional[List[Dict[str, Any]]] = None
    EXCLUDE_KEYWORDS = ['collector', 'utility', 'sdk', 'server', 'network', 'license', 'manager', 'megarender']

    @classmethod
    def _is_valid_max_root(cls, max_root: Path) -> bool:
        if not (max_root / "3dsmax.exe").exists():
            return False
        path_lower = str(max_root).lower()
        for keyword in cls.EXCLUDE_KEYWORDS:
            if keyword in path_lower:
                return False
        return True

    # Внутренний номер версии → год релиза: 12.0 = 3ds Max 2010, 16.0 = 2014, 24.0 = 2022, 26.0 = 2024
    INTERNAL_YEAR_OFFSET = 1998

    @classmethod
    def _to_year(cls, ver: str) -> str:
        """'26.0' → '2024' (внутренний номер), '2024' → '2024' (год), иначе — как есть."""
        text = str(ver).strip()
        if re.fullmatch(r"\d{4}", text):
            return text
        match = re.fullmatch(r"(\d+)(?:\.\d+)?", text)
        if match and int(match.group(1)) >= 12:
            return str(int(match.group(1)) + cls.INTERNAL_YEAR_OFFSET)
        return text

    @classmethod
    def _user_locale_dir(cls, ver: str) -> Tuple[Path, str]:
        """Папка настроек пользователя: «<год> - 64bit» (2014+), иначе «<год>» (её и берём
        самую свежую). Язык — из настоящих папок локалей (ENU, DEU, …); «ENU — копия» и
        прочее отбрасывается, при нескольких локалях приоритет у ENU, иначе — самая свежая."""
        autodesk_dir = Path(os.environ["LOCALAPPDATA"]) / "Autodesk" / "3dsMax"
        candidates = [autodesk_dir / f"{ver} - 64bit", autodesk_dir / ver]
        existing = [p for p in candidates if p.is_dir()]
        with_ini = [p for p in existing if (p / "3dsmax.ini").is_file()]
        user_base = (with_ini or existing or [candidates[1]])[0]

        locales = []
        if user_base.is_dir():
            locales = [f for f in user_base.iterdir() if f.is_dir() and re.fullmatch(r"[A-Z]{3}", f.name)]
        if locales:
            enu = [f for f in locales if f.name == "ENU"]
            user_locale = enu[0] if enu else max(locales, key=lambda p: p.stat().st_mtime)
            language = user_locale.name
        else:
            user_locale = user_base / "ENU"
            language = "ENU"
        return user_locale, language

    @classmethod
    def _add_version_from_path(cls, max_root: Path, ver: str, versions: List[Dict], found_paths: set):
        max_root = max_root.resolve()
        str_path = str(max_root)
        if str_path in found_paths:
            return
        if not cls._is_valid_max_root(max_root):
            log_message(f"⏭️ Пропущена нестандартная установка: {max_root}")
            return

        ver = cls._to_year(ver)
        scripts_system = max_root / "scripts"
        plugins_system = max_root / "plugins"
        user_locale, language = cls._user_locale_dir(ver)
        usermacros = user_locale / "usermacros"
        scripts_user = user_locale / "scripts"
        startup = user_locale / "Scripts" / "Startup"

        versions.append({
            "version": ver,
            "path": str_path,
            "type": "system",
            "scripts": scripts_system,
            "plugins": plugins_system,
            "usermacros": usermacros,
            "scripts_user": scripts_user,
            "startup": startup,
            "root": max_root,
            "language": language
        })
        found_paths.add(str_path)
        log_message(f"✅ Найдена версия {ver}: {max_root}")

    @classmethod
    def get_versions(cls, force_refresh: bool = False) -> List[Dict[str, Any]]:
        if cls._cache is not None and not force_refresh:
            return cls._cache

        versions = []
        found_paths = set()

        # 1. Реестр Autodesk\3dsMax
        for reg_path in [r"SOFTWARE\Autodesk\3dsMax", r"SOFTWARE\WOW6432Node\Autodesk\3dsMax"]:
            try:
                key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, reg_path)
                num_subkeys = winreg.QueryInfoKey(key)[0]
                for i in range(num_subkeys):
                    ver = winreg.EnumKey(key, i)
                    try:
                        loc = None
                        try:
                            with winreg.OpenKey(key, f"{ver}\\Setup") as subkey:
                                loc = winreg.QueryValueEx(subkey, "Location")[0]
                        except FileNotFoundError:
                            with winreg.OpenKey(key, ver) as ver_key:
                                # 2014+: путь лежит значениями прямо в ключе версии (Location / Installdir)
                                for value_name in ("Location", "Installdir"):
                                    try:
                                        loc = winreg.QueryValueEx(ver_key, value_name)[0]
                                        break
                                    except FileNotFoundError:
                                        continue
                                if not loc:
                                    num_sub, _, _ = winreg.QueryInfoKey(ver_key)
                                    for j in range(num_sub):
                                        sub_name = winreg.EnumKey(ver_key, j)
                                        if sub_name.startswith("MAX-"):
                                            try:
                                                with winreg.OpenKey(ver_key, sub_name) as sub:
                                                    loc = winreg.QueryValueEx(sub, "Installdir")[0]
                                                    break
                                            except Exception:
                                                continue
                        if loc and os.path.exists(loc):
                            cls._add_version_from_path(Path(loc), ver, versions, found_paths)
                    except Exception as e:
                        log_error(f"Ошибка чтения реестра для версии {ver}: {e}")
            except Exception as e:
                log_error(f"Ошибка открытия ключа реестра {reg_path}: {e}")

        # 2. Uninstall
        for uninst_path in [r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
                            r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"]:
            try:
                key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, uninst_path)
                num = winreg.QueryInfoKey(key)[0]
                for i in range(num):
                    subkey_name = winreg.EnumKey(key, i)
                    try:
                        with winreg.OpenKey(key, subkey_name) as subkey:
                            display_name = winreg.QueryValueEx(subkey, "DisplayName")[0]
                            if "3ds Max" in display_name:
                                lower_name = display_name.lower()
                                if any(kw in lower_name for kw in cls.EXCLUDE_KEYWORDS):
                                    continue
                                loc = None
                                try:
                                    loc = winreg.QueryValueEx(subkey, "InstallLocation")[0]
                                except:
                                    try:
                                        icon_path = winreg.QueryValueEx(subkey, "DisplayIcon")[0]
                                        if icon_path:
                                            loc = str(Path(icon_path).parent)
                                    except:
                                        pass
                                if loc and os.path.exists(loc):
                                    ver_match = re.search(r'(\d{4}(?:\.\d+)?)', display_name)
                                    ver = ver_match.group(1) if ver_match else subkey_name
                                    root = Path(loc)
                                    # AdODIS пишет InstallLocation = «C:\Program Files\Autodesk»
                                    # без папки версии — пробуем «<InstallLocation>\3ds Max <год>»
                                    if not (root / "3dsmax.exe").exists() and ver.isdigit():
                                        candidate = root / f"3ds Max {ver}"
                                        if (candidate / "3dsmax.exe").exists():
                                            root = candidate
                                    cls._add_version_from_path(root, ver, versions, found_paths)
                    except:
                        continue
            except Exception as e:
                log_error(f"Ошибка сканирования Uninstall: {e}")

        # 3. Поиск по папкам
        if not versions or force_refresh:
            search_roots = []
            for drive in get_logical_drives():
                search_roots.extend([
                    Path(drive) / "Program Files",
                    Path(drive) / "Program Files (x86)",
                    Path(drive) / "Autodesk",
                ])
            for root_path in search_roots:
                if not root_path.exists():
                    continue
                try:
                    for item in root_path.iterdir():
                        if not item.is_dir():
                            continue
                        if "3ds Max" in item.name or "3dsMax" in item.name:
                            if any(kw in item.name.lower() for kw in cls.EXCLUDE_KEYWORDS):
                                continue
                            max_exe = item / "3dsmax.exe"
                            if max_exe.exists():
                                ver_match = re.search(r'(\d{4})', item.name)
                                ver = ver_match.group(1) if ver_match else "unknown"
                                cls._add_version_from_path(item, ver, versions, found_paths)
                            else:
                                for sub_item in item.iterdir():
                                    if sub_item.is_dir() and (sub_item / "3dsmax.exe").exists():
                                        ver_match = re.search(r'(\d{4})', sub_item.name)
                                        ver = ver_match.group(1) if ver_match else "unknown"
                                        cls._add_version_from_path(sub_item, ver, versions, found_paths)
                except PermissionError:
                    continue

        # Удаление дубликатов
        unique_versions = {}
        for v in versions:
            key = f"{v['version']}_{v['path']}"
            if key not in unique_versions:
                unique_versions[key] = v
        versions = list(unique_versions.values())

        def version_key(v):
            parts = v['version'].split('.')
            try:
                return int(parts[0])
            except:
                return 0
        versions.sort(key=version_key, reverse=True)

        cls._cache = versions
        return versions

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
                self.log.emit("⛔ Установка прервана: 3ds Max запущен.")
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

    def _create_notification_script(self, startup_dir: Path, installed_files: List[str]):
        startup_dir = Path(startup_dir)
        startup_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        script_path = startup_dir / f"AutoDeploy_Notification_{timestamp}.ms"
        file_list_str = ", ".join(f'"{f}"' for f in installed_files)
        # Используем правильный синтаксис MaxScript с проверкой на пустой массив
        script_content = f'''-- AutoDeploy Notification {timestamp}
local installedFiles = #({file_list_str})
local msg = ""
if installedFiles.count == 1 then (
    msg = "Был установлен / обновлён скрипт:\\n\\n" + installedFiles[1]
) else if installedFiles.count > 1 then (
    msg = "Были установлены / обновлены скрипты:\\n\\n"
    for i = 1 to installedFiles.count do (
        msg += "• " + installedFiles[i] + "\\n"
    )
) else (
    msg = "Установка завершена."
)
messageBox msg title:"AutoDeploy" icon:#information
-- Удаляем себя после показа
deleteFile (getThisScriptFilename())
'''
        script_path.write_text(script_content, encoding='utf-8')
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
        "Основные действия:",
        "1. Перетащите файлы (" + ", ".join(QUEUE_EXTENSIONS) + ") в верхнюю область окна",
        "   или нажмите на неё и выберите файлы.",
        "2. Выберите версию 3ds Max в списке «Версия 3ds Max».",
        "3. При необходимости включите «Блок если Max запущен» — пока 3ds Max открыт,",
        "   установка не идёт.",
        "4. Нажмите «Установить». Результат по каждому файлу — в таблице «Отчёт установки».",
        "5. Установленные скрипты — в таблице «Установленные скрипты»: свои (записи реестра",
        "   программы) и найденные сканом по стандартным папкам 3ds Max с пометкой",
        "   «вне программы (вручную)».",
        "6. «Удалить выбранное» удаляет выбранные компоненты: файлы, .mcr-обёртки,",
        "   Startup-скрипты и записи реестра. Для установленного вручную — предупреждение и",
        "   попытка найти/удалить по стандартным путям и имени (вычищено может быть не всё).",
        "   При запущенном 3ds Max удаление заблокировано — закройте Max.",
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
        "  • .ms, .py, .mse — в папку scripts выбранной версии 3ds Max;",
        "  • .mcr — в usermacros;",
        "  • .dll, .dlm — в plugins;",
        "  • .dlu, .dlt, .flt — в plugins; если рядом есть PackageContents.xml — пакет",
        "    целиком ставится в ApplicationPlugins (ProgramData → Program Files → %APPDATA%);",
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
        "  • «Открыть папку скриптов» — открыть папку scripts выбранной версии;",
        "  • логи и реестр установок: %LOCALAPPDATA%\\AutoDeploy.",
        "",
        "Горячие клавиши:",
        "  F1 — эта справка.",
        "",
        f"Версия программы: {APP_VERSION}",
    ])


class InfoDialog(QDialog):
    """Простое окно с текстом и кнопкой «Закрыть» — для «О программе» и «Справки»."""

    def __init__(self, title: str, text: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(640, 520)
        layout = QVBoxLayout(self)
        view = QTextEdit(self)
        view.setReadOnly(True)
        view.setPlainText(text)
        layout.addWidget(view)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText("Закрыть")
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


def build_about_dialog(parent=None) -> QDialog:
    """Собрать окно «О программе» (заголовок — из app_meta.py)."""
    return InfoDialog(f"О программе — {APP_TITLE}", about_text(), parent)


def build_help_dialog(parent=None) -> QDialog:
    """Собрать окно «Справка» (заголовок — из app_meta.py)."""
    return InfoDialog(f"Справка — {APP_TITLE}", help_text(), parent)


# --- Главное окно (возвращён диалог перезаписи) ---
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        # Заголовок — из app_meta.py; пометка администратора, как и раньше
        admin_note = " (Администратор)" if is_admin() else ""
        self.setWindowTitle(f"{APP_TITLE}{admin_note}")
        self.resize(1100, 900)
        self.setup_ui()
        self.load_versions()
        self.refresh_installed_table()
        self.timer = QTimer()
        self.timer.timeout.connect(self.check_max_state)
        self.timer.start(1000)
        clear_logs()
        log_message("Программа запущена с правами администратора", "SYSTEM")
        self.check_max_state()
        self.worker: Optional[InstallWorker] = None

    def setup_ui(self):
        # --- Меню «Справка»: «Справка» (F1) и «О программе» ---
        help_menu = self.menuBar().addMenu("Справка")
        self.action_help = QAction("Справка", self)
        self.action_help.setShortcut(QKeySequence("F1"))
        self.action_help.triggered.connect(self.show_help)
        help_menu.addAction(self.action_help)
        help_menu.addSeparator()
        self.action_about = QAction("О программе", self)
        self.action_about.triggered.connect(self.show_about)
        help_menu.addAction(self.action_about)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)

        self.drop = QLabel("📥 Перетащите файлы\n(" + ", ".join(QUEUE_EXTENSIONS) + ")\n\n💡 Если перетаскивание не работает, нажмите сюда для выбора файлов")
        self.drop.setAlignment(Qt.AlignCenter)
        self.drop.setStyleSheet("QLabel{border:2px dashed #888;padding:20px;background:#f5f5f5;}")
        self.drop.mousePressEvent = self.browse_via_label
        main_layout.addWidget(self.drop)
        self.setAcceptDrops(True)

        self.list = QListWidget()
        self.list.setMinimumHeight(60)
        main_layout.addWidget(QLabel("📋 Очередь:"))
        main_layout.addWidget(self.list)

        self.max_status = QLabel("⏳ Проверка...")
        self.max_status.setStyleSheet("font-weight:bold; color:#555;")
        main_layout.addWidget(self.max_status)

        row = QHBoxLayout()
        self.ver = QComboBox()
        row.addWidget(QLabel("🎯 Версия 3ds Max:"))
        row.addWidget(self.ver)
        row.addStretch()
        self.chk_max = QCheckBox("🛑 Блок если Max запущен")
        self.chk_max.setChecked(True)
        row.addWidget(self.chk_max)
        self.btn_deploy = QPushButton("🚀 Установить")
        self.btn_deploy.setEnabled(False)
        self.btn_deploy.setStyleSheet("QPushButton{background:#4CAF50;color:white;padding:8px;}")
        self.btn_deploy.clicked.connect(self.start_deploy)
        row.addWidget(self.btn_deploy)
        main_layout.addLayout(row)

        btn_row = QHBoxLayout()
        btn_scan = QPushButton("🔍 Обновить список версий")
        btn_scan.clicked.connect(lambda: self.load_versions(force_refresh=True))
        btn_row.addWidget(btn_scan)
        btn_folder = QPushButton("📁 Открыть папку скриптов")
        btn_folder.clicked.connect(self.open_folder)
        btn_row.addWidget(btn_folder)
        # §9: минимальный drag-and-drop в окно Max — подготовить папку и открыть её
        self.btn_dropmax = QPushButton("📂 Подготовить перетаскивание в Max")
        self.btn_dropmax.setToolTip("Собрать файлы очереди в отдельную папку и открыть её: "
                                    "перетащите файл в окно 3ds Max вручную")
        self.btn_dropmax.clicked.connect(self.prepare_drop_to_max)
        btn_row.addWidget(self.btn_dropmax)
        btn_row.addStretch()
        # §9: анализ совместимости (предупреждение, установку не блокирует)
        self.chk_compat = QCheckBox("🔎 Проверять совместимость")
        self.chk_compat.setChecked(True)
        self.chk_compat.setToolTip("Предупреждать, если файл заявлен для другой версии 3ds Max; "
                                   "установку не блокирует")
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

        self.report_table = QTableWidget()
        self.report_table.setColumnCount(4)
        self.report_table.setHorizontalHeaderLabels(["Файл", "Тип", "Куда установлено", "Статус"])
        self.report_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.report_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.report_table.setMinimumHeight(150)
        main_layout.addWidget(self.report_table)

        main_layout.addWidget(QLabel("📜 Журнал:"))
        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumHeight(80)
        main_layout.addWidget(self.log_view)

        main_layout.addWidget(QLabel("📦 Установленные скрипты:"))
        tbl_btn_layout = QHBoxLayout()
        self.btn_refresh_table = QPushButton("🔄 Обновить")
        self.btn_refresh_table.clicked.connect(self.refresh_installed_table)
        self.btn_delete_selected = QPushButton("❌ Удалить выбранное")
        self.btn_delete_selected.clicked.connect(self.delete_selected)
        tbl_btn_layout.addWidget(self.btn_refresh_table)
        tbl_btn_layout.addWidget(self.btn_delete_selected)
        tbl_btn_layout.addStretch()
        main_layout.addLayout(tbl_btn_layout)

        self.installed_table = QTableWidget()
        self.installed_table.setColumnCount(6)
        self.installed_table.setHorizontalHeaderLabels(
            ["Имя", "Тип", "Версия Max", "Путь", "Дата", "Источник"])
        self.installed_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.installed_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.installed_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        main_layout.addWidget(self.installed_table)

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
        for f in files:
            self.list.addItem(f)

    def dragEnterEvent(self, e: QDragEnterEvent):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        for url in e.mimeData().urls():
            file_path = url.toLocalFile()
            if Path(file_path).suffix.lower() in QUEUE_EXTENSIONS:
                self.list.addItem(file_path)
            else:
                self.log_msg(f"⚠️ Пропущен неподдерживаемый файл: {Path(file_path).name}")

    def clear_report_table(self):
        self.report_table.setRowCount(0)
        self.log_msg("Отчёт очищен")

    def add_report_row(self, filename: str, filetype: str, dest_path: str, status: bool, error_msg: str = ""):
        row = self.report_table.rowCount()
        self.report_table.insertRow(row)
        self.report_table.setItem(row, 0, QTableWidgetItem(filename))
        self.report_table.setItem(row, 1, QTableWidgetItem(filetype))
        self.report_table.setItem(row, 2, QTableWidgetItem(dest_path))
        status_text = "✅ Успешно" if status else f"❌ Ошибка: {error_msg}"
        if status and error_msg:          # §9: предупреждение о совместимости рядом с успехом
            status_text += f" ⚠️ {error_msg}"
        self.report_table.setItem(row, 3, QTableWidgetItem(status_text))

    def _install_targets(self) -> List[Target]:
        """Цели (версии Max) для скана и удаления — из кэша детектора."""
        return [Target.from_dict(v) for v in MaxDetector.get_versions()]

    def refresh_installed_table(self):
        """Таблица «Установленные скрипты»: записи реестра + найденное сканом «чужое» (B17)."""
        reg = get_registry()
        rows: List[Tuple[str, str, str, str, str, str, Dict[str, Any]]] = []
        for key, entry in reg.items():
            info = registry_store.normalize_entry(entry)
            rows.append((key.split("|")[0], info.get("type", "unknown"), info.get("version", ""),
                         info.get("path", ""), info.get("date", ""), ORIGIN_OWN_LABEL,
                         {"kind": "registry", "key": key}))
        targets = self._install_targets()
        foreign = [c for c in scan_installed(targets, reg) if c.origin != "own"]
        foreign.sort(key=lambda c: (c.version, c.kind, c.name.lower()))
        for component in foreign:
            label = KIND_LABELS.get(component.kind, component.kind)
            if component.is_dir:
                label += " (папка)"
            rows.append((component.name, label, component.version or "—", str(component.path),
                         component.mtime, ORIGIN_FOREIGN_LABEL,
                         {"kind": "foreign", "component": component}))
        self.installed_table.setRowCount(len(rows))
        for row, (name, ftype, version, path, date, origin, meta) in enumerate(rows):
            for column, value in enumerate((name, ftype, version, path, date, origin)):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setData(Qt.UserRole, meta)
                self.installed_table.setItem(row, column, item)
        self.log_msg(f"Таблица обновлена: {len(reg)} записей реестра, "
                     f"{len(foreign)} вне программы")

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

    def load_versions(self, force_refresh: bool = False):
        self.ver.clear()
        vs = MaxDetector.get_versions(force_refresh)
        if not vs:
            self.ver.addItem("❌ 3ds Max не найден", userData=None)
            QMessageBox.warning(self, "Не найдено", "Не удалось обнаружить установленный 3ds Max.\nУбедитесь, что он установлен.")
        else:
            for v in vs:
                display = f"3ds Max {v['version']} ({v.get('language', 'ENU')})"
                self.ver.addItem(display, userData=v)
            self.ver.setCurrentIndex(0)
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
        if self.worker and self.worker.isRunning():
            reply = QMessageBox.question(self, "Установка выполняется",
                                         "Прервать установку и выйти?",
                                         QMessageBox.Yes | QMessageBox.No)
            if reply == QMessageBox.Yes:
                self.worker.terminate()
                self.worker.wait()
                event.accept()
            else:
                event.ignore()
        else:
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