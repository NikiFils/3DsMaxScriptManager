# Отчёт §26 — скриншоты без палева, пересборка `.exe`, релиз `v1.0`, шаблон-рыба лаунчера

> **Scope Warning:** > 5 файлов: `screenshots\*.png` (9), `README.md`, `OUT\*.exe` (вне git),
> память (`backlog.md`, `changelog.md`, `changelog_arch.md`, `project-map.md`,
> `project-map_arch.md`, `requirements-audit.md`), `_exchange\report.md`; вне проекта —
> `стартовый пакет на изучение\стартовый лаунчер\*` (4 файла, в `.gitignore`).
> Код программы/лаунчера не менялся, `APP_VERSION` 1.0 не менялась, лицензия не трогалась.

## 0. Pre-flight

Трассировка (до правок): `screenshots\` — 7 PNG §23; `tools\tools\screenshot_window.py`
(`capture_window`, `find_window`, `save_png`); `main.pyw:248` `_INSTANCE_LOCK`, `:257`
`run_as_admin()`, `:261–269` `DATA_DIR`/`REGISTRY_FILE` (из `3DSM_DATA_DIR`), `:351–391`
`MaxDetector.get_versions`, `:1329–1360` `refresh_installed_table` (`scan_installed`),
`:1400–1441` `refresh_environment_table` (`environment_scan.scan_environment`), `:1533–1567`
`refresh_health_table` (`health_check.collect_items`), `:1642–1684` `refresh_system_estimate`
(`system_estimate.collect_system`), `:736–770` `InfoDialog` (2 вкладки), `:810–832`
`MainWindow.__init__`; `launcher.pyw` (tkinter); `build_exe.py` (`EXTRA_DATA_FILES`,
`ICON_DIR`); GitHub: `gh 2.105.0`, `v1.0` (2 ассета, не draft), ветка `master`.

Выбор: **A.** драйвер `test\_shot26.py` (временный) с подменами + живое окно + `PrintWindow` —
**выбран** (как §23); offscreen `widget.grab()` — без рамки/заголовка; `screenshot.py` (весь
экран) — палево. **B.** `py -3 build_exe.py --no-pause`. **C.** коммит `§26` + push +
`gh release upload v1.0 --clobber` (не выйдет — `v1.0.1`). **D.** шаблон — копия `launcher.pyw`
с блоком НАСТРОЙКИ и метаданными из `app_meta.py` (полная логика сохранена, проверено на
пустом примере).

## 1. Что изменено

* `screenshots\` — 9 новых PNG: `01_main_window` (Установка), `02_installed`, `03_environment`,
  `04_scene` (Анализ сцены), `05_health` (Проверка работоспособности), `06_estimate`
  (Оценка системы, 3ds Max 2024), `07_about`, `08_help` (окно с двумя вкладками),
  `09_launcher`; старые `04_estimate/05_about/06_help/07_launcher` удалены.
* `README.md:31–37` — раздел «Скриншоты» (9 файлов, вымышленные данные).
* `OUT\3Ds_Max_Script_Manager.exe` — 48 596 052 Б, `OUT\3DSM_Launcher.exe` — 13 032 888 Б,
  `OUT\build.log` (вне git); `build\`, `__pycache__` удалены.
* `стартовый пакет на изучение\стартовый лаунчер\` (вне git): `launcher_template.pyw`
  (1285 строк), `README.md`, `app_meta_example.py`, `requirements_example.txt`.
* Память: `backlog.md` (§26), `changelog.md` (§26, §24/§23 → `changelog_arch.md`),
  `project-map.md` (§1/§2/§3/§4/§10; дерево §3 → `project-map_arch.md`),
  `requirements-audit.md` §5.26.

## 2. Почему так

* **Скриншоты.** Окно искали по **PID** своего процесса: заголовок «3ds Max Script Manager»
  носит и окно IDE (имя папки проекта) — первый прогон снял IDE, кадры отбракованы и
  пересняты. Данные — вымышленные (`C:\TestMax\...`, 3ds Max 2024/2022, `DemoScript.ms`,
  `DemoMacro.mcr`, `DemoPlugin.dlu`, `SampleBundle`, Demo-железо), реестр — фейковый
  `registry.json` в temp, лаунчер — из копии в `C:\TestMax\Launcher`
  (`LOCALAPPDATA` → `C:\TestMax\AppData\Local`); `C:\TestMax` после съёмки удалён.
* **Шаблон лаунчера.** Взят рабочий `launcher.pyw` (логика проверена в §18–§24), из него
  вычищено всё 3DSM: блок НАСТРОЙКИ (главный файл, имя `.exe`, `requirements.txt`, иконка-
  кандидаты, `MIN_PYTHON`, лог, суффикс заголовка), метаданные из `app_meta.py` с fallback
  (`APP_EXE_NAME`/`APP_DATA_DIR`/`APP_DESCRIPTION` необязательны), `DATA_DIR_ENV` =
  `<APP_NAME>_DATA_DIR`, иконка — из списка кандидатов.
* **Лимиты памяти:** `changelog.md` перерос 12 КБ → §24/§23 дословно в `changelog_arch.md`;
  `project-map.md` — §3 в `project-map_arch.md`, живые разделы сжаты (итог ≤ 12 КБ).

## 3. Как проверено

* Скриншоты: 9 PNG сняты `PrintWindow` (не одноцветные), **каждый просмотрен** — реальных
  путей, `C:\Users`, `D:\Vibe Coding`, имён пользователя в кадрах нет.
* Сборка: `build_exe.py --no-pause` → rc 0; `OUT\build.log` — `system_requirements.json`
  (`--add-data`), `GitHub\icon\icon.ico`; `3DSM_Launcher.exe --check` — rc 0 (Python 3.15.2,
  PySide6 6.12.1, psutil 7.2.2), `--version` — rc 0 («3ds Max Script Manager 1.0 (3DSM)»).
* Релиз: `gh release upload v1.0 … --clobber` (вывод не появился — команда «молчала»);
  `gh release view v1.0 --json` — 2 ассета, не draft, размеры 13 032 888 / 48 596 052 Б и
  `updatedAt` 12:40Z (новые); SHA-256 локальных `.exe` совпали с digest ассетов
  (`266335f8…`, `f9e3783d…`) → `v1.0` перезалит, `v1.0.1` не понадобился.
  `git push`; `.exe` в git не попали (`OUT/` в `.gitignore`), `git status` чистый.
* Шаблон: AST OK (1285 строк); на пустом примере во `%TEMP%` — `--version` («My Application
  1.0 (MyApp)»), `--help`, `--check` (rc 0), `LAUNCHER_TITLE`/`APP_EXE_NAME`/`log_path` из
  `app_meta.py`; временная папка удалена. Регресс проекта: `main.pyw`/`launcher.pyw` не
  менялись, `git diff` по версии пуст.
* Уборка: `test\_shot26.py`, `test\sdm26_*`, `%TEMP%\lt26_*`, черновые `_*.txt`, `C:\TestMax`
  удалены; `__pycache__`/`build\` удалены.

## 4. Ручная проверка

1. Открыть `screenshots\01_main_window.png` … `09_launcher.png` — нужные окна, данные вымышленные.
2. `OUT\3DSM_Launcher.exe --check` / `--version` — код 0; `3DSM_Launcher.exe` — окно лаунчера.
3. GitHub → Releases → `v1.0`: ассеты `3Ds_Max_Script_Manager.exe`, `3DSM_Launcher.exe` обновлены.
4. `стартовый пакет на изучение\стартовый лаунчер\README.md` — как подключить шаблон.

## 5. Не делалось / осталось

* Живая проверка `.py` в 3ds Max 2022/2024 — по-прежнему не делалась (нет лицензии) → B33.
* `APP_VERSION` 1.0 не менялась; рекомендаций по версии нет.

---RETURN---
STATUS: ok
CHANGED_FILES: screenshots/01_main_window.png, 02_installed.png, 03_environment.png, 04_scene.png, 05_health.png, 06_estimate.png, 07_about.png, 08_help.png, 09_launcher.png (04_estimate/05_about/06_help/07_launcher удалены), README.md, memory-bank/backlog.md, changelog.md, changelog_arch.md, project-map.md, project-map_arch.md, requirements-audit.md, _exchange/report.md (вне git: OUT/3Ds_Max_Script_Manager.exe, OUT/3DSM_Launcher.exe, OUT/build.log, стартовый пакет на изучение/стартовый лаунчер/*)
VALIDATION: 9 скриншотов сняты PrintWindow и просмотрены (палева нет); build_exe.py rc 0 (48 596 052 / 13 032 888 Б, build.log с JSON и иконкой); 3DSM_Launcher.exe --check/--version rc 0; gh release upload v1.0 --clobber + gh release view --json (2 ассета, не draft, sha256 совпал); git push, git status чистый; шаблон — AST 1285 строк, --version/--help/--check на пустом примере rc 0; временные файлы и test/_shot26.py удалены
NEXT_ACTION: Проверить релиз v1.0 на GitHub (ассеты обновлены) и при желании — .py в живом 3ds Max (B33).
---END---

