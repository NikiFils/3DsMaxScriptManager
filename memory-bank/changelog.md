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

## 17.12.2026 — §16: уборка корня, пакет `deployer\`, сборщик `build_exe.py` + `build.bat` (B29 частично)

* **Уборка корня:** `__pycache__\` удалён; `.gitignore` (`__pycache__/`, `*.pyc` уже были) +
  `*.spec`; `стартовый пакет на изучение\` не трогался.
* **Пакет `deployer\` (логика не менялась):** `git mv` 13 модулей — `installers`,
  `registry_store`, `inventory`, `compat`, `environment_scan`, `health_check`, `log_manager`,
  `max_detect`, `max_versions`, `maxdrop`, `scene_analysis`, `single_instance`,
  `system_estimate` + новый `__init__.py`; внутри относительные импорты (`from . import ...`,
  `from .installers import Target`), `app_meta` — по-прежнему из корня. `system_estimate`:
  `REQUIREMENTS_FILE` = `<корень>\system_requirements.json` (`_requirements_dir()`: в `.exe` —
  `sys._MEIPASS`). `main.pyw` — `from deployer import ...`; `app_meta` в корне.
* **Сборщик:** `build_exe.py` (корень; адаптация кита `_exe\build_exe.py`): `main.pyw` →
  `OUT\3Ds_Max_Script_Manager.exe` (`--windowed`, `--hidden-import PySide6`, `psutil`,
  `--add-data "<корень>\system_requirements.json;."`), `launcher.pyw` →
  `OUT\3DSM_Launcher.exe` (нет файла — «launcher.pyw не найден, пропуск»), иконка из
  `GitHub\icon\*.ico` (сейчас только PNG — без иконки), `--dry-run`, лог `OUT\build.log`,
  повтор при `0xC0000142`, pip не вызывает, пути — `__file__`/`pathlib`. `build.bat` —
  двойной клик → `py -3 build_exe.py` (ASCII-only). Сборка `.exe` не выполнялась, `OUT\` пуст (§19).
* **Проверено:** headless-импорт 13 модулей `deployer.*` (Qt не импортирован), справочник
  найден, оценка 2024 — «потянет»; `build_exe.py --dry-run --no-pause` — одна цель + пропуск
  лончера; адаптированные копии прежних тестов (`test\`, удалены): `_check12` 123/123,
  `_check13` 145/145, `_smoke12` 53/54 (S1 «вкладок 4» — известный), `_smoke13` 48/48.
* Память: `project-map.md` (+архив), `backlog.md` (B29 — частично; история §8–§15 в
  `backlog_arch.md`), `requirements-audit.md` §5.17, `changelog.md`. Коммит §16; `old\`, `test\`
  не в коммите.


## 17.12.2026 — §15: аудит стартового пакета (exe / GitHub / лаунчер) + план §16–§19

* **Аудит `стартовый пакет на изучение\` (48 файлов, 373 235 Б) — только чтение, ничего не
  запускалось, `.env`/токены не выводились.** `_exe\` — универсальный `build_exe.py`
  (972 стр., `MIN_PYTHON=(3,10)`, автопоиск `*.pyw`/`*.py`, лончер по `launcher` в имени,
  hidden-import из AST + `COMMON_HIDDEN_IMPORTS`, правило `flet_web`, иконка из корня или
  `_github-kit\icon\`, лог `OUT\build.log`, повтор при `0xC0000142`, pip внутри нет,
  **ключа `--add-data` нет**); `_github-kit\` — `github_config.py` (токен из
  `GITHUB_TOKEN`/`.env` → `GH_TOKEN`, `masked()`, `run_gh()`, `check_auth()`),
  `screenshot.py`, `screenshot_window.py` (PrintWindow, `uppercut-windows-window-capture`),
  `icon\`, `templates\` (`python-ci.yml` и др.); `_Starter-kit\` — `templates\*` совпали с
  нашими по SHA-256, `workflow.md` в проекте новее; `wrk\` — не копируется; `примеры из
  других программ\` — лаунчеры ArtFlow (923 стр.) и PixForge (958 стр.): tkinter, список
  `REQUIRED_PACKAGES` из кода через `ast`, `pip install --user --upgrade`, лог, skip-файл,
  CLI `--check`/`--install`, сборщик PixForge (586 стр.), `ArtFlow_launcher.spec`.
* **Факты (17.12.2026):** Python 3.15.2; `pyinstaller` **6.22.3** установлен в 3.15.2;
  `gh` **2.105.0**, `gh auth status` → NikiFils (keyring), active; `run_gh()` пока
  откажет: в `_github-kit\.env` только `REMOTE_PC_MCP_TOKEN`, `GITHUB_TOKEN` не задан;
  `git remote` нет, ветка `master`; Pillow и `uppercut` установлены.
* **Выбранные варианты:** сборка — кит `_exe\` (копировать целиком, `py -3
  _exe\build_exe.py`); выкладка — кит `_github-kit\` + `gh release create` (`.exe` никогда
  не в git); лаунчер — отдельный `3DSM_launcher.pyw` на tkinter. Риски для §16: нет
  `--add-data` (наш `system_requirements.json`), имя `.exe` из имени папки, иконки нет,
  CI ищет только `test_*.py`.
* Создан `memory-bank\starter-kit-audit.md`; `requirements-audit.md` §5.16 (план §16–§19);
  `backlog.md` — B29–B32; `project-map.md` — `стартовый пакет на изучение\`,
  `starter-kit-audit.md`, строка сборки; `.gitignore` — `стартовый пакет на изучение/`.
  Архивы: `changelog_arch.md` +§13, `project-map_arch.md` — 12 строк §4 (лимиты 12 КБ
  соблюдены). Коммит §15; пакет в git не попал.

## 17.12.2026 — §12: анализ сцены .max (3dsmaxbatch.exe) и вкладка «Проверка работоспособности» (B18 закрыта)

* **Аудит анализа сцены (варианты).** (A) офлайн-разбор `.max` — OLE-контейнер, имён DLL и
  таблицы «class ID ↔ плагин» в разбираемом виде нет, знает только Max → отказ; (B) парсинг
  лога Max после ручного открытия сцены — «до» не проверить, лога недостаточно; (C) **вызов
  `3dsmaxbatch.exe`** с MAXScript-зондом — **выбран**; (D) `3dsmaxcmd.exe` — утилита рендера,
  риск рендера → отказ. Зонд: `loadMaxFile … quiet:true`, затем
  `SceneMissingPlugIns.GetMissingPlugInCount()/GetMissingPlugInFileName()/…` (тот же API, что
  у стокового `Macro_MissingPlugInEntitiesExplorer.mcr`; имена найдены в `3dsmax.exe`), сцена
  **не сохраняется**.
* **Факт на машине (17.12.2026):** `3dsmaxbatch.exe` есть у Max 2022 и 2024 (у 2014 нет —
  с 2018.4); `-help` — код 0 (ключи `-log`, `-listenerlog`, `-v`, `-dm`, `-mxsString`);
  лаунчер запускает `3dsmax.exe -batch` (снимать надо дерево процессов). Живой запуск:
  2022 — 7 с, `License Error … ADLSDK_STATUS_LICENSE_NOT_CHECKED_OUT`, код −8; 2024 — висит
  после `License tampering checks passed` («Not logged in»), снят по таймауту, сирот нет.
* `scene_analysis.py` (новый, 882 стр., без Qt): `build_probe_script`, `parse_probe_output`
  (`SDM_*`), `batch_command`, `run_probe` (таймаут, stdout в `sdm_probe_console.txt`, снятие
  дерева), `name_tokens`/`match_missing` (вердикты: не хватает / файл есть, не загружен /
  другая версия Max / стоит, но не загружен), `installed_patches`, `resolve_max`,
  `analyze_scene` (статусы ok/load_failed/no_scene/no_max/no_batch/timeout/error, без
  исключений), `_license_note`, `format_report`.
* `health_check.py` (новый, 408 стр., без Qt): `CheckItem`/`CheckContext`/`CheckResult`,
  `max_processes` (`-batch` не считается), `max_log_candidates`/`latest_max_log` (лог Max —
  `…\3dsMax\<версия> - 64bit\<язык>\Network\Max.log`), `build_context`, `collect_items`
  (реестр + `inventory.scan_installed`), `check_item`/`check_items` (загружен / не видно /
  файлы на месте / нужна визуальная проверка / файлы не найдены), `summary_line`,
  `format_report`.
* `main.pyw` (1143 → 1413 стр.): вкладки «🎬 Анализ сцены» (выбор `.max`, «Сравнивать с
  установленным», «Проверить сцену» → `SceneAnalysisWorker(QThread)`, таблица 5 колонок,
  сводка, отчёт в журнал) и «🩺 Проверка работоспособности» (подсказка «Запустите 3ds Max…»,
  таблица 7 колонок с флажками, «Выбрать все»/«Снять выбор»/«Обновить список»/«Проверить
  отмеченные», статус-строка Max/лог); справка — два новых раздела.
* Проверено: headless `test\_check12.py` — **123/123**; smoke UI offscreen `test\_smoke12.py` —
  **54/54** (4 вкладки, воркер, compare=False, таймаут, флажки, Max запущен/не запущен,
  справка, `APP_VERSION` = 1.0). Живой прогон: 2022 — ошибка лицензии за 7 с, 2024 — таймаут
  26.7 с, процессов-сирот нет. Временные файлы удалены.
* Память: `requirements-audit.md` §5.14 + §2 (треб. 5 — закрыто); `backlog.md` — B18 закрыта
  (дословно в `backlog_arch.md`); `changelog_arch.md` — +§10 (дословно, лимит 12 КБ);
  `project-map.md` — `scene_analysis.py`, `health_check.py`, вкладки. Git: коммит §12;
  `old\`, `test\` в коммит не попали; `git status` чистый.

> В `changelog_arch.md` перенесены дословно: «17.12.2026 — §11: окружение 3ds Max —
> рендеры, плагины, мосты, софт, патчи (B19 закрыта)» (§13 — лимит 12 КБ);
> «16.12.2026 — §7: контракт `Installer`,
> перенос обработчиков, B22 и B24» и «16.12.2026 — §6: детект всех версий 3ds Max,
> «Закрыть», единый термин «скрипты», аудит `main.pyw`» (§9 — лимит 12 КБ);
> «16.12.2026 — §8: полное удаление, реестр (paths/origin, атомарность), скан (B17),
> техпроверка» (§10 — лимит 12 КБ); «16.12.2026 — §9: `.dlu/.dlt/.flt` и пакеты
> `ApplicationPlugins`, совместимость, drag-and-drop, B15 закрыта» и «17.12.2026 — §14:
> второй экземпляр, логи без усечения + ротация, B25, B26» (§11 — лимит 12 КБ);
> «17.12.2026 — §10: универсальный детект версий 3ds Max (B16 закрыта)» (§12 — лимит 12 КБ);
> «17.12.2026 — §13: оценка системы под 3ds Max и под сцену (B20 закрыта)» (§15 — лимит 12 КБ).
