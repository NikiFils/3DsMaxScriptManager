# История изменений (Changelog)

> Рабочая копия шаблона `_Starter-kit\memory-bank\changelog_template.md`.
>
> **Лимит файла — 12 КБ.** Перерос: старые записи дословно переносятся в
> `changelog_arch.md` (затем `changelog_arch2.md`), и только после этого живой
> файл сокращается. Архив не правится — только пополняется.

## Формат записи

    ## ДД.ММ.ГГГГ — <короткое название задачи>
    * <что сделано, по пунктам>
    * <какие файлы созданы или изменены>
    * <что и как проверено>

## Записи

## 18.12.2026 — §27: живая проверка `.py` в Max 2024 (B33) + мост `3dsmax-mcp` в программе

* **B33 — живьём в Max 2024 (A01):** тестовый `b33probe27.py` установлен `install_file`
  (цель — пользовательская `scripts`, т.к. тест без UAC: в `Program Files\Autodesk\3ds Max 2024\
  scripts` нужен админ) → `ENU\scripts\b33probe27.py` + `ENU\usermacros\b33probe27_py.mcr`
  (`macroScript b33probe27_py`, category `AutoDeploy`, `python.ExecuteFile "<абсолютный путь>"`);
  через мост: `fileIn` .mcr → OK (UTF-8 с кириллицей в tooltip читается),
  `macros.run "AutoDeploy" "b33probe27_py"` → Python-скрипт исполнился (маркер-файл, вывод
  «B33 PROBE: python.ExecuteFile works»); путь с кириллицей/пробелами для `python.ExecuteFile`
  тоже работает (в Listener кириллица — `?`, кодировка Listener); `uninstall_record` снял оба файла.
* **Мост `3dsmax-mcp` (B01):** новый `deployer\mcp_bridge.py` — свой TCP-клиент (stdlib: socket,
  json), без Qt и без MCP-сервера: `probe()` (`bridge_status`, 12–36 мс), `call()`,
  `execute_maxscript()`, `list_max_classes()`, `does_class_exist()`, `list_scene_classes()`,
  `bridge_commands()`, `BridgeInfo`/`label`, `to_wire`/`from_wire` (ANSI `\u00XX`), `BridgeError`/
  `BridgeUnavailable`. Протокол: `127.0.0.1:8765`, построчный JSON `{"id","method","params","lang"}`.
* **Проверка работоспособности:** `health_check.CheckContext` — `bridge`/`bridge_cache`/
  `bridge_available`/`bridge_label`; `build_context(..., bridge=None)` спрашивает мост
  (`bridge=False` — не спрашивать); `bridge_check()` — плагин/пакет: классы Max по ключам имени
  (`vray2024.dlt` → «VRayMtl»), совпадение только по началу слова, общие слова (`scene`,
  `material`…) отброшены; не нашли/мост недоступен — прежняя логика лога; в статусе и отчёте —
  «мост 3dsmax-mcp: доступен (3ds Max 2024 ENU, объектов: N)» / «недоступен».
* **Анализ сцены:** `scene_analysis.build_open_scene_probe()` (без `loadMaxFile`),
  `probe_open_scene_via_bridge()`, `analyze_open_scene_via_bridge()`, `analyze_scene(..., bridge=)`
  — если мост отвечает и **эта же сцена** открыта в Max, разбор идёт через мост (источник «мост
  3dsmax-mcp (сцена открыта в 3ds Max)»), иначе — прежний `3dsmaxbatch.exe` (fallback).
* **`main.pyw`:** строка статуса вкладки «Проверка работоспособности» дополнена мостом;
  в ожидании анализа сцены — подсказка про мост. 6 вкладок, кнопки, журнал, скан/удаление — без
  изменений; `APP_VERSION` 1.0 не менялась.
* **Файлы:** `deployer\mcp_bridge.py` (новый, 322 стр.), `deployer\health_check.py`,
  `deployer\scene_analysis.py`, `deployer\__init__.py` (описание), `main.pyw` (3 штриха).
* **Проверено:** `test\_check27.py` — **82/82** (FakeBridge: протокол, ошибки, недоступность;
  health_check с мостом и без; scene_analysis через мост и fallback; `.py/.ms` install/uninstall;
  живой мост: probe/execute_maxscript/bridge_commands/list_max_classes; UI offscreen: 6 вкладок,
  «загружен» через мост, «нужна визуальная проверка», анализ сцены, журнал). Живьём: B33
  (`test\_b33_live.py`), кириллица в пути (`test\_b33_cyr.py`), реальные 17 пакетов с мостом —
  CivilView распознан по классу. Временные файлы и тестовые скрипты удалены.

## 17.12.2026 — §26: скриншоты без палева, пересборка `.exe`, релиз `v1.0`, шаблон-рыба лаунчера

