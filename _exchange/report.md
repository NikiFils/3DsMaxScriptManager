# Отчёт §19+§17 — сборка `.exe` в `OUT\` и выкладка на GitHub (B29, B30)

> **Scope Warning:** > 5 файлов: `README.md` (новый), `launcher.pyw` (исправление `--check`),
> память (`backlog.md`, `backlog_arch.md`, `changelog.md`, `changelog_arch.md`,
> `project-map.md`, `project-map_arch.md`, `requirements-audit.md`), `_exchange/report.md`;
> результат сборки — `OUT\3Ds_Max_Script_Manager.exe`, `OUT\3DSM_Launcher.exe`, `OUT\build.log`.
> `APP_VERSION` = 1.0 не менялась; `old\`, `test\` (данные), `screenshots\`, `стартовый пакет
> на изучение\` не трогались; `.exe` в git не попали.

## 0. Pre-flight

Трассировка: `build_exe.py:82–94` (цели, hidden-import, `EXTRA_DATA_FILES`, `ICON_DIR =
GitHub\icon`), `:500–515` (`pyinstaller_args`: `--onefile/--windowed/--icon`), `:518–525`
(`--distpath OUT`, `--workpath build\temp`, `--specpath build\spec`), `:542–553` (лог
`OUT\build.log`), `:644–755` (`main`, итог); `deployer\system_estimate.py:127–140`
(`_requirements_dir()` → `sys._MEIPASS` в `.exe`, иначе корень проекта); `launcher.pyw:52–73`
(`base_dir`/`search_dirs` — в `.exe` папка `.exe`, потом родитель), `:176–182` (`say`: print +
лог), `:1043–1127` (CLI `--check`/`--install`/`--version`/`--help`, окно tkinter);
`.gitignore:10–17` (`*.exe`, `OUT/`, `build/`, `dist/`), `:36–43` (`old/`, `test/`,
`GitHub/icon/icon.ico`, `стартовый пакет на изучение/`); `memory-bank\backlog.md:20–21`
(B29, B30 — очередь); `memory-bank\project-map.md:82` (`README.md` нет); git: ветка `master`,
remote нет, коммит `47f03b0` (§20), `M _exchange/task.md`; `gh` 2.105.0 → `NikiFils`
(keyring); Python 3.15.2, PyInstaller 6.22.3; `OUT\`, `screenshots\` пусты;
`GitHub\icon\icon.ico` на месте.

Конфликты и решения:
1. `.exe` оконные (`--windowed`) → своей консоли нет: `print` в `say()` молча падает, вывод
   `--check`/`--version` идёт в лог `%LOCALAPPDATA%\AutoDeploy\logs\launcher.log`. Проверяю
   CLI лаунчера через лог + код возврата; сборку в `--console` не перевожу.
2. `main.pyw` вызывает `run_as_admin()` на импорте → запуск `3Ds_Max_Script_Manager.exe` даст
   UAC, задача запрещает. Проверяю без запуска: `PyInstaller.archive.readers.CArchiveReader`
   (наличие `system_requirements.json` в архиве), затем распаковка и импорт
   `deployer.system_estimate` с подменённым `sys._MEIPASS` → `load_requirements()`/
   `estimate_for_max()` не «нет данных».
3. `.exe`/`OUT/`/`build/` в `.gitignore` → в коммит не попадут, в релиз — через `gh release`.
4. Ветка: оставляю `master` (как у Заказчика; `main` не создаю — меньше риска).
5. `build\temp`/`build\spec` (в `.gitignore`) после сборки удаляю — это временные файлы
   PyInstaller; `OUT\*.exe` и `OUT\build.log` остаются.

Варианты: ветка — (A) **выбран `master`** / (B) `main`; README — (A) **выбран корень**
`README.md` с описанием/возможностями/запуском/сборкой/структурой/копирайтом без открытой
лицензии / (B) без раздела структуры; `build\` — (A) **выбран** удалить temp/spec после
сборки / (B) оставить как кэш.

## 1. Что изменено

| Файл | Что |
|---|---|
| `OUT\3Ds_Max_Script_Manager.exe` | собран: 48 591 419 Б (PyInstaller 6.22.3 / Python 3.15.2, `--onefile --windowed`, hidden-import `PySide6`, `psutil`, `--add-data system_requirements.json;.`, `--icon GitHub\icon\icon.ico`) |
| `OUT\3DSM_Launcher.exe` | собран: 13 032 048 Б (`--onefile --windowed`, hidden-import `tkinter`, та же иконка) |
| `OUT\build.log` | 16 788 Б — вывод PyInstaller обоих прогонов, «Copying icon to EXE» ×2 |
| `launcher.pyw:38,318–395,928,1010,1023,1082,1130,1155–1161` | исправление §19: `PROBE_PACKAGES_CODE`, `query_python_packages`, `collect_for_python` — пакеты опрашиваются в найденном Python (`py -3`); вызовы `collect(...)` заменены; при ошибке — откат на `collect()` |
| `README.md` (новый, 7 377 Б) | описание, 6 вкладок, запуск (`py -3 main.pyw`, `3DSM_Launcher.exe`), сборка (`build.bat`/`build_exe.py` → `OUT\`), структура, «© 2026 NikiFils. All rights reserved.» |
| `memory-bank\*` | `backlog.md` (B29/B30 закрыты → `backlog_arch.md`), `changelog.md` (§19+§17 сверху, §18 дословно → `changelog_arch.md`), `project-map.md` (+архив, 12 149 Б), `requirements-audit.md` §5.20 |

## 2. Почему так

Лаунчер проверял зависимости **своим** встроенным интерпретатором PyInstaller (без site-packages
пользователя) → `3DSM_Launcher.exe --check` ложно писал «нет» для PySide6/psutil и возвращал
код 1 — исправлено минимально: пакеты опрашиваются в найденном `py -3` пробным запуском, без
него — прежнее поведение. Приложение не запускалось (UAC запрещён задачей) — доказательство:
файл в архиве (sha256 = исходник), модули в PYZ, имитация `_MEIPASS` с импортом
`deployer.system_estimate` → 14 версий, оценка 2024 «потянет», иконка-ресурс у обоих `.exe`.
Ветка `master` (как у Заказчика), `.exe` — только в релизе. `APP_VERSION` не менялась.

## 3. Как проверено

* `test\_verify19.py` (временный, удалён) — **26/26**: размеры/наличие `.exe` и `build.log`;
  `CArchiveReader`: `system_requirements.json` в архиве, SHA-256 совпадает (`3b889f748493d129`),
  `deployer.system_estimate`/`app_meta`/`PySide6` в PYZ; имитация `_MEIPASS` — 14 версий
  (2015–2027), `estimate_for_max('2024')` → `ok`; `ExtractIconExW` — иконка-ресурс у обоих;
  `--version`/`--check`/`--help` `.exe` — rc 0 (в логе: Python 3.15.2, PySide6 6.12.1,
  psutil 7.2.2 — «есть», «ИТОГ: всё на месте»); `APP_VERSION = 1.0`.
* `test\_check_launcher19.py` (удалён) — **16/16**: `query_python_packages`/`collect_for_python`
  (реальный `py -3`, откат при `None`/битом интерпретаторе, «пакета нет»), `launcher.pyw --check`
  и `--version` из исходников.
* `test\_smoke19.py` (удалён) — **3/3**: окно `3DSM_Launcher.exe` открывается (заголовок
  «3ds Max Script Manager Launcher»), лог: `python=3.15.2; PySide6=ok, psutil=ok`.
* Git/релиз: `origin` = `https://github.com/NikiFils/3DsMaxScriptManager.git`, push `master`
  (`8b5d241`); `git ls-files`: `.exe`/`old/`/`test/`/`OUT/`/`build/`/`.env` — нет,
  `GitHub/icon/icon.ico` — есть; `gh release view v1.0` — релиз
  `https://github.com/NikiFils/3DsMaxScriptManager/releases/tag/v1.0` с двумя `.exe` (не draft);
  `git status --short` — пусто. `gh auth status` → `NikiFils` (keyring), токен не выводился.
