# Отчёт §20 — UI-порядок: вкладки «Установка»/«Удаление», растяжение/скролл, сортировка/фильтры, футер, выбор версии, справочник 2025–2027, иконка `GitHub\icon\icon.ico`

> **Scope Warning:** изменяется > 5 файлов: `main.pyw`, `deployer\environment_scan.py`,
> `deployer\health_check.py`, `system_requirements.json`, `build_exe.py`, `launcher.pyw`,
> `.gitignore`, память (`project-map.md`, `backlog.md`, `changelog.md`, `requirements-audit.md`),
> `_exchange\report.md`. `APP_VERSION` = 1.0 не меняется; `old\`, `test\`-данные, `OUT\`,
> `screenshots\`, `стартовый пакет на изучение\` не трогаются.

## 0. Pre-flight

Трассировка: `main.pyw:759–1064` (одна вкладка «📦 Скрипты»: drop/очередь/версия/кнопки/отчёт/
`log_view.setMaximumHeight(80)`/таблица установленных; далее 4 вкладки), `:1147–1166`
(`refresh_environment_table` без фильтров), `:1258–1320` (проверка: 7 колонок, без
источника/пути), `:1363–1382` (оценка), `deployer\environment_scan.py:565–595` (нет версии),
`deployer\health_check.py:100–118,282–301` (`CheckItem` без `origin_label`/пути),
`system_requirements.json:12–133` (только 2014, 2021–2024), `build_exe.py:92–94,468–503`
(иконка: корень → `GitHub\icon`), `launcher.pyw:126–127,584–624` (`icon.ico` в корне),
`.gitignore:38` (`GitHub/` целиком в игноре), `icon.ico` в корне уже удалён Заказчиком.

Конфликты: (1) `.gitignore` не выпускает файл из игнорированной папки → `GitHub/*` +
`!GitHub/icon/` + `GitHub/icon/*` + `!GitHub/icon/icon.ico`; (2) старые тесты ждали 5 вкладок
и 2027 = None → тесты §20 свои; (3) `log_view` один → журнал остаётся один; (4) компоненты
без привязки к версии (Vantage, Deadline, Cosmos) — общие для системы, остаются в срезе
(помечается в сводке).

Варианты: журнал — (A) в каждой вкладке (2 виджета, рассинхрон) / (B) **выбран** один внизу
в `QSplitter`; срез версии — (A) фильтр источника / (B) **выбран** пост-фильтр «версия +
общие»; справочник — (A) молча копировать 2024 / (B) **выбран** 2015–2020, 2025–2027 с
`evidence: "оценка"` и пометкой «онлайн-сверка не выполнялась».

## 1. Что изменено

| Файл | Что |
|---|---|
| `main.pyw:813–845` | `QSplitter` (`main_splitter`): вкладки сверху, общий журнал снизу (stretch 4:1, min 90, без `setMaximumHeight(80)`); футер `self.footer:819` (название/код/версия/автор только из `app_meta.py`); вкладки «📥 Установка» (`:827`) и «🗑 Удаление» (`:909`) — все прежние виджеты сохранены, в «Удалении» таблица 6 колонок, «Обновить»/«Удалить выбранное» и счётчики `installed_summary`; `_stretch_table:219` (Expanding, min 140–200, прокрутка по пикселям) на всех 6 таблицах |
| `main.pyw:950–1015, 1308–1386` | «Окружение Max»: `env_version`/`env_search`/`env_kind`/`env_sort`, `refresh_max_choice_lists:1308`, `on_env_scan_changed`, `refresh_environment_table` (max_version), `apply_environment_filters:1356` |
| `main.pyw:1063–1108, 1483–1579, 212–213` | «Проверка работоспособности»: `HEALTH_COLUMNS` 8 колонок («Своё/чужое», «Где искал (путь)»), `health_version`/`health_origin`/`health_kind`/`health_sort`/`health_search`, `apply_health_filters:1489`, `run_health_check` пишет статус в кол. 6; `evidence_note:1617` — вердикт оценки показывает «требования: оценка/документация» |
| `deployer\environment_scan.py:588–641, 646` | `matches_max_version`, `filter_components`, `sort_components`, `SORT_KEYS`/`SORT_LABELS`, `SYSTEM_VERSION_LABEL`, `scan_environment(max_version=…)` (срез: компоненты версии + общие без привязки) |
| `deployer\health_check.py:150–160, 324–392` | `origin_label`/`path_label`, `ORIGIN_*`/`ORIGIN_LABELS`/`SOURCES_TEXT`, `SORT_*`, `filter_items`, `sort_items`, `collect_items(origin, kind, query, max_version)`; `format_report` — «(своё/чужое)» и «где искал» |
| `system_requirements.json` | + 2015–2020, 2025–2027 (`evidence: "оценка"`, свой `source`, `note`), `estimated_note`; 2014/2021–2024 — `документация` как было; `evidence_labels["оценка"]` уточнён |
| `build_exe.py:21–22, 92–94, 468–497` | иконка только `GitHub\icon\icon.ico` (`ICON_NAME`, `icon_path`, `find_icon`; `icon_search_dirs` удалён, в корне не ищет) |
| `launcher.pyw:126–128, 584–607` | `ICON_DIR = GitHub\icon`, `window_icon_files` → `GitHub\icon\icon.ico` |
| `.gitignore:38–42` | `GitHub/*` + `!GitHub/icon/` + `GitHub/icon/*` + `!GitHub/icon/icon.ico`; `GitHub/` целиком больше не глушится; `icon.ico` из корня — удаление в коммите |
| `main.pyw` справка | переписана: вкладки «Установка»/«Удаление», общий журнал, фильтры/сортировка, своё/чужое, лицензия `3dsmaxbatch` — не ошибка, справочник 2025–2027 — «оценка», футер |
| память | `project-map.md` (+переносы в `project-map_arch.md`), `backlog.md`, `changelog.md` (+§15/§16 в `changelog_arch.md`), `requirements-audit.md` §5.19 |

## 2. Почему так

Журнал — **один, внизу окна под `QTabWidget` в `QSplitter`**: он нужен и установке, и удалению,
и проверкам; один виджет = один поток сообщений (одновременные `log_msg` из вкладок не
рассинхронятся), не дублируется, границу тянет пользователь. «О программе»/«Справка» в
каждую вкладку не добавлялись (уже есть в меню «Справка», F1); вместо этого — футер с
автором (данные только из `app_meta.py`). Фильтр по версии Max — пост-фильтр
`matches_max_version`: компоненты без привязки к версии (Vantage, Deadline, Cosmos) — общие
для системы и остаются в срезе любой версии, о чём честно пишет сводка
«срез: 3ds Max 2024 (+ общие для системы)». Справочник: недостающие годы нельзя выдавать за
документацию — у 2015–2020 и 2025–2027 `evidence: "оценка"` и свой `source` («онлайн-сверка
не выполнялась»), вердикт показывает основание. Иконка: `GitHub\icon\icon.ico` — одно место
для сборщика и лаунчера; чтобы файл попал в git, `GitHub/` заменён на `GitHub/*` с
исключением. `APP_VERSION` не менялась.

## 3. Как проверено

* `py -3 -B test\_check20.py` (удалён) — **141/141**: срез/фильтр/сортировка окружения
  (`scan_environment(max_version=…)`), `origin_label`/`path_label`/фильтры проверки,
  2015–2020 и 2025–2027 (`evidence=оценка`), `estimate_for_max` 2025–2027/2015/2020 —
  «потянет», 2013 — «нет данных», иконка `GitHub\icon\icon.ico` в сборщике и лаунчере,
  `.gitignore`, `build_exe --dry-run` → 2 цели + `--icon "...\GitHub\icon\icon.ico"`,
  `OUT\`/`build\` не созданы, статичные проверки `main.pyw`, `APP_VERSION = 1.0`.
* `py -3 -B test\_smoke20.py` (удалён, offscreen) — **72/72**: 6 вкладок, журнал вне вкладок
  в сплиттере, футер, `Expanding`/min-высоты всех таблиц, 1000×700 и 900×620 (таблицы не
  схлопнуты), фильтр/поиск/сортировка/срез 2024 окружения (сторожевой сканер), колонки и
  фильтры проверки, «файлы не найдены» в колонке 6, вердикт 2027 «требования: оценка» и 2024
  «документация», справка.
* Чек-лист интерфейса: окна «О программе»/«Справка» собираются, литералов названия/версии/
  автора в диалогах и футере нет (только `app_meta.py`), версия `1.0` не менялась; скриншоты —
  §19/Заказчик.
* Уборка: `test\_check20.py`, `test\_smoke20.py`, `test\_out20*.txt`, `__pycache__` удалены.

## 4. Ручная проверка

1. `py -3 main.pyw` → 6 вкладок; «Установка»/«Удаление» разделены; журнал внизу тянется мышью;
   футер с автором; «Окружение Max» — версия/поиск/тип/сортировка; «Проверка» — «Своё/чужое»,
   «Где искал», фильтры; «Оценка системы» → 2027 — «требования: оценка».
2. `py -3 -B build_exe.py --dry-run --no-pause` → `--icon "...\GitHub\icon\icon.ico"` у обеих целей.
3. `git status --short` — чисто; `git ls-files GitHub` — только `GitHub/icon/icon.ico`.

## 5. Не делалось / осталось

* Фактическая сборка `.exe` и запуск — §19 (по задаче); `OUT\` пуст, `screenshots\` пуст.
* B28/B30 не трогались; `APP_VERSION` = 1.0 (меняет только Заказчик).
* Онлайн-сверка требований 2015–2020/2025–2027 не выполнялась (autodesk.com 403) — числа
  помечены «оценка», это ориентир, а не цитата документации; нужна сверка Заказчиком.

---RETURN---
STATUS: ok
CHANGED_FILES: main.pyw, deployer/environment_scan.py, deployer/health_check.py, system_requirements.json, build_exe.py, launcher.pyw, .gitignore, icon.ico (удаление из корня, Заказчик), GitHub/icon/icon.ico (в коммит), memory-bank/project-map.md, memory-bank/project-map_arch.md, memory-bank/backlog.md, memory-bank/changelog.md, memory-bank/changelog_arch.md, memory-bank/requirements-audit.md, _exchange/report.md, _exchange/task.md (текст задачи §20 от Заказчика — в коммите)
VALIDATION: test/_check20.py 141/141; test/_smoke20.py 72/72 (offscreen); build_exe --dry-run --no-pause → 2 цели + --icon "<корень>\GitHub\icon\icon.ico", OUT/ и build/ не созданы; git ls-files GitHub → только GitHub/icon/icon.ico; APP_VERSION = 1.0; лимиты памяти: backlog 5.5 КБ, changelog 11.4 КБ, project-map 12.2 КБ; тесты и __pycache__ удалены
NEXT_ACTION: §19 — фактическая сборка `py -3 build_exe.py` (проверить оба .exe и иконку из GitHub\icon\icon.ico) и скриншоты новых вкладок в screenshots\.
---END---
