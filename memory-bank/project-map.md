# Карта проекта

> **Проект:** 3ds Max Script Manager (код `3DSM`), автор **NikiFils**, версия `1.0`.
> **Корень:** `D:\Vibe Coding projects\3D Max\3Ds Max Script Manager`. Дата: 18.12.2026.
> `old\` и `test\` — только чтение. Наборы (`_Starter-kit`, `_exe`, `_github-kit`) и старые
> `memory-bank`, `.vscode` удалены Заказчиком (§3). `.git` — репозиторий.

## 1. Что это за проект

GUI-деплойер скриптов для 3ds Max (Python + PySide6): находит версии Max, раскладывает
скрипты/плагины по папкам Max, ведёт реестр; ядро без Qt — `deployer\` (15 модулей, §29:
`ui_settings.py`); 6 вкладок (Установка, Удаление, Окружение Max, Анализ сцены, Проверка
работоспособности, Оценка системы). §29: подсказки (tooltip) с галочкой «Показывать подсказки»,
ширины колонок мышью и сохраняются (`ui_settings.json`), мост `3dsmax-mcp` в лаунчере
(статус + «Установить мост»), B34 (макросы/скрипты через мост), CI (`.github\workflows\ci.yml`).
§23–§27 — дословно в `project-map_arch.md` («§29: перенесено …»).
История §1, §8–§23 — `project-map_arch.md` («§1 История проекта»).

## 2. Точка входа и запуск

| Что | Значение |
|---|---|
| Название | 3ds Max Script Manager, код `3DSM` (`app_meta.py`) |
| Автор | NikiFils |
| Версия | `1.0` (меняет только Заказчик) |
| Точка входа | `main.pyw` (корень) + пакет `deployer\` (15 модулей без Qt, §16/§29; перечень — §1) |
| Справочник требований | `system_requirements.json`: 2014, 2021–2024 (`документация`), 2015–2020 и 2025–2027 (`оценка` по аналогии, §20); ОС/RAM/CPU/GPU/диск; онлайн-сверка недоступна: 403/429 (§13, §23, §25) |
| Интерпретатор | основной **Python 3.15.2 — `py -3`**; резерв 3.14.6 — `py -3.14` (§5) |
| Команда запуска | **`py -3 main.pyw`** (`PySide6 6.12.1` + `psutil 7.2.2`); `run_as_admin()` — после проверок |
| Зависимости | `requirements.txt`: `PySide6>=6.6`, `psutil>=5.9` (§3); проверяет лаунчер (§18) |
| Лаунчер | `launcher.pyw` (tkinter, §18) → `OUT\3DSM_Launcher.exe`; заголовок «3ds Max Script Manager Launcher» |
| Git | `.git` — репозиторий (коммиты §3–§14, §23–§26); remote `origin` = `https://github.com/NikiFils/3DsMaxScriptManager.git`; ветка `master`; релиз `v1.0` (два `.exe`, §17; перезалиты §26); `old/`, `test/`, `OUT/`, `build/` в `.gitignore` |
| Сборка, иконка, README | §16–§20: `build_exe.py` + `build.bat` → 2 `.exe` в `OUT\` (`--dry-run` — 2 цели, PyInstaller 6.22.3); иконка `GitHub\icon\icon.ico`; `README.md` (6 вкладок, запуск/сборка, §29 — CI) — строки §23 в `project-map_arch.md` |
| CI (§29) | `.github\workflows\ci.yml`: `syntax` (ubuntu, `ast.parse` всех `.py`/`.pyw`, без `old/`/`test/`/`OUT/`/`build/`) и `imports` (windows-latest, `app_meta` + модули `deployer\`); без тестов, сборки, pip, секретов; на GitHub Actions не запускался (B36) |
| Настройки интерфейса (§29) | `%LOCALAPPDATA%\AutoDeploy\ui_settings.json` (или `3DSM_DATA_DIR`): `{"tooltips": bool, "columns": {"report"/"installed"/"env"/"scene"/"health"/"estimate"/"launcher_packages": [ширины]}}` |

## 3. Структура папок

Корень: `main.pyw`, `launcher.pyw`, `app_meta.py`, `requirements.txt`, `system_requirements.json`,
`build.bat`, `build_exe.py`, `README.md`; папки: `deployer\` (15 модулей), `old\`, `test\`,
`OUT\` (оба `.exe`, `build.log` — §26), `GitHub\` (`icon\icon.ico`), `screenshots\` (9 снимков — §26),
`tools\` (набор скриншотов), `memory-bank\`, `_exchange\`, `.clinerules\`, `templates\`,
`.github\workflows\ci.yml` (§29 — CI, в git), `стартовый пакет на изучение\` (в т.ч.
`стартовый лаунчер\` — шаблон §26, в git не идёт).
`old\`, `test\` — только чтение; `GitHub\` кроме иконки — не наполнять. Дословно (дерево §23/§24) —
`project-map_arch.md` §3.

## 4. Файлы

| Файл | Назначение | Кто меняет |
|---|---|---|
| `main.pyw` | деплойер + окна «О программе»/«Справка»; 6 вкладок (§20), общий журнал в `QSplitter`, футер с автором, фильтры/сортировка/выбор версии; §24 — кнопки «О программе»/«Справка» сверху справа, `InfoDialog` = две вкладки; §29 — галочка «Показывать подсказки» слева от About/Help, `TooltipFilter` (`QEvent.ToolTip` съедается), `TAB_TOOLTIPS`, `configure_table_columns`/`ColumnKeeper` (6 таблиц, `Interactive` + `stretchLastSection`, ширины в `ui_settings.json`); подробности — `project-map_arch.md` §4/§20 | Cline (по задаче) |
| `deployer\` (пакет, §16) | ядро без Qt — 15 модулей (перечень — §1) + `__init__.py`; §20 — фильтры/сортировка окружения и проверки; §23–§27 — дословно в `project-map_arch.md` («§29: перенесено …»); §29 (B34): `health_check.bridge_macro_check` — макросы/скрипты по `macros.list()` (`MACRO_KINDS`, `.py` → обёртка `<имя>_py`, иначе прежний статус); подробности — `project-map_arch.md` §4 | Cline (по задаче) |
| `deployer\mcp_bridge.py` (§27, §29) | клиент моста `3dsmax-mcp` (без Qt, stdlib): TCP `127.0.0.1:8765`, построчный JSON; `probe`/`call`/`execute_maxscript`/`list_max_classes`/`does_class_exist`/`list_scene_classes`/`bridge_commands`, `BridgeInfo`/`label`, `to_wire`/`from_wire`; §29 (B34): `parse_macros`/`list_macros` (`macros.list()` → `MacroList`/`MacroInfo`, обрезанный хвост → `truncated`), `MACRO_LIST_CODE`/`MACRO_LIST_TIMEOUT`; MCP-сервер не используется | Cline (по задаче) |
| `deployer\ui_settings.py` (§29) | настройки интерфейса без Qt: `settings_path`/`load`/`save`, `tooltips_enabled`/`set_tooltips`, `column_widths`/`set_column_widths`/`normalize_widths`, `TABLE_*`; файл `<каталог данных>\ui_settings.json` (тот же формат читает лаунчер) | Cline (по задаче) |
| прочие файлы (§13–§24) | `deployer\system_estimate.py`, `system_requirements.json`, `tools\`, `screenshots\`, `GitHub\icon\icon.ico`, `.clinerules\workflow.md`, `templates\`, `стартовый пакет на изучение\` — дословно в `project-map_arch.md` («§29: перенесено …») | — |
| `build_exe.py`, `build.bat` (§16) | сборщик → `OUT\` (`--windowed`, `--add-data system_requirements.json;.`, иконка `GitHub\icon\icon.ico`, `--dry-run/--only/--onedir/--clean-all`, лог `OUT\build.log`); строки — `project-map_arch.md` (перенос §27) | Cline (по задаче) |
| `launcher.pyw` (§18, §29) | лаунчер tkinter: Python >= 3.15, `requirements.txt`, «О программе»/«Справка» (F1), CLI `--check/--install/--version/--help`; §29: `BridgeState`/`probe_bridge`/`bridge_installed`/`max_running`/`bridge_install_command` (vino3dx `install.ps1`, без `--client`)/`run_bridge_install`, строка-статус моста + кнопка «Установить мост» (предупреждение «закройте Max», лог, «перезапустите Max»), `WidgetTooltip`/`attach_tooltip` + галочка «Показывать подсказки», ширины колонок `Treeview` (`launcher_packages`); строки §24–§27 — `project-map_arch.md` (перенос §27) | Cline (по задаче) |
| `README.md` (§19+§17, §29) | описание, 6 вкладок, установка/запуск (`py -3 main.pyw`, `3DSM_Launcher.exe`), сборка (`build.bat`/`build_exe.py` → `OUT\`), структура, §29 — раздел «CI» и мост/подсказки/колонки, «© 2026 NikiFils. All rights reserved.» | Cline (по задаче) |
| `app_meta.py` | `APP_NAME`/`APP_TITLE`/`APP_AUTHOR`/`APP_VERSION` (`"1.0"`) — 4 строки, 103 Б | только Заказчик (версию Cline не меняет) |
| `requirements.txt` | зависимости: `PySide6>=6.6`, `psutil>=5.9` (§3) | Cline |
| `.gitignore` | секреты, артефакты сборки, логи, `__pycache__/`, `old/`, `test/`, `GitHub/*` + `!GitHub/icon/icon.ico` (§20), `стартовый пакет на изучение/`, `.vscode/`, `*.pyc`/`*.pyo`, `*.spec` (§15–§16) | Cline |
| `memory-bank\*` | память (лимиты: карта 12 КБ, changelog 12 КБ, backlog 8 КБ); `requirements-audit.md` — аудит требований и §5.10 | Cline |
| `_exchange\task.md` | задача от Заказчика (сейчас — задача `§29`) | только Заказчик |
| `_exchange\report.md` | отчёт Cline, перезаписывается каждой задачей | Cline |

## 5–9. `old\`, контент `test\`, окна, платформа, замечания

Дословно — `project-map_arch.md` §5–9 (перенос §23 — там же).

## 10. Как проверить, что всё работает

1–2. Базовые проверки (§16–§24) — дословно в `project-map_arch.md` («§29: перенесено …»).
3–12. Проверки §16, §18, §23, §24 — дословно в `project-map_arch.md` («§25: перенесено из
   `project-map.md` §10»); проверки §8–§20 — там же, §10 (и «§23: перенесено из §10»).
   13–14 (проверки §25/§26) — там же, «§27: перенесено из `project-map.md` §10».
15. §27 — дословно в `project-map_arch.md` («§29: перенесено …»).
16. §29: `test\_check29.py` (удалён) — **130/130**: `ui_settings`; `parse_macros`/`list_macros`
    (`FakeBridge`); B34 `health_check` (макрос по файлу/по имени, `.py` → `_py`, скрипт без
    совпадения — «визуальная», плагин — по классам, без моста — прежнее); CI YAML + компиляция
    встроенного Python; лаунчер: `BridgeState`, `probe_bridge`, команда vino3dx, `run_bridge_install`
    (безопасная команда), GUI — статус/кнопка/предупреждение о запущенном Max/лог/«перезапустите
    Max»/подсказки/ширины; `main.pyw` offscreen: 6 вкладок, галочка слева от About/Help,
    `TooltipFilter` съедает `QEvent.ToolTip`, 6 таблиц `Interactive` + `stretchLastSection` +
    хранители, сохранение/применение ширин; регресс: `.ms` install/uninstall; живой мост Max
    2024 — `list_macros` отдал список. Подробности — `requirements-audit.md` §5.29.
