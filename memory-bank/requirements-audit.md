# Аудит требований §3 C01 (пп. 1–7) и варианты архитектуры

> Дата: 16.12.2026. Объект аудита: `main.pyw` (993 стр.; аудит §6 — 1044 стр.) + `app_meta.py`.
> Реализация не выполнялась — только оценка и план. Подзадачи: `B14–B20` в `backlog.md`.

## 1. Что есть сейчас (факты по коду)

| Механизм | Где в `main.pyw` | Что умеет |
|---|---|---|
| детект Max | `MaxDetector` (реестр `Autodesk\3dsMax` + `WOW6432Node`, `MAX-n:409`, `Uninstall`, обход дисков) | список версий: `version`, `path`, `language`, папки `scripts/plugins/usermacros/Scripts\Startup` |
| выбор версии | `MainWindow.load_versions` (QComboBox) | одна выбранная версия на установку |
| установка | `InstallWorker.run` | по расширению: `.mzp` → распаковка `zipfile` по папкам; `.mcr` → `usermacros`; `.dll/.dlm` → `plugins`; остальное (`.ms/.mse/.py`) → `scripts` + `.mcr`-обёртка |
| `.mzp` | `InstallWorker._handle_mzp` | папки `scripts/plugins/macroscripts/ui/startup/help/icons`; поиск `install.ms`/`setup.ms` → Startup-лаунчер |
| учёт | `registry.json` (`add_to_registry`) | только то, что установила сама программа (`имя\|версия`) |
| запуск Max | `is_max_running` (`psutil`) | блокировка установки, если Max открыт |
| окна | `about_text/help_text/InfoDialog` | «О программе», «Справка» (`F1`) из меню «Справка» |

## 2. Статус по пунктам 1–7

| № | Требование | Статус | Что есть / чего нет |
|---|---|---|---|
| 1 | Терминология: «скрипты» = скрипты + плагины + всё устанавливаемое | **частично** | в UI: «Установленные скрипты/плагины», «Установить», в справке «скриптов и плагинов»; «патчи», «компоненты», «менеджер скриптов» не упоминаются; типы в реестре — `script/macro/plugin/mzp` |
| 2 | Автоопределение способа установки по виду/расширению/содержимому (копирование, менеджер скриптов, drag-and-drop на окно Max, `.mzp`, плагины `.dlu/.dlt/.dlm/.flt`) | **частично** | есть: `.mzp` (zip), `.mcr`, `.dll/.dlm`, `.ms/.mse/.py` (всегда копирование в `scripts` + обёртка). Нет: `.dlu/.dlt/.flt` (уйдут как «скрипт» в `scripts` — неверно), анализа содержимого (`macroScript` внутри `.ms`, zip-листинг без папок, `install.ms` vs `setup.ms`), drag-and-drop на окно Max, установки через менеджер скриптов (ScriptPackager / MAXScript `fileIn`) |
| 3 | Поддержка всех версий 3ds Max | **частично** | версия берётся из реестра/папки (`\d{4}`), константы-ограничения нет; но нет матрицы поддерживаемых версий, не разобраны старые схемы путей (до 2013) и новые ключи (`MAX-1:409 …`), язык — по самой свежей папке (`mtime`); на реальных установках не проверялось (B12) |
| 4 | Скан установленного Max (скрипты/плагины/патчи); список версий и что установлено на каждой | **частично** | список версий и выбор есть (`MaxDetector`, QComboBox); «установлено» = только `registry.json` программы; сканирования `scripts/plugins/usermacros/Scripts\Startup` и патчей/обновлений Max — **нет** |
| 5 | Анализ сцены `.max`: нужные плагины/патчи, «нужно сцене vs стоит у нас» | **закрыто (§12, B18)** | `scene_analysis.py` (3dsmaxbatch + MAXScript-зонд `SceneMissingPlugIns`), вкладка «🎬 Анализ сцены», сравнение с окружением и папками плагинов — см. §5.14 |
| 6 | Скан окружения Max: рендеры (V-Ray, Corona, Vantage), плагины, мосты, вспомогательный софт, патчи | **закрыто (§11, B19)** | `environment_scan.py`: реестр Uninstall + папки вендоров + `ApplicationPlugins`, вкладка «Окружение Max», экспорт txt/json — см. §5.13 |
| 7 | Оценка системы под версию Max и под конкретную сцену | **закрыто (§13, B20)** | `system_estimate.py` + `system_requirements.json`: железо (psutil, ОС, реестр GPU/CPU) против справочника требований Autodesk; оценка сцены по `scene_analysis`; вкладка «🖥 Оценка системы» — см. §5.15 |

**Резюме:** есть каркас деплойера (детект версий, 4 способа установки, реестр, GUI, окна
«О программе»/«Справка»). Требования 1–4 закрыты частично; 5, 6, 7 закрыты — §12, §11, §13.

## 3. Варианты архитектуры (минимум 3)

| Вариант | Суть | Плюсы | Минусы |
|---|---|---|---|
| **A. Модульный монолит** | разбить `main.pyw` на пакет `deployer/`: `core/`, `detectors/` (max, scene, system), `installers/`, `registry/`, `ui/`; GUI тот же, один процесс, воркеры `QThread` | без новых зависимостей; минимум риска для работающего деплойера; тестируется headless | весь код в одном приложении; `.max` разобрать без Max не выйдет |
| **B. Реестр обработчиков установки** | `installers/` + контракт `Installer`: `can_handle(file) -> confidence`, `install(file, target) -> Report`; автовыбор по расширению **и** содержимому (`macroScript`, zip-листинг, `install.ms`), затем цепочка fallback | расширяемо (новый `.flt` = новый класс), юнит-тесты на каждый обработчик, «drag-and-drop на Max» — отдельный обработчик | нужно спроектировать контракт и формат отчёта |
| **C. Внешний анализатор для `.max` и системы** | `.max` бинарный: список плагинов сцены получать через MAXScript/`3dsmaxbatch.exe` (или `pymxs`) в отдельном процессе; оценка системы — WMI/`ctypes` + справочник системных требований Autodesk в JSON | точный ответ «что нужно сцене»; оценка системы без догадок | нужен установленный Max и его лицензия; долгий вызов; ошибки Max надо ловить и показывать |
| **D. Ядро без Qt + два фронта (GUI и CLI)** | `core/` не импортирует PySide6; сверху `ui/` (PySide6) и `cli.py` (`--scan`, `--scene`, `--install`) | headless-тесты и автоматизация, диагностика без UAC и без GUI | два фронта поддерживать; CLI — отдельный объём работы |
| ~~E. Веб-сервис / облако~~ | отклонён: приложение локальное, офлайн, ставит файлы на локальный Max | — | лишняя инфраструктура, приватность |

**Рекомендация:** `B + D` как основа (ядро без Qt, обработчики установки по содержимому) и
`C` — только для п. 5 (анализ сцены), с честным сообщением «нужен установленный Max», если
его нет. Пп. 3, 4, 6, 7 ложатся в `detectors/` варианта A/B без внешних зависимостей
(реестр, файловая система, WMI, справочник требований JSON).

## 4. Порядок реализации (подзадачи в `backlog.md`)

1. `B14` — терминология (п. 1): единый термин «скрипты/компоненты» в UI, справке, отчётах.
2. `B15` — автоопределение способа установки + `.dlu/.dlt/.flt` + drag-and-drop на Max (п. 2).
3. `B16` — матрица и детект всех версий Max (п. 3).
4. `B17` — скан установленного содержимого и патчей по каждой версии (п. 4).
5. `B18` — анализ сцены `.max` (п. 5, подход C).
6. `B19` — скан окружения: рендеры, плагины, мосты, софт, патчи (п. 6).
7. `B20` — оценка системы под версию Max и под сцену (п. 7).

Зависимости: `B15` нужен после `B14` (термины в отчётах); `B18` опирается на `B17`
(сравнение «нужно vs стоит»); `B20` — на `B16` (требования к версии) и `B18` (требования
сцены). Открытый вопрос Заказчику: для `B18` допустимо ли вызывать установленный 3ds Max
(`3dsmaxbatch.exe`) или анализ сцены должен быть полностью офлайн-парсингом `.max`?

---

## 5. Полный аудит `main.pyw` (§6, 16.12.2026)

`main.pyw` пройден целиком: 1044 стр. (до правок §6 — 994). Номера строк — после §6.
Логика установки в §6 не менялась (только детект, кнопка «Закрыть», термин «скрипты»).

### 5.1 Карта кода

| Блок | Строки | Что делает |
|---|---|---|
| `is_admin` / `run_as_admin` | 16–27 | `IsUserAnAdmin` (на POSIX — `os.getuid`); перезапуск `ShellExecuteW("runas", sys.executable, …)`. Отказ в UAC не проверяется (код возврата ≤ 32) — тихий выход |
| Проверка зависимостей | 30–55 | `_module_present` (`importlib.util.find_spec`) для `PySide6`, `psutil` **до** импорта Qt; `_fail_missing_module` — stderr + `QMessageBox` (если Qt уже есть) + `sys.exit(1)` |
| Импорт Qt / метаданных | 57–70 | `psutil`, `PySide6.QtWidgets/QtCore/QtGui`, `APP_NAME/APP_TITLE/APP_AUTHOR/APP_VERSION` |
| `run_as_admin()` | 73 | вызов **на импорте** модуля (тестам нужна подмена `IsUserAnAdmin`) |
| Пути | 75–83 | `APP_DIR` объявлен и **нигде не используется**; `LOG_DIR = %LOCALAPPDATA%\AutoDeploy` (имя жёсткое, не из `APP_NAME`); `install_log.txt`, `install_debug.log`, `error_log.txt`, `registry.json`; §14: `DATA_DIR`/`LOG_DIR` — `log_manager.py`, логи в `%LOCALAPPDATA%\AutoDeploy\logs`, каталог данных переопределяется `3DSM_DATA_DIR` |
| Логи | 86–115 | `log_message` — print + 2 файла; `log_error` — только `error_log.txt`; `clear_logs()` усекает все три файла **при каждом старте**; §14: `clear_logs()` убран — `start_log_session()` дописывает маркер сессии, ротация по размеру (`log_manager.py`) |
| `registry.json` | 118–151 | ключ `имя|версия`; поля `type`, `path`, `version`, `date`; `get_registry/save_registry/add_to_registry/remove_from_registry/is_already_installed` |
| `is_max_running` | 154–162 | `psutil.process_iter(['name'])`: `startswith("3dsmax") and endswith(".exe")` — ловит и `3dsmax.exe`, и `3dsmaxbatch.exe` |
| `get_logical_drives` | 165–171 | `kernel32.GetLogicalDrives()`; §14 — делегирует в `max_detect.drives` |
| `MaxDetector` | 174–397 | `_is_valid_max_root`, `_to_year`, `_user_locale_dir`, `_add_version_from_path`, `get_versions(force_refresh)` + кэш `_cache`; §10 — обёртка над `max_detect.detect_versions`, см. §5.12 |
| `InstallWorker(QThread)` | 399–624 | сигналы `progress/log/report/finished`; `_handle_mzp`, `run`, `_create_macro`, `_create_notification_script` |
| Окна «О программе»/«Справка» | 627–704 | `about_text`, `help_text`, `InfoDialog` (кнопка «Закрыть» — §6), `build_about_dialog`, `build_help_dialog` |
| `MainWindow` | 707–1030 | меню «Справка» (`F1`, «О программе»), drop-зона, очередь, `QComboBox` версий, «Установить», прогресс, «Отчёт установки», «Журнал», «Установленные скрипты», «Удалить выбранное», `QTimer` 1 с → `check_max_state`, `closeEvent` |
| Точка входа | 1033–1044 | `QApplication` → `MainWindow` → `app.exec()`; `except` → print + traceback + `input()` только в интерактивной консоли |

### 5.2 Реестр и пути (что читается/пишется)

| Источник | Ключ / путь | Что берётся |
|---|---|---|
| Реестр Max | `HKLM\SOFTWARE\Autodesk\3dsMax`, `…\WOW6432Node\…` | подразделы = **внутренний номер** (`16.0`, `24.0`, `26.0`); путь: (1) `<ver>\Setup\Location`; (2) значения `Location`/`Installdir` в самом ключе `<ver>` (так у `26.0`); (3) подраздел `MAX-*` → `Installdir` (схема `MAX-n:409`; на машине Заказчика таких ключей нет). `HKCU\…\3dsMax` (там только настройки) не читается |
| Uninstall | `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall` + `WOW6432Node\…\Uninstall` | `DisplayName` с «3ds Max» → `InstallLocation`, иначе `DisplayIcon` → родительская папка; год — `(\d{4}(?:\.\d+)?)` из `DisplayName`. У AdODIS `InstallLocation = C:\Program Files\Autodesk` без папки версии — §6 добавляет `3ds Max <год>` |
| Обход дисков | `<диск>\Program Files`, `Program Files (x86)`, `Autodesk` | папки с «3ds Max»/«3dsMax» + `3dsmax.exe` (на уровень вниз) — **только** при `force_refresh=True` или если реестр/Uninstall ничего не дали; §14 — `max_detect.discover_roots`: учитывается `Program Files\Autodesk\3ds Max 20XX`, в лог — папок проверено / исключено / найдено / время |
| Отсев | `_is_valid_max_root` | обязателен `3dsmax.exe`; `EXCLUDE_KEYWORDS` (`collector, utility, sdk, server, network, license, manager, megarender`) — по подстроке **всего пути**; §14 (B25) — слово-ключ в имени папки установки / `DisplayName` по границе слова (`max_detect.is_excluded_name`), путь больше не влияет |
| Папки пользователя | `%LOCALAPPDATA%\Autodesk\3dsMax\<год> - 64bit` (с 2014+, реальная — с `3dsmax.ini`), иначе `<год>` | §6: `<год>\ENU` раньше создавалась самой программой и Max её не читает; локаль — только `^[A-Z]{3}$` (отсекает «ENU — копия»), приоритет `ENU`, иначе самая свежая |
| Куда ставим | `<root>\scripts`, `<root>\plugins`, `<локаль>\usermacros`, `<локаль>\scripts`, `<локаль>\Scripts\Startup` | — |

### 5.3 Версия и язык

`version` в записи — **год** (`2014`, `2022`, `2024`): `_to_year` переводит внутренний номер
(≥ 12) в год (`+1998`). Сортировка — по `int(version)` по убыванию (2024 → 2022 → 2014).
Дедупликация — по `версия_путь` и `found_paths` (путь). Кэш `_cache` живёт до
`force_refresh=True` (кнопка «Обновить список версий»). `language` = имя папки локали.
В UI: `3ds Max {version} ({language})`, `userData` = словарь версии; выбирается одна версия
на установку (механика комбобокса в §6 не менялась).

**Факт по машине Заказчика (§6):** установлены **2014 (16.0)**, **2022 (24.0)**, **2024 (26.0)**,
все ENU, все `C:\Program Files\Autodesk\3ds Max <год>`; папка `3ds Max 2009` в
`Program Files (x86)` — без `3dsmax.exe` (не установка). До §6 программа видела **только 2014**:
ключ `24.0` в реестре без пути, `26.0` — путь значениями (не в `Setup`), Uninstall у 2022/2024
даёт `C:\Program Files\Autodesk`; обход дисков не запускался, т.к. список был не пуст.
`2014` vs `24.0` — это год (`DisplayName`) против внутреннего номера (`24.0` = 3ds Max **2022**).

### 5.4 Расширения: что реально происходит

| Расш. | Обработчик | Куда | Тип в отчёте |
|---|---|---|---|
| `.mzp` | `zipfile.extractall` во временную папку; папки `scripts`, `plugins`, `macroscripts`→usermacros, `ui`, `startup`→`<root>\scripts\startup`, `help`, `icons`; `.mcr` из корня → usermacros; поиск `install.ms`/`setup.ms` по всему дереву → копия в `Scripts\Startup\_AutoDeploy_Install_<stem>.ms` + лаунчер `_AutoDeploy_Run_<stem>.ms` (`fileIn` + `deleteFile`); **если install-скрипта нет** — файлы корня архива (кроме `.mcr/.txt/.pdf`) копируются в **корень Max** | `<root>` | `MZP-архив` |
| `.mcr` | копия | `usermacros` | `MACRO` |
| `.dll`, `.dlm` | копия | `plugins` | `PLUGIN` |
| `.ms`, `.mse`, `.py` **и любые прочие** | копия в `scripts` + `.mcr`-обёртка `macroScript … fileIn (getDir #scripts + "\\<имя>")` в usermacros | `scripts` | `SCRIPT` |
| после успеха | `add_to_registry(имя, тип, путь, версия)`; в конце — `AutoDeploy_Notification_<ts>.ms` в Startup (messageBox + сам удаляется) | `registry.json`, Startup | — |

Drag-and-drop на окно программы — только по расширению (`.ms/.mcr/.py/.dlm/.dll/.mzp/.mse`);
папки и прочее — строка в журнал «⚠️ Пропущен неподдерживаемый файл». Drag-and-drop на окно
3ds Max и установка через менеджер скриптов — нет (B15).

### 5.5 Ошибки, блокировки, отмена

* Нет модуля → `_fail_missing_module` (stderr + окно + `exit 1`) до запроса прав админа.
* Файла нет → строка отчёта `неизвестно / Файл не найден`.
* Уже установлен → `start_deploy` спрашивает Yes/No/Cancel по каждому файлу (Cancel — отмена
  всей установки); при `No` файл в `run` пропускается с отчётом «пропущено».
