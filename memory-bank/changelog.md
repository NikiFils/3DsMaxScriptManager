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

## 17.12.2026 — §11: окружение 3ds Max — рендеры, плагины, мосты, софт, патчи (B19 закрыта)

* **Аудит источников (только чтение, 17.12.2026, машина Заказчика):** реестр `Uninstall`
  (HKLM + WOW6432Node, 599 записей) — `DisplayName`/`DisplayVersion`/`InstallLocation`,
  оттуда видны V-Ray 2014/2022/2024, Chaos Vantage, Scatter, Cosmos, License Server,
  Unified Login, MAXtoA 2022/2024, Substance 3D for 3ds Max 2022, Curlipse, Relink Bitmaps,
  nPower, ColorCorrect, Megarender, SP5/SP6; папки вендоров (`Program Files\Chaos Group\V-Ray\
  3ds Max 20XX`, `…\Scatter`, `Chaos\Vantage`, `VRLService`, `UnifiedLogin`, `Lightmap`,
  `Adobe Substance 3D Painter`); `ApplicationPlugins` (16 в `ProgramData` + 1 в `%APPDATA%`,
  `PackageContents.xml` → имя/`AppVersion`/`SeriesMin`/`SeriesMax`). Варианты: (A) только
  реестр — теряет версии Max и пакеты без записи; (B) только файловая система — без версий;
  (C) **гибрид реестр + папки вендоров + ApplicationPlugins** — выбран; (D) WMI
  `Win32_Product`/PowerShell — медленно, `Win32_Product` трогает MSI, отказ.
* `environment_scan.py` (новый, 684 стр., без Qt): `classify(text) -> Match|None` — таблица
  правил `RULES` (вендор + тип + продукт: рендеры V-Ray/Corona/Vantage/MAXtoA/Redshift/
  Octane/FStorm, плагины Scatter/Phoenix/CivilView/Retopology/Advanced Modeling/Scene
  Converter/Curlipse/Relink Bitmaps/nPower/Polygon Cruncher/ColorCorrect, мосты Cosmos/
  Substance/Quixel/HDR Light Studio/DirectConnect/Revit/Inventor, софт Chaos License Server/
  Unified Login/Backburner/Deadline/Megarender; патчи — `SP5`, `Service Pack`, `Hotfix`,
  `Update N` при упоминании 3ds Max), `BASE_MAX_RE` отсеивает саму 3ds Max, посторонний софт
  (`MAX`-мессенджер, Photoshop, Adobe Bridge, Maya, Cinema 4D, Seagull License Server) не
  попадает; `EnvComponent` (`name/vendor/kind/versions/max_versions/paths/sources/
  display_names`, свойства `kind_label/version/max_version/path/source`), `_Collector` —
  один продукт = одна строка, версии/пути/источники объединяются; `read_uninstall_entries`,
  `VENDOR_DIRS`, `package_roots`/`_scan_packages`, `scan_environment(entries, env,
  package_roots_override, vendor_dirs, log)` — подмена источников для тестов;
  `summary`/`summary_line`, `format_report` (txt), `to_json`, `write_report(path, fmt)`.
  Путь `DisplayIcon\…\uninstall` не берётся; ошибки доступа/битый манифест скан не роняют.
* `main.pyw` (1037 → 1143 стр.): `QTabWidget` — вкладка «📦 Скрипты» (всё как было) и вкладка
  «🌍 Окружение Max»: `env_summary`, таблица `env_table` (7 колонок: Имя/Тип/Вендор/Версия/
  3ds Max/Путь/Источник), «🔄 Обновить окружение» (`refresh_environment_table`),
  «💾 Экспорт отчёта (txt/json)» (`export_environment_report` — `QFileDialog`, расширение по
  фильтру, ошибка записи → предупреждение и строка в «Журнал»); справка — раздел про вкладку.
* **Факт на машине (17.12.2026):** 28 компонентов (рендер 3, плагин 11, мост 7, софт 5,
  патч 2) — V-Ray (4.10.02 / 6.10.06, 2014/2022/2024), Chaos Vantage 2.7.0, MAXtoA (Arnold)
  5.0.0.93 (2022) + 5.6.2.0 (2024), Chaos Scatter 2.6.0, CivilView, Advanced Modeling Tools,
  Retopology Tools, Curlipse (2014–2024), HDR Light Studio, Substance 3D for 3ds Max 2022 +
  Painter 9.1.2, Chaos Cosmos, License Server 6.2.0, Unified Login, Backburner, DirectConnect/
  Revit/Inventor, Megarender, Populate Data, Relink Bitmaps, nPower, Polygon Cruncher,
  ColorCorrect, 3ds Max 2014 SP5/SP6. Не покрыто: вендоры вне `RULES` (напр. Redshift/Octane/
  Forest Pack/Ornatrix — правила есть, на машине их нет; чужой вендор без правила — не
  показывается), `.py` в Max (B27) и расширения плагинов (B28) — не трогались.
* Память: `requirements-audit.md` §5.13 + §2 (треб. 6 — закрыто); `backlog.md` — B19 закрыта
  (дословно в `backlog_arch.md`); `changelog_arch.md` — +§9 (дословно, лимит 12 КБ);
  `project-map.md` — `environment_scan.py`, вкладки, строки → `project-map_arch.md`.
* Проверено: headless `test\_check11.py` — **106/106** (классификация 28+13 положительных и
  18 отрицательных, `max_years`, temp-дерево: рендер/патч/пакет/битый манифест/пустой случай/
  файл вместо папки, «скан только читает», отчёты txt/json, живой скан 28, без Qt); smoke UI
  offscreen `test\_smoke11.py` — **58/58** (вкладки, 7 колонок, обновление, экспорт json/txt/
  без расширения/отмена/ошибка записи, справка и «О программе», все прежние виджеты, установка
  `.ms` и реестр работают, `APP_VERSION` = 1.0). Временные файлы удалены.
* Git: коммит §11; `old\`, `test\` в коммит не попали; `git status` чистый.

> В `changelog_arch.md` перенесены дословно: «16.12.2026 — §7: контракт `Installer`,
> перенос обработчиков, B22 и B24» и «16.12.2026 — §6: детект всех версий 3ds Max,
> «Закрыть», единый термин «скрипты», аудит `main.pyw`» (§9 — лимит 12 КБ);
> «16.12.2026 — §8: полное удаление, реестр (paths/origin, атомарность), скан (B17),
> техпроверка» (§10 — лимит 12 КБ); «16.12.2026 — §9: `.dlu/.dlt/.flt` и пакеты
> `ApplicationPlugins`, совместимость, drag-and-drop, B15 закрыта» и «17.12.2026 — §14:
> второй экземпляр, логи без усечения + ротация, B25, B26» (§11 — лимит 12 КБ);
> «17.12.2026 — §10: универсальный детект версий 3ds Max (B16 закрыта)» (§12 — лимит 12 КБ).
