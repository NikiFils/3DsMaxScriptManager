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

## 17.12.2026 — §19+§17: сборка `.exe` в `OUT\` и выкладка на GitHub — релиз `v1.0` (B29, B30 закрыты)

* **Сборка (§19 A01):** `py -3 -B build_exe.py --no-pause` (PyInstaller 6.22.3, Python 3.15.2) →
  `OUT\3Ds_Max_Script_Manager.exe` (48 591 419 Б) и `OUT\3DSM_Launcher.exe` (13 032 048 Б);
  приложение — `--onefile --windowed`, hidden-import `PySide6`, `psutil`,
  `--add-data system_requirements.json;.`, `--icon GitHub\icon\icon.ico`; лончер — hidden-import
  `tkinter`, та же иконка; лог `OUT\build.log` (16 788 Б; «Copying icon to EXE» ×2).
  `build\temp`/`build\spec` после сборки удалены (`build/` в `.gitignore`).
* **Проверка `.exe` (§19 A02):** приложение не запускалось (UAC не запрашивался):
  `CArchiveReader` — `system_requirements.json` в архиве, SHA-256 = исходник;
  `deployer.system_estimate`, `app_meta`, `PySide6` — в PYZ; имитация `_MEIPASS`
  (`sys._MEIPASS` = распакованный справочник) — `load_requirements` 14 версий (2015–2027),
  `estimate_for_max('2024')` → «потянет» (не «нет данных»); `ExtractIconExW` — иконка-ресурс у
  обоих `.exe`. Лончер: `--version` rc 0 («3ds Max Script Manager 1.0 (3DSM)»), `--help` rc 0,
  `--check` rc 0 (Python 3.15.2 / PySide6 6.12.1 / psutil 7.2.2 — «есть», «ИТОГ: всё на месте»);
  окно tkinter открывается (заголовок «3ds Max Script Manager Launcher»). Оконный `.exe` без
  консоли — вывод CLI идёт в `%LOCALAPPDATA%\AutoDeploy\logs\launcher.log`.
* **Исправление (§19):** собранный лончер показывал «нет» для PySide6/psutil — проверка шла во
  встроенном интерпретаторе PyInstaller (без site-packages). В `launcher.pyw`: `PROBE_PACKAGES_CODE`,
  `query_python_packages`, `collect_for_python` (пакеты опрашиваются в найденном Python `py -3`),
  все вызовы `collect(...)` → `collect_for_python(...)`, при ошибке — откат на `collect()`.
