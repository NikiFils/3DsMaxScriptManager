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

**Разделение «код» / «контент» / «архив»:** §16–§18 — ядро без Qt — пакет `deployer\`
(13 модулей), `main.pyw`, `launcher.pyw` (tkinter), `build_exe.py` + `build.bat`, `icon.ico`
(§18), сборщик; подробности и размеры — `project-map_arch.md` («§16», «§18»).

## 2. Точка входа и запуск

| Что | Значение |
|---|---|
| Название | 3ds Max Script Manager, код `3DSM` (`app_meta.py`) |
| Автор | NikiFils |
| Версия | `1.0` (меняет только Заказчик) |
| Точка входа | `main.pyw` (корень) + пакет `deployer\` (13 модулей без Qt, §16; перечень — §1) |
| Справочник требований | `system_requirements.json`: 2014, 2021–2024 (ОС/RAM/CPU/GPU/диск), `source` Autodesk, пометка «по документации» — онлайн-сверка не выполнена (§13) |
| Интерпретатор | основной **Python 3.15.2 — `py -3`**; резерв 3.14.6 — `py -3.14` (§5) |
| Команда запуска | **`py -3 main.pyw`** (`PySide6 6.12.1` + `psutil 7.2.2`); `run_as_admin()` — после проверок |
| Зависимости | `requirements.txt`: `PySide6>=6.6`, `psutil>=5.9` (§3); проверяет лаунчер (§18) |
| Лаунчер | `launcher.pyw` (tkinter, §18) → `OUT\3DSM_Launcher.exe`; заголовок «3ds Max Script Manager Launcher» |
| Git | `.git` — репозиторий (коммиты §3–§14); `old/`, `test/` в `.gitignore` |
| Сборка `.exe` | §16–§18: `build_exe.py` + `build.bat` → `OUT\3Ds_Max_Script_Manager.exe` и `OUT\3DSM_Launcher.exe` (из `launcher.pyw`), иконка `icon.ico` (§18); `--dry-run` — 2 цели; PyInstaller 6.22.3; фактическая сборка — §19 |

## 3. Структура папок

```text
Корень (§16–§18, минимум): main.pyw, launcher.pyw, icon.ico, app_meta.py, requirements.txt,
system_requirements.json, build.bat, build_exe.py; папки: deployer\ (13 модулей), old\, test\, OUT\,
GitHub\, screenshots\, memory-bank\, _exchange\, .clinerules\, templates\,
стартовый пакет на изучение\; дерево до §10 — project-map_arch.md §3; old\ и test\ — только
чтение; OUT\ (до сборки §19), GitHub\ (иконка), screenshots\ — не наполнять.
```

## 4. Файлы

| Файл | Назначение | Кто меняет |
|---|---|---|
| `main.pyw` | деплойер + окна «О программе»/«Справка»; §8–§14 — удаление, совместимость, перетаскивание, лок экземпляра, логи, детект версий; 5 вкладок: «📦 Скрипты», «🌍 Окружение Max», «🎬 Анализ сцены», «🩺 Проверка работоспособности», «🖥 Оценка системы» (§13); §16 — импорты `from deployer import ...`, `app_meta` из корня; подробности — `project-map_arch.md` §4 | Cline (по задаче) |
| `deployer\system_estimate.py` | §13 (B20): оценка системы без Qt — `collect_system`, `load_requirements`/`available_versions`/`requirements_for`, `estimate_for_max` (ok/tight/low/unknown), `estimate_for_scene` (`heavy_subsystems`), отчёты; справочник — `system_requirements.json` корня (в `.exe` — `_MEIPASS`, §16); подробности — `project-map_arch.md` §4 | Cline (по задаче) |
| `system_requirements.json` | §13: справочник требований Autodesk (2014, 2021–2024; онлайн-сверка не выполнена); подробности — `project-map_arch.md` §4 | Cline (по задаче) |
| `deployer\` (пакет, §16) | ядро без Qt — 13 модулей (перечень — §1) + `__init__.py`; подробности — `project-map_arch.md` §4 | Cline (по задаче) |
| `build_exe.py` (§16) | сборщик (адаптация кита `_exe\`): `main.pyw` → `OUT\3Ds_Max_Script_Manager.exe` (`--windowed`, hidden-import `PySide6`/`psutil`, `--add-data system_requirements.json;.`, иконка `GitHub\icon\*.ico`), `launcher.pyw` → `OUT\3DSM_Launcher.exe` (нет файла — «launcher.pyw не найден, пропуск»); `--dry-run`, `--only`, `--onedir`, `--clean-all`, лог `OUT\build.log`, повтор `0xC0000142`, pip не вызывает | Cline (по задаче) |
| `build.bat` (§16) | двойной клик → `py -3 build_exe.py` (аргументы пробрасываются; ASCII-only) | Cline (по задаче) |
| `launcher.pyw` (§18) | лаунчер tkinter (только stdlib): Python >= 3.15 (`py -3` → текущий → `python` из PATH), пакеты из `requirements.txt` (`Имя>=версия`, проверка версий), таблица «Пакет/Требуется/Есть/Состояние», «Проверить снова» / «Установить недостающее» (pip только недостающих) / «Запустить» (`.exe` рядом или `main.pyw`), «О программе»/«Справка» (F1, `app_meta.py`), значок `icon.ico`, CLI `--check/--install/--version/--help`, лог `logs\launcher.log` | Cline (по задаче) |
| `icon.ico` (§18) | PNG→ICO (Pillow: 16/32/48/64/128/256) из `GitHub\icon\*.png`; лежит в корне — иконка обоих `.exe` (`build_exe.find_icon`) и значок окна лаунчера; PNG не удалён | Cline (по задаче) |
| `app_meta.py` | `APP_NAME`/`APP_TITLE`/`APP_AUTHOR`/`APP_VERSION` (`"1.0"`) — 4 строки, 103 Б | только Заказчик (версию Cline не меняет) |
| `requirements.txt` | зависимости: `PySide6>=6.6`, `psutil>=5.9` (§3) | Cline |
| `.clinerules\workflow.md` | правила Cline (+ раздел «Архив `old\` — только чтение») | Cline |
| `templates\` | 5 образцов (`app_meta`, `about`, `help`, `cli_output` + README) | не правятся |
| `.gitignore` | секреты, артефакты сборки, логи, `__pycache__/`, `old/`, `test/`, `GitHub/`, `стартовый пакет на изучение/`, `.vscode/`, `*.pyc`/`*.pyo`, `*.spec` (§15–§16) | Cline |
| `memory-bank\*` | память (лимиты: карта 12 КБ, changelog 12 КБ, backlog 8 КБ); `requirements-audit.md` — аудит требований и §5.10 | Cline |
| `_exchange\task.md` | задача от Заказчика (сейчас — задача `§18`) | только Заказчик |
| `_exchange\report.md` | отчёт Cline, перезаписывается каждой задачей | Cline |
| `стартовый пакет на изучение\` | §15: наборы `_exe\`, `_github-kit\`, `_Starter-kit\`, `wrk\`, образцы — только чтение; разбор — `starter-kit-audit.md`, подробности — `project-map_arch.md` §4 | никто (только чтение) |
| `memory-bank\starter-kit-audit.md` | §15: аудит стартового пакета (карта, разбор лаунчеров/сборщиков, 3 варианта + выбор, карта «что откуда брать», факты pyinstaller/gh, риски, план §16–§19) | Cline (по задаче) |

## 5–7. `old\`, контент `test\`, окна «О программе»/«Справка»

Подробности — `project-map_arch.md` §5–§7 (`old\` — 16 файлов, только чтение, B04–B06 —
Заказчик; `test\_скрипты на тест\` — 4 файла, SHA-256; окна «О программе»/«Справка»).

## 8. Целевая платформа

Перенесено в `project-map_arch.md` (§8: версии Max, язык, механизмы, `APP_VERSION = 1.0`).

## 9. Не удалось прочитать / подозрительное

Вынесено в `project-map_arch.md` §9. Актуальное: `README.md` в корне нет, `_exchange\task.md` —
задача `§18` (только чтение), бинарные `.mzp` — только метаданные и хеши, наборы — в
`стартовый пакет на изучение\` (только чтение, в git не идёт). Значение `.env` стартового
пакета не выводилось (`.env` есть, ключ только `REMOTE_PC_MCP_TOKEN`).

## 10. Как проверить, что всё работает

1. `py -3 main.pyw` → UAC и окно «3ds Max Script Manager (Администратор)»; в списке — все
   версии Max (2014, 2022, 2024); меню «Справка» → «Справка» (`F1`) и «О программе».
2. `git status --short` — пусто; `git log --oneline` — коммиты §3–§14. SHA-256 4 файлов
   `test\_скрипты на тест\` — как в `project-map_arch.md` §6; `old\` — как в §5.
3. §16/§18: `py -3 -c "from deployer import installers; print([h.name for h in installers.HANDLERS])"`
   — 7 обработчиков; `py -3 -B build_exe.py --dry-run --no-pause` — 2 цели (`3Ds_Max_Script_Manager.exe`
   с `--add-data "<корень>\system_requirements.json;."`, `3DSM_Launcher.exe`) и `--icon "<корень>\icon.ico"`.
4. §8/§9 — в `project-map_arch.md` (§10 проверки §8 и §9).
5. §14, §10, §11 (логи/ротация, один экземпляр, матрица версий, скан окружения — 28
   компонентов) — проверки в `project-map_arch.md` §10.
6. §12 — проверки в `project-map_arch.md` §10 (анализ сцены и «Проверка работоспособности»).
7. §13, §15 — проверки в `project-map_arch.md` §10 (оценка системы;
   PyInstaller/gh/стартовый пакет).
8. §18: `py -3 -B launcher.pyw --check` — таблица («Python 3.15.2 — есть», `PySide6`, `psutil`) + «ИТОГ: всё на месте»; `py -3 -B build_exe.py --dry-run --no-pause` — 2 цели + `--icon "<корень>\icon.ico"`; `main.pyw` — Python 3.15+ и зависимости до UAC (сообщение советует `3DSM_Launcher.exe`).
