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

## 17.12.2026 — §18: лаунчер `launcher.pyw` (tkinter), предупреждение в `main.pyw`, иконка PNG→ICO (B31, B32)

## 17.12.2026 — §18: лаунчер `launcher.pyw` (tkinter), предупреждение в `main.pyw`, иконка PNG→ICO (B31, B32)

* **Иконка (§18 A01):** `GitHub\icon\Иконка менеджера скриптов 3ds Max.png` (1254×1254, RGB,
  1.87 МБ, без альфа-канала) → `icon.ico` (Pillow: 16/32/48/64/128/256, 131 291 Б) в **корне**
  проекта (`.gitignore` прячет `GitHub/`; `build_exe.find_icon` ищет корень первым — иконку
  находят оба `.exe`); PNG не удалён. `build_exe.py` — только docstring (иконка подхватывается).
* **Лаунчер `launcher.pyw` (§18 A02):** tkinter, только stdlib (PySide6 не нужен): Python 3.15+
  (`py -3` → текущий → `python` из PATH; `PythonInfo`/`probe_python`/`choose_python`/
  `python_problem`), `requirements.txt` (`parse_requirements`: `Имя>=версия`, `#`, `-r`,
  `[extra]`; `spec_satisfied`: `>= <= == != ~= > <`), таблица «Пакет / Требуется / Есть /
  Состояние» (первая строка — Python), кнопки «Проверить снова», «Установить недостающее»
  (`pip install --user --upgrade --no-input` только недостающих, вывод в журнал и в
  `%LOCALAPPDATA%\AutoDeploy\logs\launcher.log`, ошибки pip не роняют), «Запустить»
  (`3Ds_Max_Script_Manager.exe` рядом → иначе `main.pyw` через найденный Python 3.15+; UAC
  не просит), «О программе»/«Справка» (F1/Esc, название/версия/автор из `app_meta.py`),
  значок окна `icon.ico`, CLI `--check`/`--install`/`--version`/`--help`, заголовок
  «3ds Max Script Manager Launcher», пути от `__file__`/`.exe`.
* **`main.pyw` (§18 A03):** до проверок поднят импорт `app_meta`; `python_version_problem`
  (Python < 3.15 → сообщение + совет лаунчера), `missing_dependencies` (PySide6, psutil +
  `requirements.txt`), `missing_dependencies_message` (список, `pip install -r`, совет
  `3DSM_Launcher.exe`/`launcher.pyw`), `_show_fatal` (stderr → QMessageBox → MessageBoxW с
  `APP_TITLE`), `_fail_missing_dependencies`/`_fail_missing_module`, `_module_present`
  сохранён; обе проверки — до импорта Qt, лока и `run_as_admin()`; логика не менялась.
* **Проверено:** `test\_check18.py` — **114/114** (иконка/размеры, лаунчер без PySide6 и
  tkinter при импорте, разбор requirements, версии/спеки, collect, Python 3.14/3.15,
  pip-команда, `run_pip` без реального pip, launch_plan, CLI, `main.pyw` — подмена версии и
  отсутствия модулей, `build_exe --dry-run`), `test\_smoke18.py` — **38/38** (окно, заголовок,
  таблица, кнопки, иконка, журнал, «О программе»/«Справка» открываются/закрываются, сценарии
  «нет psutil» и «Python 3.14», `run_app` с подменой), регресс главного окна offscreen —
  5 вкладок, «О программе»/«Справка», `1.0`. `build_exe.py --dry-run --no-pause` — **2 цели**
  + `--icon "<корень>\icon.ico"` у обеих; `OUT\`, `build\` не созданы; тесты удалены.
* Память: `project-map.md` (+архив §10/§4), `backlog.md` (B31/B32 закрыты → `backlog_arch.md`),
  `changelog.md` (+`changelog_arch.md` — §12 дословно), `requirements-audit.md` §5.18.
  Коммит §18; `old\`, `test\` не в коммите.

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