* **GitHub (§17):** remote `origin` → `https://github.com/NikiFils/3DsMaxScriptManager.git`, ветка
  `master`, push; `README.md` (описание, 6 вкладок, запуск, сборка, структура, «© 2026 NikiFils.
  All rights reserved.», без токенов/локальных путей); релиз `v1.0` (`gh release create v1.0` с
  двумя `.exe`). В git не попали: `OUT\*.exe`, `build\`, `old\`, `test\`, `стартовый пакет на
  изучение\`, `.env`; `GitHub/icon/icon.ico` — в git. `screenshots\` пуст — не выдумывались.
* **Проверено:** `test\_verify19.py` — **26/26**, `test\_smoke19.py` — **3/3**,
  `test\_check_launcher19.py` — **16/16** (временные, удалены); `git status` чистый;
  `gh release view v1.0` — релиз с двумя ассетами.
* **Память:** `project-map.md` (+архив), `backlog.md` (B29/B30 → `backlog_arch.md`), `changelog.md`
  (§18 дословно → `changelog_arch.md`), `requirements-audit.md` §5.20. Коммит §19+§17; `old\`,
  `test\` не в коммите.

## 17.12.2026 — §20: UI-порядок — вкладки «Установка»/«Удаление», растяжение/скролл, фильтры/сортировка, футер, справочник 2025–2027, иконка `GitHub\icon\icon.ico`

* **Вкладки (§20 A01):** «📦 Скрипты» разделена на «📥 Установка» (drop, очередь, версия Max,
  «Блок если Max запущен», «Установить», «Обновить список версий», «Открыть папку скриптов»,
  «Подготовить перетаскивание в Max», «Проверять совместимость», прогресс, «Отчёт установки»,
  «Очистить отчёт») и «🗑 Удаление» (таблица «Установленные скрипты» 6 колонок, «Обновить»
  со сканом стандартных папок, «Удалить выбранное», счётчики `installed_summary`).
  Журнал — один общий, внизу окна под вкладками в `QSplitter` (`main_splitter`, 4:1): виден
  на всех вкладках, не дублируется, тянется мышью. Футер `self.footer` — название, код,
  версия и автор только из `app_meta.py`; «О программе»/«Справка» — в меню «Справка».
* **Растяжение (§20 A02):** `_stretch_table` — `Expanding` по обеим осям, min высоты
  140–200 px, прокрутка по пикселям, строки 24 px; очередь — `Expanding`; `log_view` без
  `setMaximumHeight(80)` (min 90); таблицы в layout со stretch; `scene_estimate_view` min 80.
  Offscreen: 1000×700 и 900×620 — таблицы и журнал не схлопываются.
* **Окружение Max (§20 A03):** `environment_scan`: `matches_max_version` (компоненты версии +
  общие без привязки), `filter_components` (поиск/тип/версия), `sort_components` (тип/вендор/
  имя/версия), `SORT_KEYS`/`SORT_LABELS`, `SYSTEM_VERSION_LABEL`,
  `scan_environment(max_version=…)`; вкладка: «🎯 Версия Max для скана» («Вся система»/
  установленные), поиск, тип, сортировка, сводка «показано N из M» / «срез: 3ds Max 2024
  (+ общие для системы)».
* **Проверка (§20 A04):** `health_check`: `CheckItem.origin_label`/`path_label`, `ORIGIN_*`,
  `ORIGIN_LABELS`, `SOURCES_TEXT`, `SORT_KEYS`/`SORT_LABELS`, `filter_items`, `sort_items`,
  `collect_items(…, origin, kind, query, max_version)`; таблица 8 колонок (`HEALTH_COLUMNS`:
  флажок, имя, тип, версия Max, «Своё/чужое», «Где искал (путь)», статус, примечание);
  фильтры «Показать» (все/своё/чужое), «Тип», поиск, сортировка; «🎯 Версия Max (лог)»
  (как при установке / все версии / конкретная) → `build_context(version=…)`; статус —
  колонка 6, примечание — 7.
* **Справочник (§20 A05):** `system_requirements.json` + 2015–2020, 2025–2027
  (`evidence: "оценка"`, свой `source`, `estimated_note`); 2014/2021–2024 — «документация»
  как было; вердикт показывает основание: «… (оценка, не гарантия; требования: оценка)».
* **Иконка (§20 A06):** `GitHub\icon\icon.ico` — единственное место; `build_exe.py`
  (`ICON_NAME`, `icon_path`, `find_icon` без поиска в корне, `icon_search_dirs` удалён),
  `launcher.pyw` (`ICON_DIR = GitHub\icon`, `iconbitmap` оттуда); `.gitignore`: `GitHub/*` +
  `!GitHub/icon/` + `GitHub/icon/*` + `!GitHub/icon/icon.ico`; `icon.ico` из корня удалён
  (Заказчик; удаление зафиксировано коммитом §20).
* **Проверено:** `test\_check20.py` — **141/141**; `test\_smoke20.py` — **72/72**;
  `build_exe.py --dry-run --no-pause` — 2 цели + `--icon "<корень>\GitHub\icon\icon.ico"`,
  `OUT\`/`build\` не созданы. Тесты удалены.
* **Память:** `project-map.md`, `backlog.md`, `changelog.md` (+`changelog_arch.md` — §15
  и §16 дословно), `requirements-audit.md` §5.19. Коммит §20; `old\`, `test\` не в коммите.

> В `changelog_arch.md` перенесена дословно запись «17.12.2026 — §18: лаунчер `launcher.pyw`
> (tkinter), предупреждение в `main.pyw`, иконка PNG→ICO (B31, B32)» (§19+§17 — лимит 12 КБ);
> В `changelog_arch.md` перенесены дословно: «17.12.2026 — §15: аудит стартового пакета
> (exe / GitHub / лаунчер) + план §16–§19» и «17.12.2026 — §16: уборка корня, пакет
> `deployer\`, сборщик `build_exe.py` + `build.bat` (B29 частично)» (§20 — лимит 12 КБ);
> «17.12.2026 — §12: анализ сцены .max
> (3dsmaxbatch.exe) и вкладка «Проверка работоспособности» (B18 закрыта)» (§18 — лимит 12 КБ);
> «17.12.2026 — §11: окружение 3ds Max —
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
