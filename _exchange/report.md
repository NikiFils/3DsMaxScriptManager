# Отчёт §19+§17 — сборка `.exe` в `OUT\` и выкладка на GitHub (B29, B30)

> **Scope Warning:** изменяется/создаётся > 5 файлов: `README.md` (новый), память
> (`backlog.md`, `backlog_arch.md`, `changelog.md`, `project-map.md`, `requirements-audit.md`),
> `_exchange/report.md`; результат сборки — `OUT\3Ds_Max_Script_Manager.exe`,
> `OUT\3DSM_Launcher.exe`, `OUT\build.log`. `APP_VERSION` = 1.0 не меняется; `old\`, `test\`,
> `screenshots\`, `стартовый пакет на изучение\` не трогаются; `.exe` в git не попадают.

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

(заполняется по ходу)

---
