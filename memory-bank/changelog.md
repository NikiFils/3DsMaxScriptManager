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

## 17.12.2026 — §10: универсальный детект версий 3ds Max (B16 закрыта)

* `max_versions.py` (новый, 251 стр., без Qt): **матрица соответствий** «внутренний номер ↔ год
  ↔ битность ↔ пути» — `VersionInfo`/`KNOWN_VERSIONS` (9.0/9 … 29.0/2027; 16.0=2014, 24.0=2022,
  26.0=2024 — «машина», 12.0–15.0/27.0/28.0 — «документация», остальные — «формула» +1998),
  `internal_to_year`, `year_to_internal`, `bits_for`, `bits_from_paths`/`bits_from_name`,
  `is_locale_dir_name` (3 буквы, регистр не важен; «ENU — копия» — нет), `LCID_LOCALES` +
  `locale_from_registry_subkey` (`MAX-1:407` → DEU — до 2013 ключ включал код языка),
  `user_folder_names`/`user_base_candidates` (`<год> - 64bit`, `- 32bit`, `<год>`, `<внутренний>`).
* `max_detect.py` (173 → 640 стр.): `detect_versions` (реестр `Autodesk\3dsMax`,
  `3dsMaxDesign`, `WOW6432Node`, `Uninstall`, `MAX-n:409`/заглушка `[ACADVERTICALID]…:…`,
  обход дисков, сортировка новые сверху), `registry_candidates`, `pick_location`,
  `user_locale_dir` (перебор схем по факту наличия, `3dsmax.ini`, локаль ENU/самая свежая,
  фолбэк — язык из реестра), `user_subpaths` (`usermacros` у старых сборок — `UI\usermacros`),
  `build_version_entry` (+`bits`, `internal`, `source`), `app_plugin_packages` (итог в журнал),
  `root_version` (старые имена `3ds Max 9`), `version_from_text`; «нестандартные» без
  `3dsmax.exe` — пропуск со строкой в журнале.
* `main.pyw` (1110 → 1036 стр.): `MaxDetector` — тонкая обёртка с кэшем над
  `max_detect.detect_versions` (`_add_version_from_path` и старый разбор реестра/Uninstall
  удалены, `winreg`/`re` больше не импортируются); UI — `load_versions(force_refresh,
  interactive)`: все версии новые сверху, подпись 32-bit (`3ds Max 2012 (DEU, 32-bit)`), выбор
  сохраняется в `%LOCALAPPDATA%\AutoDeploy\version_selection.json` и переживает обновление
  списка/перезапуск, при 0 версий — сообщение в комбобоксе и понятное окно (только по кнопке);
  справка — про универсальный детект.
* `inventory.py` (366 → 371 стр.): `locale_dir_of` — порядок `startup` → `scripts_user` →
  `usermacros` (старые `UI\usermacros`), скан `usermacros` по фактическому пути из детекта.
* Память: `requirements-audit.md` §5.12 (+ матрица); `backlog.md` — B16 закрыта (дословно в
  `backlog_arch.md`); `changelog_arch.md` — +§8 (дословно, лимит 12 КБ); `project-map.md` —
  `max_versions.py`, дерево папок → `project-map_arch.md` §3, проверки §10.
* Проверено: headless `test\_check10.py` — **72/72** (матрица, `MAX-n:409` + LCID, temp-дерево
  6/7 версий включая 32-bit/DEU/`3ds Max 9`/SDK/2009 без exe, сортировка, локали, пакеты,
  живой детект 2024/2022/2014); smoke UI offscreen `test\_smoke10.py` — **20/20** (комбобокс,
  сохранение и восстановление выбора, 0 версий, подписи, окна). Временные файлы удалены.
* Git: коммит §10; `old\`, `test\` в коммит не попали; `git status` чистый.

> В `changelog_arch.md` перенесены дословно: «16.12.2026 — §7: контракт `Installer`,
> перенос обработчиков, B22 и B24» и «16.12.2026 — §6: детект всех версий 3ds Max,
> «Закрыть», единый термин «скрипты», аудит `main.pyw`» (§9 — лимит 12 КБ);
> «16.12.2026 — §8: полное удаление, реестр (paths/origin, атомарность), скан (B17),
> техпроверка» (§10 — лимит 12 КБ); «16.12.2026 — §9: `.dlu/.dlt/.flt` и пакеты
> `ApplicationPlugins`, совместимость, drag-and-drop, B15 закрыта» и «17.12.2026 — §14:
> второй экземпляр, логи без усечения + ротация, B25, B26» (§11 — лимит 12 КБ).