* **Скриншоты (§26 A):** `screenshots\` — 9 новых PNG: `01_main_window` (Установка), `02_installed`,
  `03_environment`, `04_scene` (Анализ сцены), `05_health` (Проверка работоспособности),
  `06_estimate` (Оценка системы 2024), `07_about`/`08_help` (окно с двумя вкладками),
  `09_launcher`. Снимал временный драйвер `test\_shot26.py` (удалён): `IsUserAnAdmin`→1, пустой
  лок экземпляра, `3DSM_DATA_DIR`→temp, подмена `MaxDetector.get_versions`,
  `inventory.scan_installed`, `environment_scan.scan_environment`, `system_estimate.collect_system`,
  `health_check.build_context/check_item`, сцена-анализ и `registry.json` — вымышленные
  (`C:\TestMax\...`, 3ds Max 2024/2022, `DemoScript.ms`/`DemoMacro.mcr`/`DemoPlugin.dlu`,
  `SampleBundle`, Demo-железо). Окно искали по PID: заголовок «3ds Max Script Manager» есть и у
  окна IDE — первый прогон снял IDE, переснято. Каждый кадр просмотрен — реальных путей/имён нет.
  `README.md` — раздел «Скриншоты» (9 файлов).
* **Сборка (§26 B):** `py -3 build_exe.py --no-pause` (PyInstaller 6.22.3) →
  `OUT\3Ds_Max_Script_Manager.exe` 48 596 052 Б, `OUT\3DSM_Launcher.exe` 13 032 888 Б;
  `OUT\build.log` (данные `system_requirements.json`, иконка `GitHub\icon\icon.ico`);
  `3DSM_Launcher.exe --check` — rc 0 (Python 3.15.2, PySide6 6.12.1, psutil 7.2.2),
  `--version` — rc 0 («3ds Max Script Manager 1.0 (3DSM)»); `build\` и `__pycache__` убраны.
* **Релиз (§26 C):** коммит `§26` + `git push`; `gh release upload v1.0 … --clobber` — оба `.exe`
  перезалиты; `gh release view v1.0` — 2 ассета, не draft; `.exe` в git не идут (`OUT/`).
* **Шаблон лаунчера (§26 D):** `стартовый пакет на изучение\стартовый лаунчер\` (в `.gitignore`):
  `launcher_template.pyw` (из `launcher.pyw`: блок НАСТРОЙКИ, метаданные из `app_meta.py` с
  fallback, `APP_EXE_NAME`/`APP_DATA_DIR`/`APP_DESCRIPTION` необязательны, иконка по списку
  кандидатов), `README.md` (как подключить), `app_meta_example.py`, `requirements_example.txt`.
  Проверено: AST (1285 строк), `--version`/`--help`/`--check` на пустом примере во `%TEMP%` — rc 0,
  временная папка удалена.
* **Память:** `backlog.md` (§26), `changelog.md` (§24/§23 → `changelog_arch.md`), `project-map.md`
  (§3 → `project-map_arch.md`), `requirements-audit.md` §5.26.

## 17.12.2026 — §25: `.py` в 3ds Max (обёртка `python.ExecuteFile`, B27), подтверждение плагинов, сверка справочника

* **B27 (§25 B):** `.py` теперь не просто копируется в `scripts`: при установке создаётся
  `.mcr`-обёртка в `usermacros` — `macroScript <имя>_py … python.ExecuteFile "<абсолютный путь>"`
  (`deployer\installers.py`: `_py_macro_name`, `_write_py_macro_wrapper`, `PyInstallerFile.
  install/uninstall`, `verify_install` требует обёртку); `Report.dest` = `[.py, .mcr]`, реестр
  `type=script`; суффикс `_py` — не занять `.mcr` одноимённого `.ms`; `fileIn` для `.py`
  не используется (B24). Аудит и 5 вариантов — `requirements-audit.md` §5.25. **Живьём не
  проверено** (нет лицензии) — долг B33.
* **Плагины §23 (§25 A):** `.dlo/.dlr/.dle/.dla/.gup` — уже `DluInstaller` (§23, B28);
  код не менялся, повторно подтверждено тестами (plugins / ApplicationPlugins / реестр /
  verify / uninstall). `main.pyw` — справка «Куда устанавливается», `README.md` — «Установка».
* **Сверка (§25 C):** autodesk.com / help.autodesk.com — HTTP 403, web.archive.org — HTTP 429,
  DuckDuckGo — капча, Bing — пусто → числа не менялись, «оценка» оставлена;
  `system_requirements.json` — пометка §25 в `checked_note`.
* **Проверено:** `test\_check25.py` — **81/81**; временные файлы и тест удалены.
* **Память:** `project-map.md`, `backlog.md` (B27 → `backlog_arch.md`, новый B33),
  `requirements-audit.md` §5.25.

> В `changelog_arch.md` перенесены дословно записи «17.12.2026 — §24: кнопки «О программе»/«Справка», две вкладки, лаунчер, `_screenshots\` → `tools\`» и «17.12.2026 — §23: плагины `.dlo/.dlr/.dle/.dla/.gup`, скриншоты окон, онлайн-сверка справочника» (§26 — лимит 12 КБ).

> В `changelog_arch.md` перенесена дословно запись «17.12.2026 — §20: UI-порядок — вкладки `Установка`/`Удаление`, растяжение/скролл, фильтры/сортировка, футер, справочник 2025–2027, иконка `GitHub\icon\icon.ico`» (§24 — лимит 12 КБ).