* Чек-лист интерфейса: окна «О программе»/«Справка» не менялись (есть у обоих фронтов), версия
  `1.0` не менялась, новых литералов названия/версии нет; `screenshots\` пуст — не выдумывались.
* Память: `backlog.md` 5 147 Б (≤ 8 КБ), `changelog.md` 11 095 Б (≤ 12 КБ), `project-map.md`
  12 149 Б (≤ 12 КБ) — переносы в `*_arch.md` сделаны до сокращения.
* Уборка: `_tmp_*`, `test\_verify19*`, `test\_probe19.py`, `test\_check_launcher19.py`,
  `test\_smoke19.py`, `test\_move19.py`, `build\`, `__pycache__` (корень и `test\`) удалены.

## 4. Ручная проверка

1. `OUT\3DSM_Launcher.exe --check` → rc 0, в `%LOCALAPPDATA%\AutoDeploy\logs\launcher.log`
   таблица «Python 3.15.2 — есть», `PySide6 6.12.1`, `psutil 7.2.2`, «ИТОГ: всё на месте».
2. Двойной клик `OUT\3DSM_Launcher.exe` → окно, таблица, «Запустить» → `3Ds_Max_Script_Manager.exe`
   (или `py -3 main.pyw`) → UAC → 6 вкладок; «Оценка системы» → 2024 — «потянет».
3. `git status --short` — пусто; `gh release view v1.0` — два ассета; открыть страницу релиза.

## 5. Не делалось / осталось

* Запуск `3Ds_Max_Script_Manager.exe` (UAC + реальный GUI) не выполнялся — запрещено задачей;
  проверено архивом/имитацией `_MEIPASS`/смоуком лаунчера.
* Скриншоты (`screenshots\` пуст) и CI (GitHub Actions) — не делались (по желанию).
* `APP_VERSION` = 1.0 не менялась (её меняет только Заказчик); B28 не трогалась.

---
RETURN---
STATUS: ok
CHANGED_FILES: OUT/3Ds_Max_Script_Manager.exe, OUT/3DSM_Launcher.exe, OUT/build.log (результат, не в git), README.md (новый), launcher.pyw, memory-bank/backlog.md, memory-bank/backlog_arch.md, memory-bank/changelog.md, memory-bank/changelog_arch.md, memory-bank/project-map.md, memory-bank/project-map_arch.md, memory-bank/requirements-audit.md, _exchange/report.md, _exchange/task.md (текст задачи §19+§17 от Заказчика — в коммите)
VALIDATION: test/_verify19.py 26/26; test/_check_launcher19.py 16/16; test/_smoke19.py 3/3; build_exe.py → OUT/*.exe (48 591 419 Б / 13 032 048 Б) + OUT/build.log (16 788 Б); _MEIPASS найден (оценка 2024 — ok); иконка-ресурс у обоих .exe; push master 8b5d241; релиз v1.0 (gh release view — два .exe, не draft); git status чистый; .exe/old/test/.env не в git, GitHub/icon/icon.ico — в git; лимиты памяти: backlog 5 147 Б, changelog 11 095 Б, project-map 12 149 Б; тесты/временные файлы/build/__pycache__ удалены
NEXT_ACTION: Открыть https://github.com/NikiFils/3DsMaxScriptManager/releases/tag/v1.0 и вручную проверить живой запуск `OUT\3Ds_Max_Script_Manager.exe` (UAC → 6 вкладок → «Оценка системы» 2024).
---END---
