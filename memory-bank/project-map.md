# Карта проекта

> **Проект:** 3ds Max Script Manager (код `3DSM`), автор **NikiFils**, версия `1.0`.
> **Корень:** `D:\Vibe Coding projects\3D Max\3Ds Max Script Manager`. Дата: 17.12.2026.
> `old\` и `test\` — только чтение. Наборы (`_Starter-kit`, `_exe`, `_github-kit`) и старые
> `memory-bank`, `.vscode` удалены Заказчиком (§3). `.git` — репозиторий.

## 1. Что это за проект

GUI-деплойер скриптов для 3ds Max (Python + PySide6): находит установленные версии Max,
раскладывает скрипты/плагины/архивы по папкам Max, ведёт реестр установленного. §8–§14 —
удаление и техпроверка, `.dlu/.dlt/.flt` и пакеты, совместимость, перетаскивание, один
экземпляр, логи, универсальный детект версий (`max_detect.py`/`max_versions.py`), скан
окружения (`environment_scan.py`), анализ сцены `.max` и проверка работоспособности
(`scene_analysis.py`, `health_check.py`); §13 — оценка системы под версию Max и под сцену
(`system_estimate.py` + справочник `system_requirements.json`, B20, вкладка «🖥 Оценка системы»).

**Разделение «код» / «контент» / «архив»:** §16–§20 — ядро без Qt — пакет `deployer\`
(13 модулей), `main.pyw`, `launcher.pyw` (tkinter), `build_exe.py` + `build.bat`, иконка
`GitHub\icon\icon.ico` (§20), сборщик; подробности и размеры — `project-map_arch.md` («§16», «§18»).
§19+§17 — собраны оба `.exe` в `OUT\`, `README.md`, push в GitHub (`master`), релиз `v1.0`.
§23 (B28 закрыта): плагины `.dlo/.dlr/.dle/.dla/.gup` → `DluInstaller` (манифест →
`ApplicationPlugins`, иначе `plugins`); скриншоты `screenshots\` (7 PNG, вымышленные данные),
набор `_screenshots\` + `.clinerules\screenshots.md`; онлайн-сверка справочника недоступна
(403/429) — «оценка» оставлена.

## 2. Точка входа и запуск

| Что | Значение |
|---|---|
| Название | 3ds Max Script Manager, код `3DSM` (`app_meta.py`) |
| Автор | NikiFils |
| Версия | `1.0` (меняет только Заказчик) |
| Точка входа | `main.pyw` (корень) + пакет `deployer\` (13 модулей без Qt, §16; перечень — §1) |
| Справочник требований | `system_requirements.json`: 2014, 2021–2024 (`документация`), 2015–2020 и 2025–2027 (`оценка` по аналогии, §20); ОС/RAM/CPU/GPU/диск; онлайн-сверка недоступна: 403/429 (§13, §23) |
| Интерпретатор | основной **Python 3.15.2 — `py -3`**; резерв 3.14.6 — `py -3.14` (§5) |
| Команда запуска | **`py -3 main.pyw`** (`PySide6 6.12.1` + `psutil 7.2.2`); `run_as_admin()` — после проверок |
| Зависимости | `requirements.txt`: `PySide6>=6.6`, `psutil>=5.9` (§3); проверяет лаунчер (§18) |
| Лаунчер | `launcher.pyw` (tkinter, §18) → `OUT\3DSM_Launcher.exe`; заголовок «3ds Max Script Manager Launcher» |
| Git | `.git` — репозиторий (коммиты §3–§14, §23); remote `origin` = `https://github.com/NikiFils/3DsMaxScriptManager.git`; ветка `master`; релиз `v1.0` (два `.exe`, §17); `old/`, `test/`, `OUT/`, `build/` в `.gitignore` |
| Сборка, иконка, README | §16–§20: `build_exe.py` + `build.bat` → 2 `.exe` в `OUT\` (`--dry-run` — 2 цели, PyInstaller 6.22.3); иконка `GitHub\icon\icon.ico`; `README.md` (6 вкладок, запуск/сборка) — строки §23 в `project-map_arch.md` |

## 3. Структура папок

```text
Корень (§16–§20, минимум): main.pyw, launcher.pyw, app_meta.py, requirements.txt,
system_requirements.json, build.bat, build_exe.py, README.md (§19+§17); папки: deployer\ (13 модулей),
old\, test\, OUT\ (3Ds_Max_Script_Manager.exe, 3DSM_Launcher.exe, build.log — §19), build\ (временная,
удалена), GitHub\ (только icon\icon.ico — §20), screenshots\ (7 снимков — §23), _screenshots\ (набор
скриншотов — §23), memory-bank\, _exchange\, .clinerules\, templates\, стартовый пакет на изучение\;
дерево до §10 — project-map_arch.md §3; old\ и test\ — только чтение; GitHub\ (иконка) — не наполнять.
```

## 4. Файлы

| Файл | Назначение | Кто меняет |
|---|---|---|
| `main.pyw` | деплойер + окна «О программе»/«Справка»; 6 вкладок (§20), общий журнал в `QSplitter`, футер с автором, фильтры/сортировка/выбор версии; подробности — `project-map_arch.md` §4/§20 | Cline (по задаче) |
| `deployer\system_estimate.py` | §13 (B20): оценка системы без Qt — `collect_system`, `load_requirements`/`available_versions`/`requirements_for`, `estimate_for_max` (ok/tight/low/unknown), `estimate_for_scene` (`heavy_subsystems`), отчёты; справочник — `system_requirements.json` корня (в `.exe` — `_MEIPASS`, §16); подробности — `project-map_arch.md` §4 | Cline (по задаче) |
| `system_requirements.json` | §13/§20: справочник требований Autodesk: 2014, 2021–2024 (`документация`), 2015–2020 и 2025–2027 (`оценка`, `estimated_note`); онлайн-сверка не выполнена; подробности — `project-map_arch.md` §4 | Cline (по задаче) |
| `deployer\` (пакет, §16) | ядро без Qt — 13 модулей (перечень — §1) + `__init__.py`; §20: `environment_scan` — `max_version`/`filter_components`/`sort_components`, `health_check` — `origin_label`/`path_label`/`filter_items`/`sort_items`; §23 (B28): `DluInstaller.EXTENSIONS` = `.dlu/.dlt/.flt/.dlo/.dlr/.dle/.dla/.gup`, `compat.PLUGIN_EXTS` и `inventory.FIND_NAME_EXTS` дополнены; подробности — `project-map_arch.md` §4 | Cline (по задаче) |
| `build_exe.py` (§16) | сборщик (адаптация кита `_exe\`): `main.pyw` → `OUT\3Ds_Max_Script_Manager.exe` (`--windowed`, hidden-import `PySide6`/`psutil`, `--add-data system_requirements.json;.`, иконка только `GitHub\icon\icon.ico` — §20, `icon_path`/`find_icon`), `launcher.pyw` → `OUT\3DSM_Launcher.exe` (нет файла — «launcher.pyw не найден, пропуск»); `--dry-run`, `--only`, `--onedir`, `--clean-all`, лог `OUT\build.log`, повтор `0xC0000142`, pip не вызывает | Cline (по задаче) |
| `build.bat` (§16) | двойной клик → `py -3 build_exe.py` (аргументы пробрасываются; ASCII-only) | Cline (по задаче) |
| `launcher.pyw` (§18) | лаунчер tkinter (только stdlib): Python >= 3.15, пакеты из `requirements.txt` («Проверить снова» / «Установить недостающее» / «Запустить»), «О программе»/«Справка» (F1), CLI `--check/--install/--version/--help`, лог `logs\launcher.log`; §19 — пакеты опрашиваются в найденном Python (`collect_for_python`); подробности — `project-map_arch.md` §4 | Cline (по задаче) |
| `README.md` (§19+§17) | описание, 6 вкладок, установка/запуск (`py -3 main.pyw`, `3DSM_Launcher.exe`), сборка (`build.bat`/`build_exe.py` → `OUT\`), структура, «© 2026 NikiFils. All rights reserved.» | Cline (по задаче) |
| `GitHub\icon\icon.ico` (§20) | PNG→ICO (§18, Pillow) из `GitHub\icon\*.png`; единственное место иконки — оба `.exe` и окно лаунчера; в корне `icon.ico` нет; в git через исключение `.gitignore` | Cline (по задаче) |
| `_screenshots\`, `screenshots\` (§23) | набор скриншотов окон (Win32 `PrintWindow`, `ctypes` + Pillow; копия из `стартовый пакет`), правила `.clinerules\screenshots.md`; 7 снимков: главное окно, «Удаление», «Окружение Max», «Оценка системы», «О программе», «Справка», лаунчер (данные вымышленные) | Cline (по задаче) |
| `app_meta.py` | `APP_NAME`/`APP_TITLE`/`APP_AUTHOR`/`APP_VERSION` (`"1.0"`) — 4 строки, 103 Б | только Заказчик (версию Cline не меняет) |
| `requirements.txt` | зависимости: `PySide6>=6.6`, `psutil>=5.9` (§3) | Cline |
| `.clinerules\workflow.md` | правила Cline (+ раздел «Архив `old\` — только чтение») | Cline |
| `templates\` | 5 образцов (`app_meta`, `about`, `help`, `cli_output` + README) | не правятся |
| `.gitignore` | секреты, артефакты сборки, логи, `__pycache__/`, `old/`, `test/`, `GitHub/*` + `!GitHub/icon/icon.ico` (§20), `стартовый пакет на изучение/`, `.vscode/`, `*.pyc`/`*.pyo`, `*.spec` (§15–§16) | Cline |
| `memory-bank\*` | память (лимиты: карта 12 КБ, changelog 12 КБ, backlog 8 КБ); `requirements-audit.md` — аудит требований и §5.10 | Cline |
| `_exchange\task.md` | задача от Заказчика (сейчас — задача `§23`) | только Заказчик |
| `_exchange\report.md` | отчёт Cline, перезаписывается каждой задачей | Cline |
| `стартовый пакет на изучение\`, `memory-bank\starter-kit-audit.md` | §15: наборы/образцы (только чтение) и аудит стартового пакета — дословно в `project-map_arch.md` §4 | никто / Cline |

## 5–9. `old\`, контент `test\`, окна, платформа, замечания

Дословно — `project-map_arch.md` §5–9 (перенос §23 — там же).

## 10. Как проверить, что всё работает

1. `py -3 main.pyw` → UAC и окно «3ds Max Script Manager (Администратор)»; в списке — все
   версии Max (2014, 2022, 2024); меню «Справка» → «Справка» (`F1`) и «О программе».
2. `git status --short` — пусто; `git log --oneline` — коммиты §3–§14. SHA-256 4 файлов
   `test\_скрипты на тест\` — как в `project-map_arch.md` §6; `old\` — как в §5.
3. §16/§18: `py -3 -c "from deployer import installers; print([h.name for h in installers.HANDLERS])"`
   — 7 обработчиков; `py -3 -B build_exe.py --dry-run --no-pause` — 2 цели (`3Ds_Max_Script_Manager.exe`
   с `--add-data "<корень>\system_requirements.json;."`, `3DSM_Launcher.exe`) и `--icon "<корень>\icon.ico"`.
4–10. Проверки §8–§20 — в `project-map_arch.md` §10 и там же «§23: перенесено из §10».
11. §23: `py -3 -c "from deployer import installers; print(installers.DLU.EXTENSIONS)"` — 8
   расширений; `screenshots\` — 7 PNG (вымышленные пути `C:\TestMax\...`, не `C:\Users`/`D:\Vibe`);
   `_screenshots\tools\screenshot_window.py --list` — инструмент из набора на месте.