* Max запущен и включён «Блок если Max запущен» → кнопка «Установить» заблокирована, в
  `run` — проверка **перед каждым файлом** и `break` (остальные файлы без строк отчёта).
* Исключение на файле → `try/except` вокруг установки одного файла → строка «❌ Ошибка: <e>».
* Закрытие окна при работающем `InstallWorker` → вопрос «Прервать установку и выйти?» →
  `terminate()` + `wait()` (файлы могут остаться недокопированными, откатов нет).
* `_handle_mzp` всегда возвращает `True` → ветка `raise Exception("Ошибка распаковки MZP")`
  недостижима (мёртвый код); ошибки zip ловит внешний `except`.
* `save_registry` — неатомарная перезапись, второй экземпляр программы не запрещён.
* При пустом списке версий `load_versions` показывает модальное `QMessageBox.warning` ещё
  до показа главного окна.

### 5.6 Найденные баги и пробелы (→ `backlog.md`)

| ID | Суть | Приоритет |
|---|---|---|
| B22 | `_handle_mzp`: zip-slip (`extractall` без проверки путей, программа работает под админом); файлы корня архива без `install.ms` попадают в **корень Max**, а не в `scripts`; `_handle_mzp` всегда `True`; `startup` в нижнем регистре | высокий |
| B23 | `registry.json` пишется без атомарности и блокировки, второй экземпляр программы не запрещён; `clear_logs()` усекает логи при каждом старте (история теряется) | средний |
| B24 | `.mcr`-обёртка создаётся для любого расширения не из списка, включая `.py` (в Max через `fileIn` не запускается) и `.dlu/.dlt/.flt`; существующий `.mcr` с тем же именем перезаписывается без предупреждения | средний |
| B25 | `EXCLUDE_KEYWORDS` фильтрует по подстроке всего пути → установки в путях со словами `server`, `network`, `manager`, `utility`, `license` пропускаются молча; обход дисков — только по `force_refresh` | средний |
| B26 | при прерывании (`Max запущен`) — `break`: оставшиеся файлы без строк отчёта, прогресс не доходит до максимума; отката уже установленного нет | низкий |

Проверено и признано штатным: `.mzp` с `install.ms` (лаунчер + самоудаление), `.mcr` → usermacros,
`.dll/.dlm` → plugins, `registry.json` (`имя|версия`), «Удалить выбранное» (только запись в
реестре, файлы на диске остаются), окна «О программе»/«Справка» из `app_meta.py`.

### 5.7 Эскиз контракта `Installer` (для §7 / B15, **без реализации**)

```python
@dataclass(frozen=True)
class Target:              # то, что сейчас приходит словарём из MaxDetector
    version: str           # '2024'
    root: Path             # C:\Program Files\Autodesk\3ds Max 2024
    scripts: Path          # root\scripts
    plugins: Path          # root\plugins
    usermacros: Path       # %LOCALAPPDATA%\Autodesk\3dsMax\2024 - 64bit\ENU\usermacros
    startup: Path          # ...\ENU\Scripts\Startup
    language: str          # 'ENU'

@dataclass(frozen=True)
class Report:
    source: Path
    handler: str           # имя обработчика
    kind: str              # script | macro | plugin | archive | unknown
    dest: list[Path]       # куда реально легло (0..N файлов)
    ok: bool
    message: str           # причина ошибки / примечание
    needs_restart: bool    # нужен ли перезапуск Max (Startup-скрипт)

class Installer(Protocol):
    name: str
    def can_handle(self, file: Path) -> float: ...        # 0.0 … 1.0 — уверенность
    def install(self, file: Path, target: Target) -> Report: ...
```

* **Реестр:** `HANDLERS: list[Installer]` — порядок = приоритет при равной уверенности.
* **Выбор:** `max(can_handle)`, порог `0.5`; иначе `UnknownInstaller` (только отчёт, ничего не
  пишет). `can_handle` = расширение (0.5–0.9) + содержимое: `macroScript`/`fileIn` (+0.3),
  zip-листинг с `scripts/plugins` (+0.4), `install.ms`/`setup.ms` (+0.2); лимит 1.0.
* **Fallback-цепочка:** если у лучшего `install()` вернул `ok=False`, пробуется следующий
  кандидат с `confidence ≥ 0.3` (каждый — не больше одного раза, чтобы файл не лёг дважды).
* **Интеграция:** `InstallWorker.run` (после §7) только собирает файлы → `installer_for(file)`
  → `install()` → `Report` → строка «Отчёта установки»; `registry.json` пишет сам воркер.

| Обработчик | Расширения / признак | install |
|---|---|---|
| `MsInstaller` | `.ms`, `.mse` | копия в `scripts`; `.mcr`-обёртка только для обычных `.ms` (при `macroScript` внутри — не нужна) |
| `PyInstaller` | `.py` | копия в `scripts` + запуск через Python-хост Max (не `fileIn`) — уточнить на §7 |
| `McrInstaller` | `.mcr` | копия в `usermacros` |
| `MzpInstaller` | `.mzp` (zip) | распаковка с проверкой путей (zip-slip), карта папок, `install.ms` → Startup-лаунчер (B22) |
| `PluginInstaller` | `.dll`, `.dlm` | копия в `plugins` |
| `DluInstaller` | `.dlu`, `.dlt`, `.flt` | свои папки (уточнить у Заказчика); сейчас уходят в `scripts` — неверно |
| `DragDropToMaxInstaller` | любой, если Max запущен и выбран режим «в окно Max» | перетаскивание / `IDropTarget` на окно Max |
| `ScriptManagerInstaller` | `.mzp`, `.ms` при явном выборе | установка штатным ScriptPackager |
| `UnknownInstaller` (fallback) | — | ничего не пишет: `Report(ok=False, message="нет обработчика")` |

### 5.8 Контракт `Installer` реализован (§7, 16.12.2026)

Эскиз §5.7 реализован в отдельном модуле **`installers.py`** (473 стр., ядро без Qt —
импортируется и тестируется headless, без PySide6); `main.pyw` (1044 → 941 стр., 44 411 Б)
переведён на реестр обработчиков.

* **Контракт:** `Target` (из словаря `MaxDetector` — `Target.from_dict`), `Report`
  (`source`, `handler`, `kind`, `dest`, `ok`, `message`, `needs_restart` + служебные
  `dest_dir`, `registry_type`, `registry_path`, `logs`), базовый `Installer`
  (`can_handle(file) -> float`, `install(file, target) -> Report`).
* **Реестр:** `HANDLERS = [MsInstaller, PyInstallerFile, McrInstaller, MzpInstaller,
  PluginInstaller, UnknownInstaller]`; порядок = приоритет при равной уверенности.
* **Выбор:** `installer_for(file)` — `max(confidence)`, порог `0.5`, иначе
  `UnknownInstaller`; `install_file(file, target)` — при `ok=False` пробует следующих
  кандидатов с `confidence >= 0.3` (каждый не больше раза). В текущем наборе на каждый
  формат ровно один кандидат выше порога, поэтому fallback — задел для §8.
* **can_handle:** расширение 0.8 (`.ms/.mse`, `.py`, `.mcr`, `.mzp`, `.dll/.dlm`) +
  содержимое: `macroScript` (+0.1), `pymxs`/`maxPlus` (+0.1), `MZ`-заголовок (+0.1),
  zip-листинг с папками/`install.ms` (+0.1…+0.2), лимит 1.0.
* **Интеграция:** `InstallWorker.run` только собирает файлы → `install_file` → `Report` →
  строки «Отчёта установки»/«Журнала»; `registry.json` пишет воркер по
  `registry_type`/`registry_path`. `_handle_mzp` оставлен тонкой обёрткой над
  `MzpInstaller` (возвращает реальный `ok`); `_create_macro` удалён (обёртка — в
  `MsInstaller`); `shutil/zipfile/tempfile` из `main.pyw` убраны.
* **B22 закрыт:** `_safe_extract` проверяет каждый путь архива (`resolve()` + `parents`)
  до `extractall`, zip-slip → `Report(ok=False, «… zip-slip …»)`; файлы корня `.mzp` без
  `install.ms`/`setup.ms` → `scripts` (было — корень Max); Startup — `scripts\Startup`.
* **B24 закрыт:** `.mcr`-обёртка только у `MsInstaller` (`.ms/.mse`); `.py` — копия в
  `scripts` без обёртки (+строка «Журнала»); `.dlu/.dlt/.flt` (и прочее) →
  `UnknownInstaller` — отказ, файлы не пишутся; перезапись `.mcr` (обёртка, принесённый
  макрос, `.mcr` из `.mzp`) — предупреждение в «Журнал».
* **Поведение** `.ms/.mse/.py/.mcr/.mzp/.dll/.dlm` не изменилось (папки, типы в отчёте,
  `registry.json`, Startup-лаунчер, уведомление Max).
* **Не реализовано (→ §8):** `.dlu/.dlt/.flt` (`DluInstaller`), drag-and-drop на окно Max,
  установка через менеджер скриптов; `.py` по-прежнему только копируется в `scripts`
  (запуск через Python-хост Max — открытый вопрос).
* **Проверено:** headless `test\_check7.py` — 110/110 (выбор обработчиков и confidence,
  порог 0.5, fallback, zip-slip ×3, корневые файлы `.mzp`, карта папок и Startup,
  обёртка только `.ms/.mse`, отказ `.dlu/.dlt/.flt`, перезапись `.mcr`, `InstallWorker.run`
  целиком с `registry.json` и уведомлением, 4 реальных образца `test\_скрипты на тест\`);
  smoke окна offscreen — 3 версии Max, about/help, `APP_VERSION` = `1.0`.

### 5.9 Удаление, реестр, скан установленного (B17), техпроверка (§8, 16.12.2026)

* **`uninstall` в контракте** (`installers.py`, 473 → 790 стр.): `Installer.uninstall(record,
  targets) -> Report`; `InstallRecord` (`key`, `name`, `type`, `version`, `paths`, `origin`,
  `date`; `from_registry` понимает старый `path` и новый `paths`). Реализации: `MsInstaller`
  (`.ms/.mse` + `.mcr`-обёртка, в т.ч. по имени для старых записей), `PyInstallerFile`
  (`.py`, обёртки нет), `McrInstaller`, `PluginInstaller`, `MzpInstaller` (всё, что принёс
  архив, + Startup-лаунчеры `_AutoDeploy_Install_*`/`_AutoDeploy_Run_*`); `UnknownInstaller` —
  отказ («файлы не тронуты»). Диспетчеры: `uninstall_file`, `uninstall_record`
  (`_uninstall_handler_for` — по типу `mzp` или расширению).
* **Защита удаления:** `allowed_uninstall_roots(targets)` (стандартные папки Max:
  `<корень Max>`, папка локали пользователя, `ApplicationPlugins` в ProgramData / %APPDATA% /
  `Program Files\Autodesk`, `%LOCALAPPDATA%\Autodesk\3dsMax`);
  `is_safe_uninstall_path` — путь обязан лежать **внутри** корня, а корень Max
  (`3dsmax.exe`) не удаляется никогда: в реестре старого формата путь — именно корень Max
  (`sculptTool_v1.0.mzp___2024`), в `D:/ИИ/…` — путь вне стандартных папок. Отказы и ошибки
  пишутся в журнал; `remove_install_path` возвращает `(удалено, была_ошибка)`.
* **Реестр (`registry_store.py`, 174 стр., без Qt, B23-часть):** запись
  `имя|версия → {type, path, paths, version, date, origin}`; `load` (битый/нет файла → `{}`),
  `save` — **атомарно** (tmp `registry.json.<pid>.tmp` в той же папке + `os.replace`),
  `normalize_entry` (старый формат → `paths`/`origin`, файл не переписывается),
  `add(paths=...)`, `remove`, `is_installed`, `remove_keys_for_paths`, `registry_paths`.
  Реальный `registry.json` (15 записей старого формата) читается, при записи не теряется.
* **Скан (`inventory.py`, 366 стр., без Qt, B17):** верхний уровень стандартных папок —
  `<корень Max>\scripts`, `\plugins`, `\macroScripts`; папка локали
  (`…\3dsMax\<год> - 64bit\<язык>`) → `scripts`, `usermacros`, `Scripts\Startup`; легаси
  `<год>\<язык>` (если есть и отличается); пакеты `ApplicationPlugins` (один раз, версия — из
  года в имени пакета). Пропускаются стоковые `Macro_*.mcr` (94–103 в каждой версии),
  `__pycache__`, `.ini/.txt/.log/.png/...`. `origin`: путь есть в реестре или имя наше
  (`_AutoDeploy_*`, `AutoDeploy_Notification*`) → `own`, иначе `foreign`. `Component` —
  `name/path/kind/version/origin/is_dir/size/mtime`; `KIND_LABELS` — подписи для таблицы.
* **Удаление «чужого»:** `remove_foreign(component, targets, registry_file)` — сам путь +
  `find_by_name` (одноимённые файлы, `<stem>.mcr`, `_AutoDeploy_*` в стандартных папках),
  та же защита; `RemovalResult` (removed/skipped/failed/registry_keys_removed/logs);
  устаревшие записи реестра на удалённые пути снимаются `remove_keys_for_paths`.
* **Техпроверка:** `verify_install(report, target, registry_file=None)` — `dest` не пуст,
  каждый путь существует (файл не пуст, размер = исходнику при совпадении имени),
  `.mcr`-обёртка у `MsInstaller`, Startup-лаунчер у `.mzp`, запись `имя|версия` в реестре.
  `InstallWorker.run`: при провале строка отчёта `❌ Ошибка: проверка не пройдена: <причины>`
  + строка в «Журнал», успех не засчитывается (не молчаливый успех).
* **UI (`main.pyw`, 941 → 1013 стр.):** таблица «Установленные скрипты» — 6 колонок
  (+ «Источник»: «установлено программой» / «вне программы (вручную)»), строки = записи
  реестра + найденное сканом «чужое»; «🔄 Обновить» пересканирует; `delete_selected` —
  блокировка при запущенном Max (`is_max_running`), предупреждение для «чужого» («вычищено
  может быть не всё…»), удаление файлов/обёрток/Startup/записей; для нераспознанного типа
  (`Carve2.png`, `mzp-archive`) удаляется только запись реестра. Справка обновлена.
* **Факт на машине (16.12.2026):** пользовательские `2014`, `2014 - 64bit`, `2022 - 64bit`,
  `2024`, `2024 - 64bit` (ENU + CHS/DEU/FRA/JPN/KOR/PTB/«ENU — копия»), легаси `2014\ENU`,
  `2024\ENU`; системные `3ds Max 2014/2022/2024`; пакеты —
  `ProgramData\Autodesk\ApplicationPlugins` (16, в т.ч. `3dsmax-civilview-2024-1.2.0.0`,
  `MAXtoA_2024`, `VRay3dsMax2024`, `Curlipse 3ds Max 2014…2024`), `%APPDATA%\...\ApplicationPlugins`
  (`Scene Converter`), `Program Files\Autodesk\ApplicationPlugins` — нет. Скан: 359 строк =
  15 своих + 344 «вне программы» (макросы 238, плагины 45 + 7 папок, скрипты 1 + 32 папки,
  Startup 3 + 1 папка, пакеты 17).
* **Проверено:** headless `test\_check8.py` — 130/130; smoke UI offscreen `test\_smoke8.py` —
  28/28 (таблица 359 строк, справка, блокировка при Max, `delete_selected`, `InstallWorker.run`).
* **Не реализовано (→ §9):** `.dlu/.dlt/.flt`, drag-and-drop на окно Max, менеджер скриптов;
  защита от второго экземпляра и логи (B23) — не в §8; `.py` по-прежнему только копируется
  в `scripts` (запуск в Max — отложенная задача `B27` в `backlog_frozen.md`).

### 5.10 Новые типы (`.dlu/.dlt/.flt`, пакеты), совместимость, drag-and-drop, менеджер скриптов (§9, 16.12.2026)

* **`DluInstaller` (`installers.py`, 790 → 936 стр.).** `can_handle`: 0.8 за расширение
  + 0.1 за `MZ`-заголовок + 0.1 за найденный `PackageContents.xml`. Если
  `PackageContents.xml` есть в папке файла или выше (до 3 уровней:
  `…\<Пакет>\Contents\plugins\x.dlu` → `…\<Пакет>\PackageContents.xml`) — **пакет**: вся
  папка пакета копируется в `ApplicationPlugins\<имя пакета>`, корень выбирается по
  доступности: `%PROGRAMDATA%\Autodesk\ApplicationPlugins` →
  `Program Files\Autodesk\ApplicationPlugins` → `%APPDATA%\Autodesk\ApplicationPlugins`
  (`package_install_roots` / `choose_package_root`, проба записи — `_is_writable_dir`).
  Иначе — **плагин**: копия в `plugins` выбранной версии. `registry_type` = `plugin` или
  `package`, путь (`paths`, `type`, `version`) пишется в `registry.json`.
  `uninstall` — базовый (пути записи, `rmtree` для папки, защита `is_safe_uninstall_path`:
  `ApplicationPlugins` уже в `allowed_uninstall_roots`); `_uninstall_handler_for` понимает
  `type=package` и `.dlu/.dlt/.flt`. `verify_install` для `package` дополнительно требует
  `PackageContents.xml` в папке пакета. `HANDLERS`: `MsInstaller, PyInstallerFile,
  McrInstaller, MzpInstaller, PluginInstaller, DluInstaller, UnknownInstaller`. Логика
  `.ms/.mse/.py/.mcr/.mzp/.dll/.dlm` не менялась.

* **Совместимость (`compat.py`, новый, 284 стр., без Qt).** Правило Заказчика —
  предупреждение, **не запрет**: `compat.check(file, max_version) -> CompatVerdict`
  (`level` none/ok/warning, `message`, `source`, `series_min`, `series_max`,
  `log_line(name)`), ничего не пишет и не блокирует. Манифест: `read_manifest` —
  `SeriesMin`/`SeriesMax` из `<RuntimeRequirements>` (минимум по `SeriesMin`, максимум по
  `SeriesMax`); `series_year` понимает `2024`, `R2024`, `26`, `26000`. **Факт по машине
  (16.12.2026):** 16 пакетов в `ProgramData\Autodesk\ApplicationPlugins`, значения — годы
  (`2024`/`2024` у `Curlipse 3ds Max 2024`, `MAXtoA_2024`, `VRay3dsMax2024`,
  `Retopology3dsMax2024`, `AdvancedModeling3dsMax2024`, `3dsmax-civilview-2024-1.2.0.0`).
  Эвристика `.ms/.mse`: `maxVersion()` в сравнениях (`maxVersion() >= 26000` → внутренний 26
  → 2024; `>=`/`>` — минимум, `<=`/`<`/`==`/`!=` — максимум) и упоминание года рядом со
  словом «max» («3ds Max 2024»); в сообщении честно стоит «(эвристика)». Плагин без
  манифеста (`.dll/.dlm/.dlu/.dlt/.flt`) — общее предупреждение «совместимость не заявлена».
  Прочее (`.mcr/.mzp/.py`) — `level="none"`, без сообщений.
  **UI (`main.pyw`, 1013 → 1100 стр.):** флажок «🔎 Проверять совместимость» (включён) →
  `InstallWorker(check_compat=...)`; предупреждение → строка «Журнала»
  (`⚠️ Совместимость <файл>: … установка продолжена`) и статус «Отчёта установки»
  (`✅ Успешно ⚠️ …`); при снятом флажке проверка не идёт; установка и техпроверка не
  менялись. `QUEUE_EXTENSIONS` (+ `.dlu/.dlt/.flt`) — фильтр `browse_files`, область
  перетаскивания, справка.

* **Drag-and-drop на окно Max (`maxdrop.py`, новый, 92 стр., без Qt) — 4 варианта аудита:**
  1. *Эмуляция OLE drop-target чужого окна* (`RegisterDragDrop`/`IDropTarget::Drop` в процессе
     Max) — недокументированный вызов COM-объекта чужого процесса, нужен живой Max и
     маршалинг; ошибка вешает/роняет Max. **Отказ.**
  2. *Синтетическое перетаскивание курсором* (`SendInput` из Проводника) — зависит от DPI,
     раскладки окон и таймингов, забирает мышь у пользователя. **Отказ.**
  3. *Ассоциации Windows* (проверено в реестре 16.12.2026): `.ms` → `3dsms` (единственная
     команда `Edit → notepad.exe`), `.mcr` → `3dsmcr` (то же), `.mzp` → `3dsmzp` (класс без
     команд), `.mse` → `NoOpen`, `.flt` → `Adobe.Illustrator.Filter` (чужая программа!);
     COM-объект `Max.Application` в HKCR не зарегистрирован → `os.startfile` в Max ничего не
     запускает. **Отказ.**
  4. *Подготовить и подсказать* — **выбранный минимум:** `prepare_drop_folder` копирует
     `.ms/.mcr/.mzp` из очереди в `%LOCALAPPDATA%\AutoDeploy\DropToMax`, кнопка
     «📂 Подготовить перетаскивание в Max» открывает папку в Проводнике, пользователь
     перетаскивает файл в окно Max сам. В логах и справке прямо сказано, что перетаскивание
     не эмулируется. `DROP_EXTS = (".ms", ".mcr", ".mzp")`.
* **Менеджер скриптов Max — не автоматизируется, не реализовано (обоснование):**
  `ScriptPackager` (упаковка `.mzp`) и диалог «Scripting → Run Script…» — часть UI 3ds Max,
  доступны только в живой сессии с окном; `fileIn` — функция MAXScript, исполняется внутри
  Max; COM-объекта (`Max.Application`) на машине нет (проверено в HKCR), CLI-режим
  `3dsmaxbatch.exe` — задача §12 и в §9 запрещён. То, что делает менеджер (распаковка `.mzp`
  в пользовательские папки, запуск скрипта при старте), программа уже делает сама:
  `MzpInstaller` + `.mcr`-обёртка + Startup-лаунчер (`_AutoDeploy_*`) — без Max и
  детерминированно. Эмулировать UI Max «вслепую» — риск зависания и непредсказуемость;
  подзадача закрыта с этим обоснованием, код не добавлен.
* **Проверено (§9):** headless `test\_check9.py` — **72/72** (`compat`: `series_year`,
  `find_manifest`/`read_manifest`, вердикты манифеста/эвристики/плагина без манифеста,
  `log_line`; `DluInstaller`: `.dlu/.dlt/.flt` → `plugins`, пакет → `ApplicationPlugins`,
  порядок корней, пропуск недоступной папки, отказ без `plugins`; реестр `plugin`/`package`,
  `verify_install`, `uninstall` плагина и пакета, повторный `uninstall`; `maxdrop`:
  копирование, пропуски, логи); smoke UI offscreen `test\_smoke9.py` — **23/23** (флажок,
  кнопка, текст области перетаскивания, `✅ Успешно ⚠️` в отчёте, «О программе»/«Справка»,
  `InstallWorker` с `check_compat=True/False`, `APP_VERSION = 1.0`). Плюс ручная проверка
  чтения реальных манифестов машины (`MAXtoA_2024`, `VRay3dsMax2024`, `Curlipse 3ds Max 2024`).
* **Не сделано / осталось:** прочие расширения плагинов `.dlo/.dlr/.dle/.dla/.gup`
  (реальные пакеты MAXtoA/CivilView/VRay) — там по-прежнему `UnknownInstaller`, заведена
  `B28`; эвристика `.ms/.mse` — только `maxVersion()` и упоминание года (без справочника
  функций); скриншоты новых кнопок не делались (правило `screenshots\` — по README).

### 5.11 Стабильность и гигиена: второй экземпляр, логи, B25, B26 (§14, 17.12.2026)

* **Второй экземпляр (`single_instance.py`, новый, 112 стр., без Qt).** Именованный мьютекс
  Windows: `CreateMutexW` (`ctypes`/kernel32 — stdlib, новых зависимостей нет);
  `ERROR_ALREADY_EXISTS` (183) → `SingleInstanceLock.already_running`; `acquire`/`release`
  (идемпотентно), `default_name(APP_CODE)` = `Local\<код>_single_instance` (код — `APP_NAME`
  из `app_meta`, названия литералом нет), `show_already_running(title)` — `MessageBoxW` без Qt.
  `main.pyw:101–109` — лок берётся **до** `run_as_admin()` (второй запуск не даёт UAC-каскада),
  при занятом локе — сообщение и `sys.exit(0)`; освобождение — `atexit` + `closeEvent`.
  Отказ `CreateMutexW` — fail-open с предупреждением в stderr (программа не блокируется).
  Почему мьютекс, а не `QLockFile`/лок-файл: Qt не нужен до UAC, ОС снимает лок при любом
  завершении (у файла-замка после падения остаётся «залипший» файл).
* **Логи (`log_manager.py`, новый, 103 стр., без Qt).** `clear_logs()` удалён; `start_log_session`
  (`main.pyw:138–143`) дописывает маркер (`=== НОВАЯ СЕССИЯ: … ===`, перед ним пустая строка)
  в `install_log.txt`/`install_debug.log`/`error_log.txt` — история не теряется. Ротация по
  размеру: файл ≥ 1 МиБ → `.1` → `.2` → `.3`, самый старый удаляется (`rotate`/`append`,
  `MAX_LOG_BYTES`, `LOG_BACKUPS` = 3). Путь: `%LOCALAPPDATA%\AutoDeploy\logs` (профиль
  пользователя; сам `%LOCALAPPDATA%\AutoDeploy` — каталог данных `registry.json` и `DropToMax`,
  оставлен ради совместимости §8/§9; переопределяется `3DSM_DATA_DIR`).
* **B25 (`max_detect.py`, новый, 173 стр., без Qt).** `is_excluded_name(name)` — слово-ключ
  `(?<![a-z])kw(?![a-z])` в **имени папки установки** (или `DisplayName` Uninstall), а не
  подстрокой всего пути: `C:\Users\Server\…\3ds Max 2024` и `…\Manager\…` больше не
  отбрасываются; `3ds Max 2024 SDK` / `Network License Manager` / `Utility` / `Collector` /
  `MegaRender` — отбрасываются; `ServerFarm`, `Licenses` — нет. `is_valid_max_root` —
  `3dsmax.exe` + имя папки. Обход дисков — по-прежнему только при `force_refresh`/пустом
  списке; `discover_roots` логирует `🔎 Обход дисков: папок проверено — N, исключено по имени —
  M, найдено установок — K, время — X.XX с`, проверенные папки и каждое исключение; добавлена
  раскладка `Program Files\Autodesk\3ds Max 20XX` (папка-контейнер `Autodesk`). Факт 17.12.2026:
  `MaxDetector.get_versions()` без обхода — 2024, 2022, 2014 (`C:\Program Files\Autodesk\…`),
  как до §14.
* **B26 (`main.pyw`, `InstallWorker`).** Вместо молчаливого `break` — `_abort_for_running_max`
  (`main.pyw:495–522`): в журнал `⛔ Установка прервана: 3ds Max запущен. Не установлено файлов:
  N (с позиции i из total)`; на каждый оставшийся файл — строка «Отчёта установки»
  `❌ Ошибка: не установлено: 3ds Max запущен — установка прервана`; прогресс доводится до
  максимума. Откат не делается: уже установленные файлы записаны целиком и прошли
  `verify_install` — это фиксируется в журнале (`ℹ️ Откат не требуется: … файлов — N (имена)` /
  `ℹ️ До прерывания ничего не установлено — откат не требуется.`). Блокировка «Блок если Max
  запущен» сохранена.
* **Проверено (§14):** headless `test\_check14.py` — **56/56** (лок: повторный `acquire`,
  `release` идемпотентен, два процесса через `subprocess`: «ALREADY» → после `release`
  «ACQUIRED»; логи: `3DSM_DATA_DIR`, дописывание, маркер, ротация порог 200 Б / 2 копии,
  `.3` не создаётся, ошибка записи → `False`; B25: 10 имён, путь с `Server`/`Manager`,
  `discover_roots` на temp-дереве — 3 установки, SDK отсеян, итог и время в логе);
  smoke offscreen `test\_smoke14.py` — **54/54** (пути/лок `main`, логи не усекаются,
  `clear_logs` удалён, B25 в `MaxDetector`, B26: Max запущен с начала / стартует в середине /
  блокировка снята, тексты справки, освобождение лока). Временные файлы удалены.
* **Не сделано / осталось:** скриншоты окон/новых элементов не делались (`screenshots\`);
  B28 (`.dlo/.dlr/.dle/.dla/.gup`) не трогалась; `APP_VERSION` не менялся (`1.0`).

### 5.12 Универсальный детект версий 3ds Max — матрица и пути (§10, B16, 17.12.2026)

* **Матрица (`max_versions.py`, новый, 251 стр., без Qt).** Не «список поддерживаемых лет», а таблица
  соответствий: внутренний номер ↔ год ↔ битность ↔ основание (`evidence`). Покрытие (21 строка):
  `9.0`→«9», `10.0`→2008, `11.0`→2009, `12.0`→2010, `13.0`→2011, `14.0`→2012, `15.0`→2013,
  `16.0`→2014, …, `24.0`→2022, `25.0`→2023, `26.0`→2024, `27.0`→2025, `28.0`→2026, `29.0`→2027.
  Основание: **машина** — 16.0/24.0/26.0 (проверено 17.12.2026); **документация Autodesk** — 9.0–15.0,
  27.0, 28.0 (`maxVersion()`/ключи реестра; последняя 32-bit сборка — 2013; `MAX-1:409\Installdir`
  с Max 9, до 2013 в имени ключа был код языка: `:409` ENU, `:407` DEU); **формула** (+1998 для
  номеров ≥ 12) — 17.0–23.0, 25.0, 29.0 (фактом не проверялись). 32-bit: `bits=(32, 64)` до 2013,
  `(64,)` с 2014. Пути: `user_folder_names` — `<год> - 64bit`, `<год> - 32bit`, `<год>`, затем
  `<внутренний> - 64bit`…; `is_locale_dir_name` — три буквы, регистр не важен (у 2012 встречается
  `enu`), «ENU — копия» — нет; `locale_from_registry_subkey` (`MAX-1:407` → DEU);
  `bits_from_paths`/`bits_from_name`.
* **Детект (`max_detect.py`, 173 → 642 стр., без Qt).** `detect_versions`: `registry_candidates`
  (`Autodesk\3dsMax`, `3dsMaxDesign`, `WOW6432Node`, `Uninstall`) → `pick_location` (значения ключа →
  подразделы, `MAX-*` первыми; читается и заглушка `[ACADVERTICALID]-…:[ACADLOCALEID]` — факт машины
  у `24.0`) → `build_version_entry` (пути, `language`, `bits`, `internal`, `source`) → обход дисков
  (`discover_roots`, если пусто/`force_refresh`) → сортировка новые сверху. `user_locale_dir` —
  перебор кандидатов по факту наличия (`3dsmax.ini` — приоритет; на машине `2014/2022/2024 - 64bit`),
  язык — ENU/самая свежая локаль/из реестра; `user_subpaths` — `usermacros` у старых сборок
  `UI\usermacros`/`UI\MacroScripts`; `app_plugin_packages` — итог по `ApplicationPlugins` в журнал
  (машина: `ProgramData` — 16, `%APPDATA%` — 1); `root_version` понимает `3ds Max 9`.
  «Нестандартные» (нет `3dsmax.exe`: `3ds Max 2009` x86 и др.) — не установка: строка в журнале
  `⏭️ Пропущена нестандартная установка (нет 3dsmax.exe)`. `MaxDetector` в `main.pyw` — тонкая
  обёртка с кэшем; `_add_version_from_path` и старый разбор реестра/Uninstall удалены.
* **UI (`main.pyw`, 1110 → 1037 стр.).** `load_versions(force_refresh, interactive)`: все версии
  новые сверху, подпись `3ds Max 2014 (ENU)` / `3ds Max 2012 (DEU, 32-bit)`; выбор пользователя —
  `%LOCALAPPDATA%\AutoDeploy\version_selection.json` (`load_selected_version`/`save_selected_version`),
  сохраняется при обновлении списка и переживает перезапуск (сначала версия+путь, потом версия);
  при 0 версий — `❌ 3ds Max не найден — нажмите «Обновить список версий»` в комбобоксе, кнопка
  «Установить» выключена; модальное окно — только по кнопке (`interactive=True`), при старте его нет.
* **`inventory.py` (366 → 372 стр.).** `locale_dir_of` — порядок `startup` → `scripts_user` →
  `usermacros` (старые `UI\usermacros` не ломают папку локали); скан `usermacros` — по фактическому
  пути из детекта (`target.usermacros`).
* **Не проверено фактом (честно):** реальной установки Max до 2013 и 2025+ на машине нет —
  старые/новые схемы покрыты документацией Autodesk и temp-деревом тестов; язык по `MAX-n:<LCID>` —
  по документации («prior to 2013 the registry key included a language code»).
* **Проверено:** headless `test\_check10.py` — **72/72**; smoke UI offscreen `test\_smoke10.py` —
  **20/20**; живой детект — 2024/2022/2014 (ENU, 64-bit). Временные файлы удалены.

### 5.13 Окружение 3ds Max — рендеры, плагины, мосты, софт, патчи (§11, B19, 17.12.2026)

**Граница задачи.** Это не скан установленных скриптов в папках Max (он в `inventory.py`, §5.9) —
это обзор стороннего ПО «вокруг» Max для переноса на другой компьютер и оценки чужого ПК.

**Аудит источников (только чтение, машина Заказчика, 17.12.2026).**

| Источник | Что даёт | Что не даёт |
|---|---|---|
| Реестр `Uninstall` (HKLM + WOW6432Node, 599 записей): `DisplayName`, `DisplayVersion`, `InstallLocation`, `DisplayIcon` | V-Ray 2014/2022/2024 (4.10.02 / 6.10.06.00001 / 6.10.06.00000), Chaos Vantage 2.7.0, Scatter 2.6.0 (2022/2024), Cosmos 2025.1.8, License Server 6.2.0, Unified Login 2023.1.18, MAXtoA 5.0.0.93 (2022) и 5.6.2.0 (2024), Substance 3D for 3ds Max 2022 (2.4.5), Curlipse 1.0.33.23, Relink Bitmaps 2.10, nPower Max 2014 / PowerTranslators 2021, ColorCorrect 3.4, Megarender 4.0.0, Backburner 14, DirectConnect / Revit Interoperability / Inventor Server Engine, 3ds Max 2014 SP5 (16.5.277.0) и SP6 (16.6.556.0) | часть записей без `InstallLocation` (путь = `DisplayIcon`, у V-Ray это `…\uninstall\Uninstall.exe` — не место установки); у части продуктов версия — внутренний номер Max; 599 записей — нужен фильтр, иначе в список лезут Photoshop, Maya, Cinema 4D, «MAX»-мессенджер, Seagull License Server (BarTender) |
| Папки вендоров (`Program Files\Chaos Group\V-Ray\3ds Max 2014/2022/2024`, `…\Scatter\3ds Max 2024`, `Chaos\Vantage`, `Chaos\Cosmos`, `Chaos\VRLService`, `Chaos\UnifiedLogin`, `Lightmap\HDR Light Studio`, `Adobe\Adobe Substance 3D Painter`) | для какой версии Max стоит продукт (подпапки `3ds Max 20XX`), путь установки | версии продукта (номеров в папке нет) |
| `ApplicationPlugins` (`ProgramData` — 16 пакетов, `%APPDATA%` — 1; `PackageContents.xml`) | имя пакета, `AppVersion`, `SeriesMin`/`SeriesMax` (MAXtoA_2024 5.6.2.0, VRay3dsMax2024 6.10.06, CivilView 1.2.0.0, Advanced Modeling 1.3.0.329, Retopology 1.3.0.935, Curlipse 1.0.33 × 11, Scene Converter без манифеста) | `Program Files\Autodesk\ApplicationPlugins` на машине нет |

**Варианты подхода (сравнение до кода).**

| | Подход | Плюсы | Минусы | Решение |
|---|---|---|---|---|
| A | только реестр `Uninstall` | один источник, быстро, версии есть | теряет версии Max у продуктов без года в имени; не видно пакетов без записи в Uninstall | отклонён как единственный |
| B | только файловая система (`Program Files`, `ProgramData`…) | работает без реестра, видны подпапки версий Max | нет версий продукта, много шума и ложных совпадений по имени | отклонён как единственный |
| C | **гибрид: реестр `Uninstall` + известные папки вендоров + `ApplicationPlugins`**, один продукт — одна строка, источники объединяются | версии из реестра и манифестов + версии Max из папок, честный источник у каждого поля; легко тестируется подменой источников | нужно поддерживать таблицу правил `RULES`/`VENDOR_DIRS` | **выбран** |
| D | WMI `Win32_Product` / PowerShell `Get-Package` | «официальный» список пакетов | `Win32_Product` запускает проверку/переустановку MSI и медленный; PowerShell — внешний процесс и зависимость от окружения | отказ |

**Модуль (`environment_scan.py`, 684 стр., без Qt).** `classify(text) -> Match|None` — таблица
`RULES` (вендор + тип + продукт), имя нормализуется (`\ / - _` → пробел, нижний регистр);
патчи (`SP5`, `Service Pack`, `Hotfix`, `Update N` + упоминание 3ds Max) распознаются раньше
правил; сама 3ds Max отсеивается (`BASE_MAX_RE`), посторонний софт не попадает — правила не
ищут слово «max» само по себе (мессенджер «MAX» из `Program Files\MAX`, Adobe Bridge, Seagull
License Server, Maya, Cinema 4D — мимо). `EnvComponent`: `name`, `vendor`, `kind`
(render/plugin/bridge/software/patch/package), `versions`, `max_versions`, `paths`, `sources`,
`display_names` + свойства `kind_label`, `version`, `max_version`, `path`, `source`.
`scan_environment(entries, env, package_roots_override, vendor_dirs, log)` — источники можно
подменить (temp-дерево, словарь переменных окружения) для headless-тестов; `read_uninstall_entries`,
`VENDOR_DIRS`, `package_roots`; `summary`/`summary_line`, `format_report` (txt), `to_json`,
`write_report(path, fmt)`. Скан только читает; путь `DisplayIcon\…\uninstall` не берётся; битый
манифест, файл вместо папки, отсутствие ветки реестра — не ошибка.

**Покрытие (правила).** Рендеры: V-Ray, Corona, Chaos Vantage, MAXtoA/Arnold, Redshift, Octane,
FStorm. Плагины: Chaos Scatter, Phoenix FD, iToo (Forest Pack/RailClone), Ornatrix/Ephere,
Thinkbox (Krakatoa/Frost/Stoke), CivilView, Retopology Tools, Advanced Modeling Tools, Scene
Converter, Populate Data, Curlipse, Relink Bitmaps, nPower/PowerTranslators, Polygon Cruncher,
ColorCorrect. Мосты: Chaos Cosmos, Substance 3D for 3ds Max, Quixel Bridge, HDR Light Studio,
DirectConnect, Revit Interoperability, Inventor Server Engine, Interoperability Engine Manager.
Софт: Chaos License Server (+VRLService), Chaos Unified Login, Backburner, Deadline, Megarender,
Substance 3D Painter. Патчи: SP/hotfix/update для 3ds Max. Пакеты: `ApplicationPlugins` без
знакомого вендора — тип «пакет» (место заведомо относится к Max). Неизвестные имена из Uninstall
и папок **не показываются** — не выдумываем (обоснование: 559 из 599 записей реестра — не
окружение Max).

**Что реально нашлось на машине (17.12.2026):** 28 компонентов — рендер 3 (V-Ray 4.10.02 /
6.10.06 для 2014/2022/2024, Chaos Vantage 2.7.0, MAXtoA 5.0.0.93 + 5.6.2.0 для 2022/2024),
плагин 11 (Chaos Scatter, CivilView, Advanced Modeling, Retopology, Curlipse 2014–2024, Relink
Bitmaps, nPower/PowerTranslators, Polygon Cruncher, ColorCorrect, Populate Data, Scene Converter),
мост 7 (Chaos Cosmos, HDR Light Studio, Substance 3D for 3ds Max 2022, DirectConnect, Revit
Interoperability, Inventor Server Engine, Interoperability Engine Manager), софт 5 (Chaos License
Server, Unified Login, Backburner, Megarender, Substance 3D Painter 9.1.2), патч 2 (3ds Max 2014
SP5/SP6). Не попали (и правильно): сама 3ds Max 2014/2022/2024, Autodesk Composite 2014, Maya2024,
Maxon Cinema 4D, Material Library, Identity Manager, Essential Skills Movies, Adobe-приложения,
Seagull License Server.

**UI (`main.pyw`, 1037 → 1143 стр.).** `QTabWidget`: «📦 Скрипты» — весь прежний интерфейс без
изменений (установка, удаление, таблицы, журнал) и «🌍 Окружение Max» — сводка, таблица из 7
колонок (Имя / Тип / Вендор / Версия / 3ds Max / Путь / Источник), «🔄 Обновить окружение»,
«💾 Экспорт отчёта (txt/json)» (расширение по фильтру диалога, ошибка записи → предупреждение +
строка в журнал); скан выполняется при запуске и по кнопке. Справка дополнена разделом о вкладке.
Почему вкладка, а не пункт меню: таблица на 28+ строк не помещается в уже занятое окно
(очередь, отчёт, журнал, установленные), а вкладка не ломает существующий сценарий установки.

**Проверено (§11).** headless `test\_check11.py` — **106/106** (28 положительных + 13 патчей,
18 отрицательных имён, `max_years`, temp-дерево: слияние трёх источников, патч, незнакомый и
битый пакет, пустой случай, файл вместо папки, «скан не меняет temp-дерево», отчёты txt/json,
живой скан 28, модуль без Qt); smoke UI offscreen `test\_smoke11.py` — **58/58** (2 вкладки,
7 колонок, обновление, экспорт json/txt/без расширения/отмена/ошибка записи, справка и «О
Программе» из `app_meta`, все прежние виджеты на месте, установка `.ms` и `registry_store`
работают, `APP_VERSION` = 1.0). Временные файлы удалены.

**Не покрыто / осталось:** вендоры вне `RULES` (новый продукт = одна строка в таблице правил;
неизвестный вендор из чужой папки не показывается); версии продукта у папок без реестра/манифеста
не определяются; `DisplayIcon`-путь у части записей условен; «годы Max» из имени — эвристика
(напр. `PowerTranslators_2021` даёт 2021); `.py` в Max (B27) и расширения плагинов (B28) не
трогались; скриншоты вкладки не делались (`screenshots\`).

### 5.14 Анализ сцены `.max` (B18) и вкладка «Проверка работоспособности» (§12, 17.12.2026)

**Аудит: как узнать, какие плагины нужны сцене.** Варианты (до кода):

| | Подход | Плюсы | Минусы | Решение |
|---|---|---|---|---|
| A | офлайн-разбор `.max` | Max не нужен, быстро | `.max` — OLE-контейнер: имён DLL/плагинов и таблицы «class ID ↔ плагин» в разбираемом виде в нём нет — это знает только Max | отклонён |
| B | парсинг лога Max после ручного открытия сцены | без новых вызовов | «до» открытия не проверить, лог не пишет список недостающих плагинов | отклонён |
| C | **`3dsmaxbatch.exe` + MAXScript-зонд** (`loadMaxFile … quiet:true` → `SceneMissingPlugIns.GetMissingPlugInCount()/GetMissingPlugInFileName()/GetMissingPlugInClassName()/GetMissingPlugInClassID()/GetMissingPlugInDescription()`) | точный ответ самого Max; тот же API, что у стокового `Macro_MissingPlugInEntitiesExplorer.mcr`; сцена не сохраняется | нужен установленный Max и лицензия; запуск небыстрый; таймаут обязателен | **выбран** |
| D | `3dsmaxcmd.exe` | есть в старых версиях | утилита для рендера/печати, риск запуска рендера (запрещено), `-script` не документирован для этой задачи | отказ |

**Факт по машине (17.12.2026).** `3dsmaxbatch.exe` — у Max 2022 (332 960 Б) и 2024 (158 816 Б);
у 2014 нет (утилита появилась в 3ds Max **2018.4** → статус `no_batch`). `-help` печатает
ключи `-log`, `-listenerlog`, `-v`, `-dm`, `-mxsString` (код 0). `3dsmaxbatch.exe` — лаунчер:
запускает `3dsmax.exe -batch …` и передаёт скрипт через pipe, поэтому снимать надо дерево
процессов. Живой запуск зонда: **Max 2022** — 7 с, в stdout (UTF-16) `License Error: Error code
25 from unknown AdskLicense vendor`, `Authorize for license 3DSMAX2022 failed -
ADLSDK_STATUS_LICENSE_NOT_CHECKED_OUT`, `License Startup Error`, код возврата −8 (лицензии
нет); **Max 2024** — после `License tampering checks passed` висит (IdServices: «Failed to
refresh token. Not logged in», AdSSO не найден), снят по таймауту, процессов-сирот не осталось.
Вывод: на этой машине пакетная лицензия недоступна — анализ сцены живым Max не проверить,
модуль отдаёт понятное сообщение (лицензия/таймаут), не падает.

**Модуль (`scene_analysis.py`, 882 стр., без Qt).** `build_probe_script` (MAXScript: `loadMaxFile`
с `quiet:true` и фолбэком без него, `SceneMissingPlugIns.*`, маркеры `SDM_*`; **нет**
`saveMaxFile`/`saveNodes`/рендера), `_maxscript_string`, `parse_probe_output`, `batch_command`
(`-log`, `-listenerlog`, `-v 3`), `run_probe` (таймаут; stdout+stderr 3dsmaxbatch в
`sdm_probe_console.txt`; снятие дерева процессов — `psutil`, иначе `taskkill /T`; отдельно
добивается осиротевший `3dsmax.exe -batch`), `name_tokens`/`_match_component`/`match_missing`
(вердикты: `missing` — не хватает, `not_loaded` — файл лежит в `plugins`/`stdplugs`, но не
загрузился, `other_version` — продукт есть, но для другой версии Max, `installed` — продукт в
окружении, но Max его не увидел), `installed_patches`, `resolve_max`, `analyze_scene`
(статусы `ok` / `load_failed` / `no_scene` / `no_max` / `no_batch` / `timeout` / `error`;
никогда не бросает исключений; временная папка удаляется), `_license_note`, `format_report`.
Сравнение — `environment_scan.scan_environment()` + файлы `plugins`/`stdplugs` + пакеты
`ApplicationPlugins`; сцена не хранит требований к патчам — патчи показываются справочно.

**Проверка работоспособности (`health_check.py`, 408 стр., без Qt).** Зеркало блокировки
установки: там Max обязан быть закрыт, здесь — **запущен** пользователем. `max_processes`
(`psutil`, `-batch` не считается), `max_log_candidates`/`latest_max_log` (лог Max —
`%LOCALAPPDATA%\Autodesk\3dsMax\<версия> - 64bit\<язык>\Network\Max.log`, факт машины;
фолбэки `<язык>\Max.log`, `3dsmax.log`), `build_context`, `collect_items` (записи реестра +
`inventory.scan_installed`, «вне программы»), `check_item`/`check_items` — статусы: `loaded`
(«загружен»: имя есть в логе Max без ошибки), `not_visible` («не видно»: Max запущен, в логе
имени нет), `files_ok` («файлы на месте»: Max не запущен), `visual` («нужна визуальная
проверка»: макросы, Startup, скрипты из `scripts`), `no_files` («файлы не найдены»);
`summary`/`summary_line`/`format_report`. Техпроверка §8 (`installers.verify_install`) не
трогалась.

**UI (`main.pyw`, 1143 → 1413 стр.).** Вкладка «🎬 Анализ сцены»: поле пути (только чтение),
«📁 Выбрать .max», флажок «Сравнивать с установленным», «🔍 Проверить сцену» (анализ в
`SceneAnalysisWorker(QThread)`, окно не висит), таблица 5 колонок (Плагин/файл, Класс,
Класс (ID), Статус, Что делать), сводка и отчёт в «Журнал». Вкладка «🩺 Проверка
работоспособности»: подсказка «1) Запустите 3ds Max…», таблица 7 колонок с флажками
(по умолчанию сняты), «✅ Выбрать все»/«⬜ Снять выбор»/«🔄 Обновить список»/«🩺 Проверить
отмеченные», статус-строка (процесс + лог), примечания. Справка — два новых раздела.

**Проверено (§12).** headless `test\_check12.py` — **123/123** (зонд: только чтение,
экранирование путей; разбор `SDM_*`; вердикты и патчи; `analyze_scene` с заглушкой вместо
3dsmaxbatch на Python: `ok`/`load_failed`/`timeout`/нет результата/нет Max/нет batch/не
`.max`/лицензия UTF-16/`compare=False`/автоудаление temp; `health_check`: кандидаты лога,
контекст, 5 статусов, сводка, отчёт, `collect_items`); smoke UI offscreen `test\_smoke12.py` —
**54/54** (4 вкладки, анализ сцены через воркер, `compare=False`, таймаут, флажки и выбор,
Max запущен/не запущен, справка и «О программе», `APP_VERSION` = 1.0). Заглушка `.cmd`
на машине заблокирована групповой политикой → заглушкой служит `sys.executable` + зонд на
Python. Живой прогон: 2022 — ошибка лицензии за 7 с, 2024 — таймаут 26.7 с, сирот нет.

**Не сделано / осталось:** реальный разбор сцены на живом Max не проверен (пакетной лицензии
на машине нет — проверить Заказчику при входе в учётную запись); офлайн-разбор `.max` не
делался; патчи сценой не задаются (справочно из скана); скриншоты вкладок не делались;
B20 (оценка системы под сцену) — отдельная задача.

### 5.15 Оценка системы под 3ds Max и под сцену (B20, §13, 17.12.2026)

**Аудит: что мерить и откуда (варианты до кода).** Источники железа (только чтение):
`psutil.virtual_memory()` / `cpu_count()` / `disk_partitions()+disk_usage()`; `platform` +
`sys.getwindowsversion()` (ОС, сборка, разрядность); реестр Windows `winreg` — марка CPU
(`HARDWARE\DESCRIPTION\System\CentralProcessor\0\ProcessorNameString`) и видеокарты
(`SYSTEM\CurrentControlSet\Control\Class\{4d36e968-…}\000N`: `DriverDesc` +
`HardwareInformation.qwMemorySize`; старый `MemorySize` — REG_DWORD, у объёмов ≥ 2 ГБ
переполнен — не используется).

| | Подход | Решение |
|---|---|---|
| A | только `platform`/`psutil` — без GPU | отклонён: без видеокарты не ответить на требование Autodesk |
| B | WMI `Win32_VideoController` через PowerShell/COM (`subprocess`) | отклонён: медленно (~1–2 с), внешний процесс, зависимость от окружения |
| C | **реестр Windows (`winreg`, stdlib) + `psutil` + `platform`** | **выбран**: без новых зависимостей, быстро; факт на машине (RTX 4080 SUPER, 16 ГБ — из `qwMemorySize`) |
| D | DXGI через `ctypes` | отклонён: сложный COM-маршалинг ради тех же данных |

Виртуальные адаптеры (RDP, зеркала, `Basic Display`, VMware/Parsec/AnyDesk/Citrix…) отсеиваются по
имени (`is_virtual_gpu`); дубли имён схлопываются; для оценки берётся настоящая видеокарта с
наибольшей VRAM.

**Справочник требований — `system_requirements.json`** (schema 1): 2014, 2021, 2022, 2023, 2024;
у каждой версии `source` («Autodesk — System requirements for 3ds Max <год>») и
`evidence: документация`; общая пометка `checked_note` — онлайн-сверка 17.12.2026 не выполнена
(autodesk.com — HTTP 403, web.archive.org — HTTP 429); порог по числу ядер CPU и запас диска —
`cores_evidence: "оценка"` (Autodesk число ядер не задаёт, для диска называет только минимум).
Версии 2020, 2025–2027 в справочнике отсутствуют — программа честно пишет «нет данных по
версии …», не выдумывает.

**Модуль (`system_estimate.py`, 963 стр., без Qt).** `SystemInfo`/`GpuInfo`/`DiskInfo`,
`collect_system()` (подмены `gpu_entries`/`disks`/`memory` для тестов), `is_virtual_gpu`,
`read_gpu_registry`, `gpus_from_entries`, `load_requirements`/`available_versions`/
`requirements_for`, `estimate_for_max(version)` → `SystemEstimate` (вердикты
`ok`/`tight`/`low`/`unknown` — «потянет / на пределе / не потянет / нет данных»; `CheckDetail`
по ОС, RAM, CPU, GPU, диску: что / требуется / есть / уровень / примечание; принимаются и
внутренние номера вида `26.0`), `estimate_for_scene(scene_info)` → `SceneEstimate` (по
`SceneAnalysisResult` или словарю; класс нагрузки `light`/`moderate`/`heavy` по числу узлов —
пороги 20 000 / 150 000; тяжёлые подсистемы по именам классов — V-Ray, Corona, Arnold, Redshift,
Octane, FStorm, tyFlow, Forest Pack, Chaos Scatter, Phoenix FD, FumeFX, Krakatoa, Bifrost,
Hair/Fur, Cloth, частицы, Substance — поднимают «лёгкую» до «средней»; ориентир RAM 8/16/32 ГБ;
«недостаточно данных», если анализа нет / анализ не удался / узлов и классов 0 / RAM не
определена), `heavy_subsystems`, `format_system_estimate`, `format_scene_estimate`. Оговорка
«оценка, не гарантия» (`DISCLAIMER`) есть в каждом результате.

**Факт на машине (17.12.2026):** Windows 10 (10.0.19045) 64-bit, Intel Core i7-14700KF (20 ядер /
28 потоков), RAM 63.8 ГБ, NVIDIA GeForce RTX 4080 SUPER 16.0 ГБ VRAM (плюс виртуальные
Remote Display ×2, DameWare Mirror, Basic Display — отсеяны), диски C: 573.5/953.2 ГБ,
D: 174.9/465.8 ГБ, E: 432.3/1862.9 ГБ. Вердикты: 2024 — потянет (Windows 10 21H2+), 2022 —
потянет, 2014 — потянет; 2020 — нет данных (версии нет в справочнике).

**UI (`main.pyw`, 1413 → 1582 стр.).** Пятая вкладка «🖥 Оценка системы»: строка железа
(`system_summary`), «🎯 Версия 3ds Max» (`estimate_version` — установленные Max + версии
справочника, подпись «(установлена)» / «(справочник)»), «🔄 Обновить железо»
(`refresh_system_estimate`), «🧮 Оценить систему» (`run_system_estimate`; пересчёт и при смене
версии), вердикт (`estimate_verdict`) и таблица 5 колонок «Параметр / Требуется / Есть /
Оценка / Примечание» (`estimate_table`), блок «🎬 Оценка сцены» (`run_scene_estimate`: строка
`scene_estimate_label` + отчёт `scene_estimate_view` по последнему `_scene_result`,
автообновление после анализа сцены), оговорка «оценка, не гарантия» (`estimate_disclaimer`).
Прежние 4 вкладки не менялись; справка — раздел про вкладку.

**Проверено (§13).** headless `test\_check13.py` — **145/145** (справочник: файл, пометки,
версии, битый путь/JSON/формат; разбор GPU: `qwMemorySize` против переполненного DWORD,
виртуальные адаптеры, дубли; `collect_system` реальный и с подменами; `estimate_for_max`:
потянет / на пределе / не потянет по каждому параметру, нет версии → «нет данных», `26.0` →
2024, поле без чисел → «нет данных», пустые данные → unknown; `estimate_for_scene`: нет
анализа / ошибка / timeout / пустая сцена / лёгкая / средняя / тяжёлая / RAM 0 / недостающие
плагины; отчёты; справочник не изменён, Qt не импортирован). smoke UI offscreen
`test\_smoke13.py` — **48/48** (5 вкладок, список версий, реальное железо, сценарии на
подменённом железе, «нет данных» по 2020, «Обновить железо», автооценка сцены после анализа,
справка, «О программе», `APP_VERSION` = 1.0). Старый `test\_smoke12.py` ждёт 4 вкладки и не
правился (правило `test\`); актуальная проверка UI — `_smoke13.py`.

**Не сделано / осталось:** онлайн-сверка требований Autodesk (403/429) — справочник помечен «по
документации»; версия DirectX у GPU не проверяется; эвристика сцены — по узлам и классам,
реальное потребление RAM не измеряется; версии 2020 и 2025+ в справочник не добавлялись (нет
уверенных данных); скриншоты вкладки не делались.

### 5.16 Стартовый пакет: аудит и план §16–§19 (17.12.2026)

* **Что сделано (§15):** только аудит и план — сборка `.exe`, выкладка на GitHub и лаунчер
  **не реализовывались**. Разбор `стартовый пакет на изучение\` (48 файлов, 373 235 Б,
  только чтение) — в `memory-bank/starter-kit-audit.md`: `_exe\` (kit-сборщик 972 стр.,
  `MIN_PYTHON=(3,10)`, автопоиск точек входа, лончер по `launcher` в имени, hidden-import
  из AST, flet_web, иконка, `OUT\build.log`, повтор при `0xC0000142`, pip внутри нет,
  `--add-data` **нет**); `_github-kit\` (`github_config.py`: токен из `GITHUB_TOKEN`/`.env`
  → `GH_TOKEN`, `masked()`, `run_gh()`, `check_auth()`; скриншоты экрана и окна; `icon\`;
  `templates\python-ci.yml`); `_Starter-kit\` (`templates\*` совпадают с нашими по SHA-256,
  `workflow.md` в проекте новее); `wrk\` (не копируется); `примеры из других программ\`
  (лаунчеры ArtFlow/PixForge на tkinter: `REQUIRED_PACKAGES` из кода через `ast`,
  `pip install --user --upgrade`, лог, skip-файл, CLI `--check`/`--install`; сборщик
  PixForge 586 стр.; `ArtFlow_launcher.spec`).
* **Факты 17.12.2026 (только чтение):** Python 3.15.2; `pyinstaller` 6.22.3 в 3.15.2;
  `gh` 2.105.0, `gh auth status` → NikiFils (keyring), active; `git` есть, `remote` нет,
  ветка `master`; Pillow и `uppercut-windows-window-capture` установлены; в
  `_github-kit\.env` только `REMOTE_PC_MCP_TOKEN` (`GITHUB_TOKEN` не задан — `run_gh()`
  откажет, `gh` при этом авторизован через keyring); токены не выводились.
* **Выбранные варианты:** сборка — кит `_exe\` целиком (A), выкладка — кит `_github-kit\`
  + `gh release create` (A), лаунчер — отдельная программа на tkinter по образцу (A);
  альтернативы и обоснование — `starter-kit-audit.md` §6.
* **Риски (решить в §16–§19):** нет `--add-data` → `system_requirements.json` в `.exe`
  (рекомендация: автодобавление `--add-data "<корень>\*.json;."` в скопированном
  `_exe\build_exe.py`); имя `.exe` из имени папки (`3Ds_Max_Script_Manager.exe`);
  иконки нет; `python-ci.yml` ищет `test_*.py`, а наши тесты — `test\_check*.py`
  (папка в `.gitignore`); `.gitignore` без `*.spec`; `GitHub/` закрыт (в §17 убрать,
  если он станет частью репозитория).
* **План §16–§19 (B29–B32 в `backlog.md`):**
  1. **§16 / B29 — сборка `.exe` в `OUT\`:** скопировать `_exe\` в корень;
     `py -3 _exe\build_exe.py --dry-run` (цель одна: `main.pyw` → `OUT\<Имя>.exe`, без
     консоли); решить `--add-data` для `system_requirements.json`; собрать и **проверить
     запуск** (окно, 5 вкладок, оценка системы читает справочник из `_MEIPASS`); лог
     `OUT\build.log`; иконка — если Заказчик положит `.ico` в `_github-kit\icon\`.
  2. **§17 / B30 — выкладка на GitHub (`GitHub\`):** скопировать `_github-kit\` **без
     `.env`**, создать `GitHub\.env.example`/`.env` (токен вписывает Заказчик); `.gitignore`
     — убрать `GitHub/`, добавить `*.spec`; `gh repo create <Имя> --private --source .
     --remote origin --push`; релиз `gh release create v1.0 "<exe>" --title v1.0
     --generate-notes`; скриншоты `screenshot_window.py` в `screenshots\`; README с
     картинками; CI — по решению Заказчика.
  3. **§18 / B31 — лаунчер `3DSM_launcher.pyw`:** tkinter-установщик зависимостей
     (`REQUIRED_PACKAGES` в `main.pyw`, `ast`), проверка установленного, `pip install
     --user --upgrade`, лог и skip-файл, окно + CLI `--check`/`--install`/`--help`;
     сборка `py -3 _exe\build_exe.py --only launcher` → `OUT\<Имя>_launcher.exe`; «Запустить»
     — по решению Заказчика.
  4. **§19 / B32 — проверка окружения в `main.pyw`:** поверх `_module_present`/
     `_fail_missing_module` — сообщение «не хватает библиотек: …; запустите лаунчер
     `3DSM_launcher.pyw` (или `3DSM_launcher.exe`)»; `APP_VERSION` не менять.
  Зависимости: §17 после §16 (нужен `.exe` для релиза); §19 после §18 (нужно имя лаунчера);
  §18 и §16 независимы (сборка лаунчера — тем же сборщиком).

### 5.17 §16: уборка корня, пакет `deployer\`, сборщик `build_exe.py` + `build.bat` (B29 — частично, 17.12.2026)

* **Перенос без изменения логики.** 13 корневых модулей (`installers`, `registry_store`,
  `inventory`, `compat`, `environment_scan`, `health_check`, `log_manager`, `max_detect`,
  `max_versions`, `maxdrop`, `scene_analysis`, `single_instance`, `system_estimate`) переехали
  в пакет `deployer\` (`git mv`, история сохранена) + новый `deployer\__init__.py` (описание
  пакета). Импорты внутри пакета — относительные: `from . import compat`, `from . import
  registry_store`, `from . import inventory`, `from . import installers`, `from . import
  max_versions`, `from . import environment_scan`, `from . import max_detect`, `from .installers
  import Target`; `environment_scan` берёт `app_meta` из корня (абсолютный импорт). `main.pyw`:
  `from deployer.installers import Target, MzpInstaller, install_file, uninstall_record,
  verify_install`, `from deployer.inventory import KIND_LABELS, scan_installed, remove_foreign`,
  `from deployer import registry_store, compat, maxdrop, single_instance, log_manager,
  max_detect, environment_scan, scene_analysis, health_check, system_estimate`; `app_meta` — в
  корне. Тела функций не менялись (кроме пути справочника, см. ниже).
* **Путь справочника.** `system_estimate.REQUIREMENTS_FILE` был `Path(__file__).parent /
  "system_requirements.json"` — после переезда это была бы папка `deployer\`. Введена
  `_requirements_dir()`: `sys._MEIPASS` в собранном `.exe` (файл кладётся `--add-data
  system_requirements.json;.`), иначе `Path(__file__).resolve().parent.parent` — корень проекта.
  `load_requirements()`/`available_versions()` не менялись.
* **Сборщик `build_exe.py` (корень) — на основе кита `_exe\build_exe.py`** (взята логика:
  `MIN_PYTHON=(3,10)` + перезапуск через `py -3`, `--dry-run` не создаёт ни папок, ни лога,
  `OUT\build.log`, повтор при `0xC0000142`, `child_env()` без PYTHONHOME/PYTHONPATH, pip не
  вызывает, `--clean-all`, `--onedir`, `--windowed/--console`, `--hidden-import`, `--collect-all`,
  `--no-pause`). Отличия (цели фиксированы под проект): `main.pyw` →
  `OUT\3Ds_Max_Script_Manager.exe` (`--windowed`, hidden-import `PySide6`, `psutil` + сторонние
  из AST точки входа, `--add-data "<корень>\system_requirements.json;."`), `launcher.pyw` →
  `OUT\3DSM_Launcher.exe` (нет файла — «launcher.pyw не найден, пропуск»; появится в §18),
  иконка: `--icon` → корень → `GitHub\icon\*.ico` (сейчас там только PNG — без иконки),
  `--only app|launcher|both`, `--name`, `--root` (по умолчанию папка скрипта, `__file__`),
  flet-правила и автопоиск `*.pyw` убраны как ненужные. `build.bat` (корень, ASCII-only) —
  двойной клик → `py -3 build_exe.py`, аргументы пробрасываются.
* **Проверено (§16).** `py -3 -B` импорт всех 13 модулей `deployer.*` + `app_meta` (Qt не
  импортирован), `REQUIREMENTS_FILE` найден, версии справочника 2024/2023/2022/2021/2014,
  `estimate_for_max("2024")` → «потянет»; `py -3 -B build_exe.py --dry-run --no-pause` →
  1 цель (`3Ds_Max_Script_Manager.exe`, `--windowed`, hidden-import 2, add-data 1) + «launcher.pyw
  не найден, пропуск»; `OUT\`, `build\` не созданы. Адаптированные копии прежних тестов
  (в `test\`, удалены после прогона): `_check12` — 123/123, `_check13` — 145/145, `_smoke12` —
  53/54 (S1 «вкладок 4» — известный, тест §12 не правился после §13), `_smoke13` — 48/48.
  Временные файлы и `test\sdm12_*` удалены.
* **Не делалось / осталось:** фактическая сборка `.exe` и проверка запуска — §19 (B29 — частично);
  `launcher.pyw` и `3DSM_Launcher.exe` — §18 (B31); иконки `.ico` нет; `*.spec` в `.gitignore`
  добавлен (spec-файлы и так в `build\spec`); B28, B30–B32 не трогались.

### 5.18 §18: лаунчер `launcher.pyw` (tkinter), предупреждение в `main.pyw`, иконка PNG→ICO (B31, B32 закрыты, 17.12.2026)

* **Иконка (A01).** `GitHub\icon\Иконка менеджера скриптов 3ds Max.png` — 1254×1254, RGB (без
  альфа-канала), 1.87 МБ. Конвертация Pillow (правило «ИИ не конвертирует» явно разрешено задачей):
  `icon.ico`, размеры 16/32/48/64/128/256, 131 291 Б. Место — **корень** проекта: `GitHub/` в
  `.gitignore` (в свежем клоне иконки бы не было), а `build_exe.find_icon` ищет корень **первым** —
  иконку получают оба `.exe` (`--icon "<корень>\icon.ico"`), лаунчер берёт её для значка окна
  (`iconbitmap`, Pillow не требуется). PNG не удалялся. `build_exe.py` — правка только docstring.
* **Лаунчер (A02) — варианты:** (A) PySide6 — сам может отсутствовать (отказ); (B) **выбран**
  отдельный `launcher.pyw` на tkinter (stdlib + tkinter, по образцам PixForge/ArtFlow); (C) tkinter
  внутри `main.pyw` — не работает, если PySide6 нет (импорт Qt в начале файла). Только stdlib:
  `tkinter`, `subprocess`, `threading`, `queue`, `dataclasses`, `importlib.metadata`, `re`.
  Что умеет: Python ≥ 3.15 (`python_candidates` — `py -3` → текущий → `python` из PATH;
  `probe_python` → `PythonInfo`; `choose_python`; `python_problem` — понятный текст с найденными
  версиями); `requirements.txt` (`parse_requirements`: `Имя>=версия`, `#`, `-r`/`--…`, `[extra]`;
  `spec_satisfied`: `>= > <= < == != ~=` по PEP 440; `collect`/`missing_requirements`); таблица
  «Пакет / Требуется / Есть / Состояние» (первая строка — Python); кнопки «Проверить снова»,
  «Установить недостающее» (`pip install --user --upgrade --no-input` только недостающих,
  `run_pip`: вывод построчно в журнал окна + `%LOCALAPPDATA%\AutoDeploy\logs\launcher.log`,
  нет pip/ошибка → `(False, код)` и подсказка `ensurepip`, не падает), «Запустить» (`launch_plan`:
  `3Ds_Max_Script_Manager.exe` рядом с лаунчером → иначе `main.pyw` через найденный Python 3.15+
  (pythonw), иначе `.exe` из `OUT\`/родителя; UAC не просит — его вызывает сама программа),
  «О программе»/«Справка» (F1, Esc — `app_meta.py`: название/версия/автор, без литералов),
  значок окна `icon.ico`, CLI `--check`/`--install`/`--version`/`--help`, заголовок
  «3ds Max Script Manager Launcher» (`f"{APP_TITLE} Launcher"`). Пути — от `__file__`/папки `.exe`.
* **`main.pyw` (A03).** Импорт `app_meta` поднят выше проверок; `python_version_problem` (Python
  < 3.15 → текст + совет лаунчера), `missing_dependencies` (PySide6, psutil + `requirements.txt`),
  `missing_dependencies_message` (список, `pip install -r`, совет `3DSM_Launcher.exe`/`launcher.pyw`),
  `_show_fatal` (stderr → QMessageBox если Qt есть → MessageBoxW, заголовок `APP_TITLE`),
  `_fail_missing_dependencies`, обёртка `_fail_missing_module` (прежнее имя сохранено),
  `_module_present` на месте. Обе проверки — до импорта Qt, лока экземпляра и `run_as_admin()`.
  Логика установки/удаления/вкладок не менялась.
* **Сборщик (A04).** `build_exe.py --dry-run --no-pause`: **2 цели** —
  `3Ds_Max_Script_Manager.exe` (`--windowed`, `--hidden-import PySide6 psutil`, `--add-data
  system_requirements.json;.`) и `3DSM_Launcher.exe` (`--hidden-import tkinter`), у обеих
  `--icon "<корень>\icon.ico"`; «launcher.pyw не найден» больше не печатается; `OUT\`, `build\`
  не создавались (фактическая сборка — §19).
* **Проверено (§18).** `test\_check18.py` — **114/114** (ICO-заголовок/размеры, PNG цел; лаунчер
  импортируется без PySide6 и без tkinter, метаданные из `app_meta`; разбор requirements,
  спек-операторы, `collect` на подменах и на реальных пакетах; Python 3.14/3.15, `probe_python`,
  `detect_pythons`; `pip_command`, `run_pip` без реального pip; `launch_plan`/`app_source_path`;
  CLI `--check`/`--version`/`--help` и лог; `main.pyw` — `python_version_problem((3,10,4))`,
  `missing_dependencies` с подменой `present` и своим `requirements.txt`, текст сообщения,
  `sys.exit(1)`, порядок «проверки до `run_as_admin()`», `APP_VERSION` = 1.0; `build_exe --dry-run`
  — 2 цели + иконка, `OUT\` пуст). `test\_smoke18.py` — **38/38** (окно tkinter: заголовок,
  значок, таблица 3 строки, кнопки и их состояния, журнал, «О программе»/«Справка»
  открываются/закрываются, F1/Esc, сценарии «нет psutil» и «Python 3.14», `run_app` с подменой
  `launch_app`). Регресс: главное окно `main.pyw` offscreen — 5 вкладок, «О программе»/«Справка»,
  `1.0`. Временные тесты (`_check18`, `_smoke18`, `_regress18_tmp`), каталоги `test\sdm18_*`,
  `__pycache__` удалены.
* **Не делалось / осталось:** фактическая сборка `.exe` и запуск `3DSM_Launcher.exe` — §19;
  `screenshots\` не наполнялся; PNG без альфа-канала — иконка непрозрачная (как исходник);
  `~=` реализовано по PEP 440 (совместимость до последнего компонента); маркеры/лок
  единственного экземпляра для лаунчера не делались (не требуется задачей).

### §5.19 — §20: UI-порядок, фильтры, справочник 2025–2027, иконка `GitHub\icon\icon.ico`

* **Вкладки (A01).** «📦 Скрипты» разделена на «📥 Установка» и «🗑 Удаление»; все прежние
  функции на месте (drop/очередь/версия/«Блок если Max запущен»/«Установить»/совместимость/
  перетаскивание/отчёт; таблица установленных 6 колонок, «Обновить», «Удалить выбранное»,
  скан стандартных папок, счётчики `installed_summary`). Журнал — один общий внизу окна под
  `QTabWidget` в `QSplitter` (`main_splitter`, stretch 4:1, min 90 px): виден на всех
  вкладках, не дублируется, граница тянется мышью. Футер `self.footer` — название, код,
  версия и автор только из `app_meta.py` (литерала автора в `main.pyw` нет); «О программе» и
  «Справка» остались в меню «Справка» (в каждую вкладку не добавлялись).
* **Растяжение (A02).** `_stretch_table`: `Expanding` по обеим осям, min 140–200 px, прокрутка
  по пикселям, строки 24 px; очередь — `Expanding`; `log_view` без `setMaximumHeight(80)`;
  таблицы в layout со stretch (отчёт 2, оценка 2:1); `scene_estimate_view` min 80.
* **Окружение (A03).** `environment_scan`: `matches_max_version` (компоненты версии + общие
  без привязки к версии), `filter_components`, `sort_components` (тип/вендор/имя/версия),
  `SORT_KEYS`/`SORT_LABELS`, `SYSTEM_VERSION_LABEL`, `scan_environment(max_version=…)`; UI:
  «🎯 Версия Max для скана», поиск, тип, сортировка, сводка «показано N из M» и срез.
* **Проверка (A04).** `health_check`: `origin_label`, `path_label`, `ORIGIN_*`, `ORIGIN_LABELS`,
  `SOURCES_TEXT`, `SORT_KEYS`/`SORT_LABELS`, `filter_items`, `sort_items`,
  `collect_items(origin, kind, query, max_version)`; таблица 8 колонок (флажок, имя, тип,
  версия Max, «Своё/чужое», «Где искал (путь)», статус, примечание); фильтры и поиск;
  «🎯 Версия Max (лог)» → `build_context(version=…)`.
* **Справочник (A05).** `system_requirements.json`: + 2015–2020, 2025–2027 (`evidence:
  "оценка"`, свой `source`, `estimated_note`); 2014/2021–2024 — `"документация"`; числа
  оценены по аналогии (онлайн-сверка не выполнялась — так и написано); вердикт показывает
  основание «требования: оценка/документация».
* **Иконка (A06).** `GitHub\icon\icon.ico` — единственное место; `build_exe.py` `icon_path` /
  `find_icon` (в корне не ищет, `icon_search_dirs` удалён); `launcher.pyw` `ICON_DIR`;
  `.gitignore`: `GitHub/*` + `!GitHub/icon/` + `GitHub/icon/*` + `!GitHub/icon/icon.ico`;
  `icon.ico` из корня удалён.
* **Проверено (§20).** `test\_check20.py` — **141/141** (срез версии, фильтры/сортировки
  окружения и проверки, справочник 2015–2020/2025–2027 и оценка на подменённом железе,
  иконка `GitHub\icon\icon.ico` в сборщике/лаунчере, `.gitignore`, `build_exe --dry-run` —
  `--icon "<корень>\GitHub\icon\icon.ico"`, статичные проверки `main.pyw`);
  `test\_smoke20.py` — **72/72** (6 вкладок, журнал вне вкладок в сплиттере, футер, растяжение
  при 1000×700 и 900×620, фильтры/срез окружения, колонки/фильтры проверки, вердикт 2027 с
  пометкой «требования: оценка», справка). Тесты удалены, `__pycache__` вычищен.
* **Не делалось:** фактическая сборка `.exe` (§19), скриншоты (§19/Заказчик), B28/B30 —
  не трогались; `APP_VERSION` = 1.0 не менялась.

### §5.20 — §19+§17: сборка `.exe` в `OUT\`, релиз `v1.0`, исправление `--check` лаунчера

* **Сборка (A01).** `py -3 -B build_exe.py --no-pause` (PyInstaller 6.22.3 / Python 3.15.2) →
  `OUT\3Ds_Max_Script_Manager.exe` — 48 591 419 Б (`--onefile --windowed`, hidden-import
  `PySide6`, `psutil`, `--add-data system_requirements.json;.`), `OUT\3DSM_Launcher.exe` —
  13 032 048 Б (hidden-import `tkinter`); иконка `GitHub\icon\icon.ico` у обоих
  (`Copying icon to EXE` ×2 в `OUT\build.log`, 16 788 Б). `build\temp`/`build\spec` удалены
  после сборки (`build/` в `.gitignore`); `OUT\*.exe` и `OUT\build.log` оставлены.
* **Проверка `.exe` (A02).** Приложение не запускалось (UAC): `CArchiveReader` —
  `system_requirements.json` в архиве, SHA-256 = исходник; `deployer.system_estimate`,
  `app_meta`, `PySide6` в PYZ; имитация `_MEIPASS` (`sys._MEIPASS` → распакованный
  справочник, импорт `deployer.system_estimate`) — 14 версий, `estimate_for_max('2024')` →
  «потянет»; `ExtractIconExW` — иконка-ресурс у обоих. Лончер: `--version`/`--help`/`--check`
  rc 0; `--check` — Python 3.15.2, PySide6 6.12.1, psutil 7.2.2 («есть», «ИТОГ: всё на месте»);
  окно tkinter открывается. Вывод CLI оконного `.exe` — в лог лаунчера.
* **Исправление (B29-остаток).** `collect()` проверял пакеты во встроенном интерпретаторе
  PyInstaller (без site-packages) → в `.exe` `--check` ложно «нет». Добавлены
  `PROBE_PACKAGES_CODE`, `query_python_packages`, `collect_for_python` в `launcher.pyw`
  (опрос найденного Python `py -3`); все вызовы `collect(...)` заменены; откат на `collect()`
  при ошибке опроса.
* **GitHub (A03–A04).** remote `origin` → `https://github.com/NikiFils/3DsMaxScriptManager.git`,
  ветка `master`, push, `README.md` (без открытой лицензии, «© 2026 NikiFils. All rights
  reserved.»), релиз `v1.0` с двумя `.exe`; в git не попали `OUT\*.exe`, `build\`, `old\`,
  `test\`, `стартовый пакет на изучение\`, `.env`; `GitHub/icon/icon.ico` — в git.
  `screenshots\` пуст — скриншоты не прикладывались.
* **Проверено (§19+§17).** `test\_verify19.py` — **26/26**, `test\_smoke19.py` — **3/3**,
  `test\_check_launcher19.py` — **16/16**; все временные файлы удалены. `gh release view v1.0`.
* **Не делалось / осталось:** CI (GitHub Actions) — не требовался; скриншоты — по желанию
  Заказчика; `APP_VERSION` = 1.0 не менялась; B28 не трогалась.

### §5.23 — §23: плагины `.dlo/.dlr/.dle/.dla/.gup`, скриншоты окон, онлайн-сверка справочника

* **B28 (A01).** `DluInstaller.EXTENSIONS` = `.dlu/.dlt/.flt` + `.dlo/.dlr/.dle/.dla/.gup`
  (`deployer\installers.py`); `can_handle` — 0.8 за расширение + 0.1 за `MZ` + 0.1 за
  `PackageContents.xml`; `install` — манифест → пакет в `ApplicationPlugins` (ProgramData →
  Program Files → `%APPDATA%`), иначе `plugins`; `uninstall` — базовая проверка путей;
  `verify_install` — файл/размер и манифест пакета (`registry_type == "package"`); реестр
  `plugin`/`package`. `compat.PLUGIN_EXTS` (+5) — предупреждение «плагин без манифеста»;
  `inventory.FIND_NAME_EXTS` (+`.dlu/.flt/.dlo/.dle/.dla`) — поиск одноимённых при удалении
  «чужого»; `main.pyw` — `QUEUE_EXTENSIONS` (+5), справка «Куда устанавливается»; `README.md` —
  список расширений. Существующие типы не менялись.
* **Скриншоты (B01).** Набор `_Screenshot-kit` (из `стартовый пакет на изучение\стартовые
  скриншоты\`) скопирован в `_screenshots\`: окно рисует Windows через `PrintWindow`
  (`ctypes` + Pillow), `make_screens.py` — драйвер, правила — `.clinerules\screenshots.md`.
  Снято 7 PNG в `screenshots\` (главное окно, «Удаление», «Окружение Max», «Оценка системы»,
  «О программе», «Справка», лаунчер). Съёмка — временным драйвером из `test\` (удалён):
  `IsUserAnAdmin` → 1 (без UAC), `3DSM_DATA_DIR` — временная папка, `max_detect.detect_versions`
  / `environment_scan.scan_environment` / `system_estimate.collect_system` / `scan_installed`
  подменены вымышленными данными (`C:\TestMax\...`, 3ds Max 2024), лаунчер — из копии в
  `C:\TestMax\Launcher` с `LOCALAPPDATA=C:\TestMax\AppData\Local`; в кадре нет `C:\Users`,
  `D:\Vibe Coding`, личных имён — каждый снимок просмотрен.
* **Онлайн-сверка (C01).** `autodesk.com` и `help.autodesk.com` — HTTP 403, `web.archive.org` —
  429 (Wayback availability API отвечает: снимки 2016/2018/2019/2020 есть, страницы не отдаются)
  → числа не менялись, «оценка» оставлена; `system_requirements.json` — пометка в `checked_note`.
* **Проверено.** `test\_check23.py` — **128/128** (5 расширений × `can_handle` / `install`
  плагина / пакета / `verify_install` / `uninstall`; регресс `.ms/.py/.mcr/.dll/.dlu/.dlt/.flt/
  .mzp` и неизвестного; `QUEUE_EXTENSIONS` — по AST `main.pyw`); драйвер съёмки — 6 снимков,
  `make_screens.py` — лаунчер; временные файлы, `test\sdm23_*` и `C:\TestMax` удалены.
  `APP_VERSION` = 1.0 не менялась.

### §5.25 — §25: `.py` в 3ds Max (B27, минимально), подтверждение плагинов §23, сверка справочника

* **Аудит `.py` (как 3ds Max запускает Python-скрипт).** У Max свой Python-хост (встроенный
  интерпретатор); `fileIn` читает файл как MAXScript и Python не исполняет (B24) — поэтому
  `.py`, просто лежащий в `scripts`, сам не запускается. Штатная точка входа из MAXScript —
  `python.Execute` (строка кода) и `python.ExecuteFile "<путь>"` (файл) — MAXScript Reference,
  раздел Python Interface; `pymxs` (в старых Max — `maxplus`) — обратное направление
  (из Python звать MAXScript), запуск файла он не решает. Startup Max выполняет только `.ms`
  из `scripts\Startup`, поэтому авто-старт `.py` — только через `.ms`-лаунчер. Онлайн-документацию
  сверить не удалось (help.autodesk.com — HTTP 403), опора — на известный интерфейс MAXScript.
* **Варианты.** (A) `.mcr`-обёртка в `usermacros`: `macroScript <имя>_py … python.ExecuteFile
  "<абсолютный путь .py>"` — **выбран** (как `.ms`: макрос категории AutoDeploy, назначается
  на кнопку/панель; сам `.py` по-прежнему копируется в `scripts`; ошибка запуска — try/catch
  с сообщением). (B) `.ms`-лаунчер в `scripts` — работает через Scripting → Run Script, но без
  макроса в меню. (C) Startup-лаунчер — авто-запуск при старте Max (нужен запуск «по кнопке»,
  не автозапуск). (D) ничего не делать (только копия в `scripts`) — прежнее поведение,
  неудобно. (E) регистрация через `pymxs` — всё равно требует `.ms`-старта, сложнее.
  B/C/D/E не реализованы — задокументированы.
* **Реализовано.** `deployer\installers.py`: `PyInstallerFile.install` — `.py` → `scripts`
  + при `target.usermacros` обёртка `usermacros\<имя>_py.mcr` (`_write_py_macro_wrapper`),
  `Report.dest` = `[.py, .mcr]`, реестр `type=script`, `paths` — оба файла; `_py_macro_name` —
  безопасный идентификатор MAXScript (латиница/цифры/`_`, crc32 при замене символов, префикс
  `py_` для имени с цифры), суффикс `_py` — не занять `.mcr` одноимённого `.ms`; `uninstall`
  удаляет оба файла (и обёртку по старой записи, где в реестре только `.py`), `.mcr` от `.ms`
  не трогает; `verify_install` для `PyInstallerFile` требует `.mcr` (если есть `usermacros`).
  `main.pyw` — справка «Куда устанавливается» (`.ms/.mse` и `.py`), `README.md` — строка
  «Установка». `APP_VERSION` = 1.0 не менялась.
* **Живьём не проверено (нет лицензии):** вызов `python.ExecuteFile` в Max 2022/2024, загрузка
  `usermacros\*_py.mcr`, кодировка UTF-8 в `.mcr` (кириллица в tooltip), абсолютный путь при
  переезде/апгрейде Max. Долг B33.
* **Плагины §23 (A).** Повторно подтверждено тестом §25: `.dlo/.dlr/.dle/.dla/.gup` —
  `DluInstaller`, `plugins` или пакет в `ApplicationPlugins`, реестр `plugin`/`package`,
  `verify_install`, `uninstall`; код §23 не менялся (задача §25 писалась до §23).
* **Сверка справочника (C).** Повторная попытка 17.12.2026: autodesk.com и help.autodesk.com —
  HTTP 403, web.archive.org — HTTP 429, DuckDuckGo — капча, Bing — пусто/не по теме. Числа не
  менялись, 2015–2020 и 2025–2027 — по-прежнему «оценка»; `system_requirements.json` —
  пометка §25 в `checked_note`.
* **Проверено.** `test\_check25.py` — **81/81** (плагины: 5 расширений × can_handle / выбор /
  install в plugins / реестр / verify / uninstall + пакет → ApplicationPlugins, пропажа манифеста,
  uninstall папки; регресс типов и отказа; `.py`: обёртка/содержимое/путь, verify, реестр,
  uninstall (новый и старый формат), без usermacros, имя с пробелом, `.ms`+`.py` рядом;
  справочник: «оценка» и `checked_note`; `main.pyw` по AST, `app_meta`, без Qt). Временные файлы
  и `test\_check25.py` удалены.

### §5.26 — §26: скриншоты без палева, пересборка `.exe`, релиз `v1.0`, шаблон лаунчера

* **Требования не менялись:** `requirements.txt` (`PySide6>=6.6`, `psutil>=5.9`) и
  `system_requirements.json` (числа/«оценка») — как в §25; онлайн-сверка не повторялась.
  `APP_VERSION` = 1.0 не менялась, лицензия — `No license` (без `LICENSE`).
* **Скриншоты (§26 A).** Снимались живым окном (не offscreen) через Win32 `PrintWindow`
  (`tools\tools\screenshot_window.py`), драйвер — временный `test\_shot26.py` (удалён):
  `IsUserAnAdmin` → 1 (без UAC), `single_instance.acquire` → пустой лок, `3DSM_DATA_DIR` →
  временная папка в `test\`, подмена `MaxDetector.get_versions`, `inventory.scan_installed`,
  `environment_scan.scan_environment`, `system_estimate.collect_system`,
  `health_check.build_context` / `check_item`, вымышленный результат анализа сцены и
  фейковый `registry.json` (`C:\TestMax\...`, 3ds Max 2024/2022, `DemoScript.ms`,
  `DemoMacro.mcr`, `DemoPlugin.dlu`, `SampleBundle`, Demo-железо). Окно искали по PID
  (`find_window(pid=...)`): заголовок «3ds Max Script Manager» имеет и окно IDE — первый
  прогон снял IDE и был отбракован. 9 PNG: 6 вкладок, «О программе», «Справка», лаунчер
  (копия в `C:\TestMax\Launcher`, `LOCALAPPDATA` → `C:\TestMax\AppData\Local`). Каждый кадр
  просмотрен: реальных путей/имён пользователя нет.
* **Сборка (§26 B).** `py -3 build_exe.py --no-pause` (PyInstaller 6.22.3): `OUT\3Ds_Max_Script_Manager.exe`
  48 596 052 Б (`--windowed`, `PySide6`/`psutil`, `--add-data system_requirements.json;.`),
  `OUT\3DSM_Launcher.exe` 13 032 888 Б (`tkinter`), иконка `GitHub\icon\icon.ico`; `OUT\build.log`;
  `3DSM_Launcher.exe --check` rc 0, `--version` rc 0; `build\`, `__pycache__` удалены.
* **Релиз (§26 C).** Коммит `§26` + `git push`; `gh release upload v1.0 … --clobber` — оба `.exe`
  перезалиты; `gh release view v1.0` — 2 ассета, не draft. `.exe` в git не идут (`OUT/`).
* **Шаблон лаунчера (§26 D).** `стартовый пакет на изучение\стартовый лаунчер\` (вне git):
  `launcher_template.pyw` (из `launcher.pyw`; блок НАСТРОЙКИ: `MAIN_SCRIPT_NAME`,
  `APP_EXE_NAME_OVERRIDE`, `REQUIREMENTS_NAME`, `ICON_CANDIDATES`, `ICON_PNG_CANDIDATES`,
  `MIN_PYTHON`/`MIN_PYTHON_TEXT`, `LOGS_SUBDIR`, `LOG_NAME`, `LAUNCHER_TITLE_SUFFIX`; метаданные —
  из `app_meta.py` с fallback, `APP_EXE_NAME`/`APP_DATA_DIR`/`APP_DESCRIPTION` необязательны,
  `DATA_DIR_ENV` = `<APP_NAME>_DATA_DIR`), `README.md`, `app_meta_example.py`,
  `requirements_example.txt`. Проверено: AST (1285 строк), `--version` («My Application 1.0
  (MyApp)»), `--help`, `--check` (rc 0, пакеты из `requirements.txt`), `LAUNCHER_TITLE`,
  `APP_EXE_NAME`, `log_path` — на пустом примере во `%TEMP%`, папка удалена.





### §5.27 — §27: живая проверка `.py` в 3ds Max (B33) + мост `3dsmax-mcp` в программе (B01)

* **Требования не менялись:** `requirements.txt` (`PySide6>=6.6`, `psutil>=5.9`) — как в §26;
  `mcp_bridge.py` — только stdlib (`socket`, `json`, `platform`, `time`, `dataclasses`),
  новых зависимостей нет. `APP_VERSION` = 1.0 не менялась, лицензия — `No license`.
* **Мост: что выяснено (18.12.2026, Max 2024 / 26.1 ENU).** Внутри Max — обычный TCP-сервер
  `127.0.0.1:8765` (в `maxmcp/config.py`: `port_scan 10`, `timeout_s 120`), протокол —
  построчный JSON: запрос `{"id","method","params","lang"}` + `\n`, ответ `{"id","ok","result"}`
  или `{"id","ok":false,"error":{"kind","message"}}`; строки на проводе ASCII, не-ASCII — как
  `\u00XX` (байты ANSI) → `from_wire` (mbcs). `bridge_status` отвечает за 12–36 мс
  (`handlerCount 373`, `maxVersion.year 2024`, `languageCode ENU`). `execute_maxscript` →
  `{success,result,resultText,output,message}`; `list_max_classes(keyword,limit)` → классы
  Max (`tyflow` → `tyFlow`, `vray` → 10, `scene` → `VRayScene`, `Scene`, `Scene_State`);
  `does_class_exist`, `list_scene_classes`, `bridge_capabilities` (373 команды).
  **Ограничения MAXScript 2024:** `getAllPluginFiles` нет; `macros.list()` печатает список в
  Listener и возвращает `OK` (программного списка макросов нет) → макросы/скрипты через мост
  не проверить (долг B34); `execute_maxscript` отдаёт только хвост большого вывода.
* **Выбор (A):** свой клиент `deployer\mcp_bridge.py` (stdlib, без Qt) вместо MCP-сервера
  `python -m maxmcp` (лишний процесс, stdio JSON-RPC) и вместо `maxmcp.bridge.MaxBridge`
  (внешний пакет вне проекта, в `.exe` не попадёт).
* **`health_check` (§27 B01).** `CheckContext.bridge` (`BridgeInfo`), `bridge_cache`,
  `bridge_available`, `bridge_label` («мост 3dsmax-mcp: доступен (3ds Max 2024 ENU, объектов: N)»
  / «недоступен (…)»); `build_context(..., bridge=None)` спрашивает мост (`bridge=False` — не
  спрашивать); `class_keywords()` / `_bridge_classes()` / `bridge_check()`: плагин/пакет →
  классы Max по ключам имени, совпадение только по **началу** класса (`vray2024.dlt` →
  `VRayMtl`), общие слова (`scene`, `material`, `mesh`, …) отброшены (иначе `Scene Converter`
  «загружен» из-за класса `Scene`); не нашли/мост недоступен → прежняя логика лога; при
  доступном мосте и отсутствии имени в логе — «не видно» с пометкой про мост. `format_report` —
  строка моста; статусы/сводка/фильтры/сортировка не менялись.
* **`scene_analysis` (§27 B01).** `build_open_scene_probe()` — MAXScript-зонд открытой сцены
  (тот же формат `SDM_*`, **без `loadMaxFile`**), `probe_open_scene_via_bridge()`,
  `analyze_open_scene_via_bridge()`, `analyze_scene(..., bridge=None)`: если мост отвечает и в Max
  открыта **эта же** сцена (сравнение нормализованных путей) — результат из Max (источник «мост
  3dsmax-mcp (сцена открыта в 3ds Max)»), иначе — прежний `3dsmaxbatch.exe` (fallback:
  `bridge=False`, нет моста, другая сцена, мост не ответил).
* **`main.pyw`:** строка статуса вкладки «Проверка работоспособности» + `bridge_label`; в
  ожидании анализа сцены — подсказка про мост. 6 вкладок, кнопки, журнал, скан/удаление — без
  изменений. `deployer\__init__.py` — описание `mcp_bridge`.
* **B33 — живьём в Max 2024 (A01).** Тестовый `b33probe27.py` (в `test\`, удалён) →
  `install_file` с целью «пользовательская `scripts`» (`%LOCALAPPDATA%\Autodesk\3dsMax\2024 -
  64bit\ENU\scripts`; в `Program Files\Autodesk\3ds Max 2024\scripts` без UAC — `PermissionError`;
  в программе с правами администратора путь тот же `target.scripts`): получились
  `scripts\b33probe27.py` и `usermacros\b33probe27_py.mcr` (`macroScript b33probe27_py`,
  category `AutoDeploy`, `python.ExecuteFile "<абсолютный путь>"`). Через мост: `fileIn` .mcr →
  `FILEIN_OK` (UTF-8 с кириллицей в tooltip читается), `macros.run "AutoDeploy" "b33probe27_py"`
  → `RUN_OK`, Python записал маркер `b33_probe27_marker.txt` («python.ExecuteFile OK») и напечатал
  «B33 PROBE: python.ExecuteFile works». Отдельно: `python.ExecuteFile` по пути с кириллицей и
  пробелами (`%TEMP%\B33 Проверка 27\проверка кириллицы 27.py`) — выполнился, маркер UTF-8;
  в Listener кириллица печатается `?` (кодировка Listener, на запуск не влияет).
  `uninstall_record` снял оба файла. **Вывод: `python.ExecuteFile` в Max 2024 работает, макрос
  находится и запускается; правок в `PyInstallerFile` не потребовалось.**
* **Проверено:** `test\_check27.py` — **82/82** (FakeBridge/мёртвый порт, протокол и ошибки,
  `health_check` с мостом и без, `scene_analysis` через мост и fallback, `.py/.ms`
  install/uninstall, живой мост, UI offscreen: 6 вкладок, «загружен» через мост, анализ сцены,
  журнал); реальные 17 пакетов с живым мостом — CivilView распознан («CivilView_Pipe»),
  «Scene Converter» — нет. Временные файлы и тестовые скрипты удалены.

## 5.29. §29 (18.12.2026) — B34 (макросы/скрипты через мост), мост в лаунчере, подсказки, колонки, CI

### B34 — как узнать у запущенного Max список макросов/скриптов

Живьём (Max 2024 / 26.1 ENU, мост `3dsmax-mcp`, 373 команды) проверено:

* `macroScripts` — MAXScript-интерфейса с таким именем в Max 2024 **нет** (`unknown property`),
  `macros.getNum()` не работает; у `macros` только `new/load/run/list/edit`;
* команды моста с `macro`/`script` в имени — только `execute_maxscript` (`bridge_commands`);
* `execute_maxscript("macros.list()")` → `output` (мост отдаёт `print`/`format`-вывод):
  строки вида `26000 "tyFlow" "tyFlow" "tyFlow" "C:\…\usermacros\tyFlow-tyFlow.mcr" "(null)" 0`
  (id, имя макроса, категория, …, файл-источник, …); вывод больше ~32 КБ мост обрезает
  (`...(truncated)` + недописанная последняя строка);
* `getDir` в Max 2024 принимает один аргумент (`getDir #userScripts`), папка моста —
  `%LOCALAPPDATA%\Autodesk\3dsMax\<год> - 64bit\<локаль>\scripts\3dsmax-mcp\mcp_*.ms`.

Варианты (не ограничиваясь списком):

| № | Вариант | Плюсы | Минусы | Итог |
|---|---|---|---|---|
| A | `macros.list()` через `execute_maxscript`, разбор `output` | работает в Max 2024 без правок моста; даёт имя, категорию и файл-источник | вывод обрезается мостом ~32 КБ; парсер зависит от формата строки | **выбран** |
| B | MAXScript-интерфейс `macroScripts`/`macros.getNum()` | был бы точным списком | в Max 2024 не существует (`unknown property`) — неприменимо | отклонён (проверено живьём) |
| C | Скан папок `usermacros`/`macroScripts` на диске (как `inventory`) | файлы всегда под рукой, без моста | это «файлы на месте», а не «виден в Max»; уже есть в проверке | отклонён (не решает задачу) |
| D | Свой MAXScript-зонд, читающий Listener через `windows`/UIA | полный список | хрупко, лезет в чужое окно, ломается от локали/версии | отклонён |
| E | Новая команда моста `list_macros` (правка внешнего пакета vino3dx) | чистый API | вне нашего кода: чужой репозиторий, ждать обновления | отложен (B35) |
| F | Только `fileIn`/`macros.run` по кандидатам | точно «виден» | выполняет чужой код в сцене пользователя — недопустимо | отклонён |

**Реализация (A, минимальная):** `deployer\mcp_bridge.py` — `MACRO_LIST_CODE = "macros.list()"`,
`parse_macros(text)` → `MacroList(items, truncated, error)` (`MacroInfo`: имя, категория, путь,
id; обрезанные строки и `...(truncated)` отбрасываются, список помечается `truncated`),
`list_macros(host, port, timeout)`; `MacroList.find(paths, names)` — сначала точное совпадение
пути файла-источника, потом имени. `deployer\health_check.py` — `MACRO_KINDS = (macro,
macroscripts, usermacros, script, scripts, mzp)`, `bridge_macro_check(item, context)` в
`check_item` после `bridge_check`: найден → `STATUS_LOADED` «макрос виден в 3ds Max: «Имя»
(категория …) (мост 3dsmax-mcp)»; не нашли / мост недоступен / список пуст → `None` (прежняя
логика: лог / «нужна визуальная проверка»). Имена для поиска: имя компонента, имя и основа
каждого пути, для `.py` — ещё `<основа>_py` (в Max у Python-скрипта обёртка-макрос, §25/B27).
Список макросов кэшируется в `CheckContext.bridge_cache["__macros__"]` (один запрос на проверку).
**Остаток (B35):** обрезка ~32 КБ — «не нашли» в обрезанном списке не считается доказательством
отсутствия (статус не меняется), полный список — только если мост отдаст его сам.

### Остальные решения §29

* **Мост в лаунчере.** Лаунчер — только stdlib + tkinter, поэтому свой мини-клиент:
  `probe_bridge` (одна строка JSON `bridge_status`, таймаут 1.5 с, не бросает), `BridgeState.label`
  (доступен / установлен, но Max не отвечает / не установлен), `bridge_installed()` (папка
  `3dsmax-mcp` с `mcp_*.ms` в `scripts` профиля пользователя), `max_running()` (`tasklist
  /FI "IMAGENAME eq 3dsmax.exe"`, запасной путь — `psutil`, если есть). Команда установки —
  официальный установщик vino3dx: `powershell -NoProfile -ExecutionPolicy Bypass -Command
  "[Console]::OutputEncoding = [Text.Encoding]::UTF8; irm <install.ps1> | iex"` — без `--client`/`--yes`
  (установщик сам находит Max и программы: работает на любом ПК). Перед установкой: `max_running()`
  → предупреждение «Закройте 3ds Max», без запуска; подтверждение показывает команду; вывод
  установки идёт в журнал окна и `launcher.log`; после — «перезапустите 3ds Max». Альтернативы:
  `python scripts/install.py --client cline --yes` (отклонён — привязка к клиенту), свой установщик
  (отклонён — дублирование чужого). Реальная установка в задаче не запускалась.
* **Подсказки.** Программа: тексты через `setToolTip` + `TAB_TOOLTIPS`, галочка «Показывать
  подсказки» слева от «О программе»/«Справка», выключение — `TooltipFilter` на `QApplication`
  (съедает `QEvent.ToolTip`; тексты и вёрстка не меняются). Альтернатива — пересобирать тексты и
  чистить tooltip у всех виджетов/строк таблиц (отклонена: строки таблиц теряют подсказки до
  следующего обновления). Лаунчер: свой `WidgetTooltip` (задержка 450 мс, `<Enter>/<Leave>`).
  Настройка — `deployer\ui_settings.py` → `<каталог данных>\ui_settings.json` (ключ `tooltips`),
  лаунчер читает/пишет тот же файл сам (без пакета `deployer\`, чтобы работать в `.exe`).
* **Колонки.** `configure_table_columns` + `ColumnKeeper`: `QHeaderView.Interactive` +
  `stretchLastSection(True)` + `setMinimumSectionSize(40)`, ширины по умолчанию — `DEFAULT_COLUMN_WIDTHS`,
  сохранение — `ui_settings.set_column_widths` через `QTimer` 400 мс после `sectionResized` и при
  закрытии окна; лаунчер — ширины `Treeview` (`launcher_packages`) после `<ButtonRelease-1>`/закрытия.
  Прокрутка по пикселям и `QSizePolicy.Expanding` (§20) не менялись.
* **CI.** `.github\workflows\ci.yml`: `syntax` (ubuntu, `ast.parse` всех `.py`/`.pyw` без
  `old/`, `test/`, `OUT/`, `build/`, `dist/`, `screenshots/`) и `imports` (windows-latest — `winreg`
  в `environment_scan`/`max_detect`, поэтому Windows; `shell: bash` для heredoc). Без тестов
  (`test\` не в git), без сборки, без `pip`, без секретов. Проверено локально: YAML разбирается,
  оба встроенных питон-шага компилируются (тест §29).

**Проверено:** `test\_check29.py` — **130/130** (см. `project-map.md` §10 п. 16); живой мост Max
2024: `list_macros()` вернул список макросов (в т.ч. из `usermacros`); временные файлы удалены.

## §5.30. §30+§28 — шапка/меню/подсказки/лаунчер → скриншоты, `.exe`, релиз `v1.0`

* **Меню.** `QMenuBar` («Справка») — убран: `QMainWindow.menuBar()` больше не вызывается; `F1` —
  `QAction("Справка")` с `QKeySequence("F1")` на окне (`self.addAction`), без полосы меню.
* **Шапка — две строки.** `header` (QWidget + QHBoxLayout: `addStretch` + `chk_tooltips` +
  `btn_about` + `btn_help`) добавлен в `root_layout` ДО `main_splitter`; у `tabs` больше нет
  corner-виджета (`setCornerWidget` не используется) → полоса 6 вкладок занимает всю ширину.
  Проверено offscreen (1000×700 и 900×620: `tabRect(5).right()+1 <= tabBar.width()`) и глазами
  по скриншотам (1242×992 и лаунчер).
* **Подсказки (правило §30).** Tooltip ставится, только если добавляет информацию (что делает /
  зачем / ограничение); повторы надписи кнопки убраны. Убраны: `btn_about`, `btn_help`, `footer`,
  `drop`, `list`, `btn_deploy`, `prog`, `btn_clear_report`, `report_table`, `installed_table`,
  `env_summary`, `env_table`, `scene_summary`, `scene_path_edit`, `btn_scene_browse`, `scene_table`,
  `health_status`, `health_table`, `health_summary`, `btn_health_all`, `btn_health_none`,
  `btn_health_refresh`, `system_summary`, `estimate_verdict`, `estimate_table`,
  `scene_estimate_view`, `estimate_disclaimer` (итого 27 виджетов). Переписаны/добавлены:
  `chk_max` — «Не даёт установить/удалить, пока открыт 3ds Max (файлы могут быть заняты)»;
  `chk_compat` — «Предупреждать, если скрипт заявлен под другую версию (не блокирует установку)»;
  `btn_dropmax` — «Скопировать файлы в папку и открыть её — перетащите в окно Max вручную»;
  вкладка 6 (`TAB_TOOLTIPS[5]`) — «…оценка по справочнику, не гарантия»; сортировки — «Сортировка:
  …»; `health_search` — «Поиск по имени и пути» (добавлен); `log_view` — про сплиттер; `chk_tooltips`
  — «Вкл/выкл подсказки…; настройка сохраняется». Оставлены содержательные: `ver`, `btn_scan`,
  `installed_summary`, `btn_refresh_table`, `btn_delete_selected`, `env_version`, `env_search`,
  `env_kind`, `btn_env_refresh`, `btn_env_export`, `chk_scene_compare`, `btn_scene_analyze`,
  `health_version`, `health_origin`, `health_kind`, `btn_health_check`, `estimate_version`,
  `btn_estimate_refresh`, `btn_estimate_run`, `btn_scene_estimate`, `max_status`. В лаунчере
  убраны tooltip’ы `b_about`, `b_help`, `bridge_label`, `info_label`, `python_label`, `run_hint`,
  `status_label`; «Установить мост» — «Необязательно. Ставит 3dsmax-mcp (vino3dx): точная проверка
  и анализ открытой сцены. Перед установкой закройте 3ds Max.». Выключатель (галочка →
  `TooltipFilter` / `TOOLTIP_STATE`) и сохранение в `ui_settings.json` не менялись.
* **Лаунчер — мост.** `BridgeState.label` коротко: «Мост 3dsmax-mcp: доступен (3ds Max 2024 ENU,
  объектов: 0)» / «Мост 3dsmax-mcp: установлен · 3ds Max не запущен» / «Мост 3dsmax-mcp: не
  установлен». Новое `BridgeState.hint`: «необязателен · точнее проверяет, загружены ли
  плагины/скрипты в Max · анализирует открытую сцену» / «запустите 3ds Max — тогда мост заработает» /
  «необязателен · «Установить мост» — для точной проверки и анализа сцены в запущенном Max». В окне —
  `bridge_hint` (Segoe UI 8, `#777`) под `bridge_label`; `refresh_bridge` обновляет обе строки и цвет.
  Справка лаунчера обновлена (три состояния + пояснение).
* **Скриншоты (§28).** Временный драйвер `test\_shot30.py` (удалён) — те же приёмы, что §26: подмена
  `IsUserAnAdmin`→1, лок экземпляра, `3DSM_DATA_DIR` → `C:\TestMax\AppData\Local\AutoDeploy`,
  `MaxDetector.get_versions` (2024/2022), `inventory.scan_installed`, `environment_scan.scan_environment`,
  `system_estimate.collect_system`, `health_check.build_context`/`check_item` (мост доступен),
  `registry.json`; лаунчер — копия в `C:\TestMax\Launcher` (свои `requirements.txt`, `app_meta.py`,
  иконка), `probe_bridge` → доступен. Захват — `tools\tools\screenshot_window.capture_window`
  (PrintWindow) по `winId`/`wm_frame`. Каждый кадр просмотрен: реальных путей нет (`C:\TestMax\…`),
  `C:\TestMax` и временные данные удалены. На 06 выбран 3ds Max 2024 (установленная).
* **Сборка/релиз (§28).** `py -3 build_exe.py --no-pause` (PyInstaller 6.22.3) →
  `OUT\3Ds_Max_Script_Manager.exe` 48 629 205 Б (SHA-256 `c00aa684…1581eb`), `OUT\3DSM_Launcher.exe`
  13 186 478 Б (SHA-256 `7a92fc2a…56ac24`). В `OUT\build.log` — `system_requirements.json`, `icon.ico`;
  `CArchiveReader`: `system_requirements.json` в корне архива, в PYZ — `app_meta`, `deployer`,
  `deployer.installers`, `PySide6`; `3DSM_Launcher.exe --version` → rc 0 («3ds Max Script Manager 1.0
  (3DSM)»), `--check` → rc 0 (Python 3.15.2, PySide6 6.12.1, psutil 7.2.2, «всё на месте»).
  `build\`, `__pycache__` удалены. Релиз `v1.0`: `gh release upload … --clobber`, `gh release view
  v1.0 --json` — 2 ассета, не draft, digest = локальный SHA-256; `.exe` в git не идут.

## §5.31. §31 — B35 (полный список макросов через мост), B36 (CI на GitHub)

### B35 — аудит: почему `macros.list()` обрезается и как получить полный список

Факты (18.12.2026, Max 2024 / 26.1 ENU, мост `3dsmax-mcp` 373 команды, Windows 10):
`macros.list()` не возвращает данные (результат — `OkClass`), а печатает таблицу в Listener
(`<id> "<name>" "<category>" "<internal>" "<file>" "<tooltip>" <flag>`); у структуры `macros`
только `new/load/run/list/edit` — параметров фильтра/пагинации у `list` нет. В Max-side моста
(`mcp_system.ms`, `mcpH_execute_maxscript`) вывод снимается через `openLog <tmp> mode:"w"
outputOnly:true`, затем **жёстко режется**: `if outText.count > 32768 do outText = (substring
outText 1 32768) + "\n...(truncated)"`. Реальный вывод `macros.list()` на этой машине — 296 214
байт / 1946 макросов (1924 уникальных имени); в `output` доходит ~221 строка.

| Вариант | Итог |
|---|---|
| A. `execute_maxscript` с `macros.list()` (как §29) | упирается в лимит 32768 симв. — только часть списка, `truncated=True` |
| B. Параметры/пагинация `macros.list()` | не существуют (`macros.list()` без аргументов; категория/фильтр не принимаются) |
| C. `execute_python` (pymxs) / `list_max_classes` / `does_class_exist` | про Python-хост и классы плагинов; список макросов не отдают |
| D. **Дамп в файл** (`openLog` + `macros.list()` + `flushLog`/`closeLog`), чтение файла локально | **выбран**: файл на этой же машине (мост localhost), лимит моста не участвует; `macros.list()` пишет целиком |
| E. Чтение Listener (.NET/Win32 `RichEdit`) | хрупко: зависит от UI/локали/версии — отклонено |
| F. Скан папок `usermacros`/`scripts` | не «виден в Max» (файл может лежать, но не быть загружен) — только эвристика |
| G. `read_text_file` моста (`maxChars` 200000) как транспорт | не нужен (локальный файл), но подтверждает: мост умеет отдавать файлы ≥200 КБ |

Реализация (`deployer\mcp_bridge.py`): `MACRO_DUMP_NAME = "sdm_macros_dump.txt"`,
`MACRO_DUMP_CODE` (MAXScript: `(getDir #temp) + "\…"`, `deleteFile`, `openLog … outputOnly:true`,
`macros.list()`, `flushLog`, `closeLog`, `doesFileExist`, вернуть путь), `_dump_path_from_result`,
`_read_dump` (UTF-8 → ANSI → replace; файл удаляется), `_list_macros_via_dump`;
`list_macros` = сначала дамп (`truncated=False`), при неудаче — прежний путь `MACRO_LIST_CODE` по
`output` (`truncated=True`); `BridgeUnavailable`/`BridgeError` — как раньше. `health_check`
(`bridge_macro_check`) и проверка плагинов не менялись. Живой Max 2024: `list_macros()` → 1946
макросов, 1924 имени, `truncated=False`, файл-дамп удалён; старый путь — 221 строка,
`truncated=True`.

### B36 — CI на GitHub Actions

`gh run list` после §30+§28: оба прогона `CI` — `conclusion=failure` (50239261754 — e9f67ed,
50239764182 — f039b02). По шагам (`gh run view --json jobs`): `syntax` (ubuntu) — `success`;
`imports` (windows-latest) — `failure` на шаге «Импорт app_meta и модулей deployer». Лог:
`UnicodeEncodeError: 'charmap' codec can't encode characters…` на строке
`print(f"Импортировано модулей: …")` — stdout windows-раннера в cp1252, кириллица в `print()`
падала **всегда** (даже если все модули импортировались). Импорт ядра сам по себе проходит
(локально под Python 3.14 без сторонних пакетов: 16/16). Фикс `ci.yml`: `env: PYTHONIOENCODING:
utf-8` на уровне workflow + `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` в обоих
питон-шагах. Эмуляция шага под `PYTHONIOENCODING=cp1252` (test `_check31.py`): с фиксом — rc 0
(«Импортировано модулей: 16 из 16»), без `reconfigure` — `UnicodeEncodeError` (причина
подтверждена). Прогон после push §31: **run 50242446138** (коммит `2d2ab18`) — `success`, оба
задания зелёные (`Синтаксис (ast)`, `Импорт ядра (без Qt)`; шаг «Импорт app_meta и модулей deployer» —
success). B36 закрыта.

**Проверено:** `test\_check31.py` (удалён) — **35/35** (см. `project-map.md` §10 п. 18);
временные файлы удалены; `APP_VERSION` 1.0 не менялась.

## §5.32. §32 — анализ сцены (MaxFind/мост, без `3dsmaxbatch`), плашка, «Удаление», памятка

### Факты (только чтение, 18.12.2026)

* `3dsmaxbatch.exe` не работает без лицензии (Max 2014/2022 — `License Error /
  LICENSE_NOT_CHECKED_OUT`) — решением Заказчика **убран**.
* `C:\Program Files\Autodesk\3ds Max 2024\MaxFind.exe` — «External MAX File Finder», 26.1.0.2270,
  Autodesk; оконная утилита (`CreateDialogParamW`, `LISTBOX`, строк CLI и файла результата нет) →
  для автоматики не годится, годится как «открыть сцену в MaxFind» по кнопке.
* В `.max` (OLE-контейнер, `test\_сцена на тест\64995_16 cm Blister.max`, 2.35 МБ) есть блок
  File Summary Info: «Used Plug-Ins» — **44** имени DLL (36 есть в `plugins`/`stdplugs` Max 2024;
  8 нет: V-Ray ×6 — `vrender2024.dlr`, `vraycolor2024.dlt`, `vrayblendmtl2024.dlt`,
  `vrayphysicalcamera2024.dlo`, `vray_rtmax2024.dlr`, `vraydirt2024.dlt`; `mrmaterialattribs.gup`
  (mental ray, убран из Max 2018+); `quad chamfer.dlm`), и сводка `Total: 31` (узлов).

### Варианты закрытого анализа

| Вариант | Итог |
|---|---|
| A. Запускать `MaxFind.exe` | окно-диалог без командной строки — не автоматизируется |
| B. `3dsmaxbatch.exe` | запрещён Заказчиком (лицензия) |
| C. **Логика MaxFind офлайн**: `MaxFind.exe` как признак + чтение из `.max` «Used Plug-Ins» и сверка с папками Max | **выбран**: 0.1 с, Max не запускается, совпало с ручной проверкой (36/44 в Max 2024) |
| D. Полный разбор OLE (CFB + `DllDirectory`/`ClassDirectory3`) | тяжело и хрупко; те же имена DLL, что в «Used Plug-Ins» |

### Реализация

* `deployer\scene_analysis.py`: `MAXFIND_EXE_NAME`, `MAXFIND_NOT_FOUND_MESSAGE`, `find_maxfind`,
  `MaxFileScan`, `scan_max_file` (ASCII + UTF-16LE строки, `_PLUGIN_NAME_RE`, `_STAT_RE`),
  `installed_plugin_files` (рекурсивно до 3 уровней), `match_required` (+ вердикт `present`),
  `_decide_verdict` (общий для `match_missing`/`match_required`), `analyze_open_scene`,
  `bridge_scene_decision`, `same_scene_path`/`_norm_scene_path` (регистр, слэши, кириллица,
  `\\?\`, `realpath` только для абсолютных путей, сравнение по имени/хвосту), статусы
  `no_maxfind`/`bridge_unavailable`/`no_open_scene`; `3dsmaxbatch`-путь удалён (`BATCH_EXE_NAME`,
  `run_probe`, `batch_command`, `_kill_process_tree`, `RunOutcome`, `_license_note`, `no_batch`/
  `timeout`). Зонд моста дополнен `pluginManager.plugins()/classes()` (`SDM_PLUGIN_COUNT`/
  `SDM_CLASS_COUNT`, try/catch — методы MAXScript на живом Max не проверялись, мост был недоступен).
* `deployer\installers.py`: `where_to_find` (памятка по типу), `macro_category`,
  `build_notification_script`/`write_notification` (блок `( … )`, `local` внутри — ошибка
  `no local declarations at top level: installedFiles` исправлена), `is_broken_notification`/
  `remove_broken_notifications` (сломанные плашки из `Startup` удаляются при установке).
* `deployer\inventory.py`: `InstalledRow`, `installed_rows`, `filter_installed` (поиск/версия/
  своё-чужое/тип), `sort_installed` (имя/тип/версия/дата/источник), `installed_versions`/`kinds`.
* `main.pyw`: кнопка «🧿 Открытая сцена (мост)», `ask_other_scene` (диалог «сцена не та»:
  анализировать открытую / открыть в Max / открыть в MaxFind / офлайн / отмена), `_open_in_maxfind`,
  `_open_scene_in_max`, `SceneAnalysisWorker(open_scene=True)`, фильтры/сортировка «Удаления»,
  подсказка-памятка у строки «Отчёта установки» и строка «🧭 … где искать в Max» в журнале,
  обновлённая справка; `ORIGIN_*_LABEL` переехали в ядро.

**Проверено:** `test\_check32.py` (удалён) — **138/138** (см. `project-map.md` §10 п. 19);
CI-импорт 16/16; временные файлы и тест удалены; `APP_VERSION` 1.0 не менялась.

## §5.33. §33 — единая панель фильтров и сортировка по заголовку, drag-and-drop под администратором

* `ui_widgets.py` (корень, Qt): `FilterBar` (одна строка `[🔎 Поиск] [фильтры] [Сортировка ↑/↓]`,
  сигналы `changed`/`sortChanged`, `set_sort_key`/`set_descending`/`sort_choice`,
  комбобоксы сжимаются `AdjustToMinimumContentsLengthWithIcon`), `HeaderSort` (клик по
  заголовку: asc → повторный desc, стрелки `▲`/`▼`, `clear()`/`activate()`/`sort_choice`),
  `report_row`/`filter_report_rows`/`sort_report_rows`/`report_kinds`/`report_status_key` —
  строки «Отчёта установки».
* `deployer\table_sort.py` (новый): `natural_key`/`text_key`/`date_key`/`version_key` — числа,
  даты и версии сравниваются по смыслу, не строкой.
* Ядро: `reverse` у `inventory.sort_installed`, `environment_scan.sort_components` (+ ключ
  `SORT_MAXVERSION`), `health_check.sort_items`; `scene_analysis.filter_plugins`/`sort_plugins`/
  `plugin_verdicts`/`plugin_categories`/`plugin_category`; `system_estimate.filter_details`/
  `sort_details`/`detail_levels`; `ui_settings.table_sort`/`set_table_sort` (`sort` в
  `ui_settings.json`).
* `deployer\dragdrop.py` (новый): `enable_drag_and_drop` (`ChangeWindowMessageFilterEx` для
  `WM_DROPFILES`/`WM_COPYDATA`/`0x0049`, `RevokeDragDrop`, `DragAcceptFiles`), `read_dropped_files`
  (`DragQueryFileW`/`DragFinish`), `message_from_native`/`handle_native_message`, класс `WinApi`
  (ctypes, подменяется в тестах).
* `main.pyw`: 6 панелей фильтров + `HeaderSort` (все 6 таблиц), `_wire_filter_bar`,
  `_on_filter_changed`, `_on_header_sorted`, `_restore_sort_state`/`_remember_sort_state`,
  `_fill_filter_combo`; «Отчёт установки» хранит строки (`_report_rows`), «Анализ сцены» —
  `_scene_plugins`, «Оценка системы» — `_estimate_details`; `add_files_to_queue`,
  `setup_drag_and_drop` (`QTimer.singleShot(0, …)`), `nativeEvent` → `(True, 0)`/`(False, 0)`
  (без `super()`: PySide6 принимает `message` только как `shiboken6.VoidPtr`).

**Проверено:** `test\_check33.py` (удалён) — **160/160** (см. `project-map.md` §10 п. 20);
CI-эквивалент: AST 32 файла / 0 ошибок, импорт ядра 18/18 без Qt; `APP_VERSION` 1.0 не менялась.
