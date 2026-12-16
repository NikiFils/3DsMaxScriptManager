# Отчёт по задаче §8 — полное удаление, реестр, скан установленного (B17), техпроверка

**Scope Warning: изменено/создано > 5 файлов** — `installers.py`, `registry_store.py` (новый),
`inventory.py` (новый), `main.pyw`, `memory-bank\*` (8), `_exchange\report.md`, коммит §8.

## 0. Pre-flight

| Проверка | Результат |
|---|---|
| `installers.py` до правок | 473 стр., 21 857 Б: `Installer` (`can_handle`/`install`), 5 обработчиков + `UnknownInstaller`, `install_file` |
| `main.pyw` до правок | 941 стр., 45 351 Б; реестр 117–151, воркер 424–495, таблица 704–721/768–778, `delete_selected` 780–808 |
| лимиты памяти | backlog 6 044 Б, changelog 11 454 Б, project-map 11 936 Б (лимит 12 288) |
| машина (факт) | user: `2014`, `2014 - 64bit`, `2022 - 64bit`, `2024`, `2024 - 64bit` (+ легаси `2014\ENU`, `2024\ENU`); sys: `3ds Max 2014/2022/2024`; пакеты: ProgramData (16), `%APPDATA%` (`Scene Converter`), `Program Files\Autodesk\ApplicationPlugins` — нет |
| `registry.json` (реальный) | 15 записей старого формата; «мусорные»: `Carve2.png`, `sculptTool_v1.0.mzp___2024` (путь = **корень Max**), `…___ручная` (`D:/ИИ/…`) |
| git | HEAD `c3a4305` (§7); ` M _exchange/task.md` (правка Заказчика); `py -3` не админ |

**Трассировка:** реестр пишут `main.pyw:129` и воркер `main.pyw:475`; удаление — только
`delete_selected` (стирал лишь запись реестра); `Report.dest` у `MzpInstaller` не содержал
Startup-лаунчер (`installers.py:384`) → `uninstall` бы его не нашёл.

**Конфликты/решения:** `add_to_registry` — `paths=result.dest`, старые записи — через
`normalize_entry`; удаление только внутри стандартных папок Max, корень Max (`3dsmax.exe`) и
чужие пути — никогда; неизвестный тип (`Carve2.png`, `mzp-archive`) → отказ, UI снимает
только запись реестра; скан — верхний уровень папок, без стоковых `Macro_*.mcr` и
`.ini/.log/.txt`, пакеты — один раз.

**Варианты:** **A (выбран)** — `registry_store.py` + `inventory.py` (без Qt) + `uninstall` /
`verify_install` в `installers.py`, `main.pyw` только связывает → headless-тесты без PySide6
и без прав админа; **B** — всё в `installers.py` (800+ стр.); **C** — всё в `main.pyw`
(тесты требуют PySide6 и обхода `run_as_admin`).

## 1. Что изменено

| Файл | Что именно |
|---|---|
| `installers.py` (473 → 790 стр.) | `InstallRecord:85`, `Installer.uninstall:121`, защиты `allowed_uninstall_roots:145` / `is_safe_uninstall_path:172` / `remove_install_path:187`; `uninstall` у всех 5 обработчиков (`Ms:312` + обёртка, `Py:372`, `Mcr:414`, `Plugin:454`, `Mzp:517` + лаунчеры) и отказ у `Unknown:646`; `HANDLERS:661`; `uninstall_file:730`, `uninstall_record:735`, `verify_install:743` |
| `registry_store.py` (новый, 174 стр.) | `load:45`, `save:55` (tmp + `os.replace`), `normalize_entry:79`, `entry_paths:101`, `registry_paths:106`, `add:120` (`paths`, `origin`), `remove:141`, `is_installed:151`, `remove_keys_for_paths:156`, `has_entry:171` |
| `inventory.py` (новый, 366 стр.) | `KIND_LABELS:35`, `Component:66`, `RemovalResult:79`, `target_locations:137`, `_collect:159`, `package_roots:189`, `scan_packages:209`, `scan_target:238`, `scan_installed:248`, `find_by_name:287`, `remove_foreign:323` |
| `main.pyw` (941 → 1013 стр.) | импорты 69–80; реестр через `registry_store` 124–139; воркер: `paths=dest` + `verify_install` 466–478; справка 553–559, 568–569; таблица 6 колонок 725–728; `_install_targets:778`, `refresh_installed_table:782`, `delete_selected:811`; лишний `import json` убран |
| `memory-bank\*` | `requirements-audit.md` §5.9; `backlog.md` (B17 → `backlog_arch.md`, B23 частично, B15 до §9); `backlog_frozen.md` (+B27 «`.py` в 3ds Max»); `changelog.md` §8 (§4, §5 → `changelog_arch.md`); `project-map.md` (§6, §7, история §4 → `project-map_arch.md`) |

## 2. Почему так

* `uninstall(record, targets)` принимает `InstallRecord`: старые записи знают только `path`
  (у `sculptTool_v1.0.mzp___2024` это **корень Max**), поэтому удаление — только внутри
  стандартных папок Max и никогда сам корень (`3dsmax.exe`).
* `registry_store.py` отдельным модулем: атомарность и старый формат тестируются headless;
  `main.pyw` только делегирует. Ключи `имя|версия` и поля `type/path/version/date` сохранены.
* Скан — верхний уровень папок (иначе 5 000+ файлов: `civilview` 5 310, V-Ray 781); стоковые
  `Macro_*.mcr`, `__pycache__`, `.ini/.log/.txt/.png` отфильтрованы; легаси `<год>\<язык>`
  учтены (2014\ENU, 2024\ENU); пакеты `ApplicationPlugins` — один раз, версия из года в имени.
* «Чужое»: `find_by_name` ищет одноимённые файлы, `<stem>.mcr` и `_AutoDeploy_*`; всё
  найденное/удалённое — в «Журнал»; устаревшие записи реестра снимаются.
* Техпроверка встроена в воркер: при провале — «Ошибка: проверка не пройдена: причина»,
  успех не засчитывается. Неизвестный тип → отказ `UnknownInstaller`, UI снимает запись.

## 3. Как проверено

* `ast.parse` OK: `main.pyw` 1013 стр. / 51 954 Б, `installers.py` 790 стр. / 38 428 Б,
  `registry_store.py` 174 стр., `inventory.py` 366 стр.; `app_meta.py` не менялся,
  `APP_VERSION` = `1.0`.
* Headless `test\_check8.py` (`py -3 -B`, удалён) — **130/130**: реестр (старый формат +
  реальный файл, 15 записей; `path → paths`, `origin`; tmp + `os.replace`; старые записи целы);
  install → `verify_install` → `uninstall` для `.ms` (скрипт + обёртка), `.py`, `.mcr`, `.dll`,
  `.mzp` (4 пути, Startup вычищен); старые записи без `paths`; путь = корень Max и путь вне
  стандартных папок не удалены; неизвестный тип → отказ; диспетчер по 5 типам; техпроверка
  ловит отсутствие файла/обёртки/записи, пустой файл, размер; скан (фильтры, стоковые
  `Macro_*`, легаси, `_AutoDeploy_*` → own, пакеты); удаление «чужого» (по имени, чистка
  реестра, rmtree, пакет целиком, защиты).
* Smoke UI offscreen `test\_smoke8.py` (удалён) — **28/28**: таблица 6 колонок («Источник»),
  скан на машине — **359 строк: 15 своих + 344 «вне программы»** (макросы 238, плагины 45 + 7
  папок, скрипты 1 + 32 папки, Startup 3 + 1 папка, пакеты 17; 2014 — 63, 2022 — 96, 2024 —
  176, без версии — 9); справка; `delete_selected` при «Max запущен» — блокировка (файлы
  целы), при «закрыт» — удалены чужой `.ms`, обёртка, своя запись; `InstallWorker.run` —
  2 успеха, `paths` в реестре; при подмене `verify_install` — «ошибка: проверка не пройдена».
* Факт на машине: пакеты — `ProgramData\Autodesk\ApplicationPlugins` (16: `MAXtoA_2024`,
  `VRay3dsMax2024`, `Curlipse 3ds Max 2014…2024`), `%APPDATA%\...\ApplicationPlugins`
  (`Scene Converter`), `Program Files\Autodesk\ApplicationPlugins` — нет. Реальные файлы не
  изменялись; временные файлы и `_tmp8_*` удалены.
* Лимиты памяти: backlog 6 297 Б, changelog 11 474 Б, project-map 12 068 Б. `test\` — только
  `_скрипты на тест\`; `old\` не тронут; `git status --short` чистый, коммит §8 (14 файлов).

## 4. Ручная проверка

1. `py -3 main.pyw` → в «Установленные скрипты» 6 колонок: сверху 15 записей реестра
   («установлено программой»), ниже — скан с пометкой «вне программы (вручную)».
2. Выбрать строку «вне программы» → «❌ Удалить выбранное»: предупреждение «вычищено может
   быть не всё…» → подтвердить → «Журнал»: «🔎 найдено путей…», «🗑 Удалено…».
   (На реальном Max не запускалось — только temp-цели.)
3. Перетащить `.ms` при закрытом Max → «✅ Успешно»; затем «Удалить выбранное» → в `scripts` и
   `usermacros` файлов нет, строки в таблице нет; «🔄 Обновить» пересканирует.

## 5. Не делалось / осталось

* `.dlu/.dlt/.flt`, drag-and-drop на окно Max, менеджер скриптов — §9 (B15 ждёт §9).
* `.py` запускается в Max как раньше (копия в `scripts`): заведена отложенная `B27`
  в `backlog_frozen.md` (Python-хост/`pymxs`/меню).
* B23 частично: атомарность реестра есть; защита от второго экземпляра и логи — в бэклоге.
* Живой запуск под UAC на реальном Max не выполнялся (Max был запущен; UI-удаление проверено
  smoke-тестом с подменой `is_max_running`).
* Скан не углубляется внутрь папок-компонентов и не смотрит прочие локали, кроме выбранной
  (`ENU`) и легаси-папки — сознательно. `APP_VERSION` не менялся (`1.0`).

---RETURN---
STATUS: ok
CHANGED_FILES: installers.py, registry_store.py (новый), inventory.py (новый), main.pyw, memory-bank/requirements-audit.md, memory-bank/backlog.md, memory-bank/backlog_arch.md, memory-bank/backlog_frozen.md, memory-bank/changelog.md, memory-bank/changelog_arch.md, memory-bank/project-map.md, memory-bank/project-map_arch.md, _exchange/report.md (+ _exchange/task.md — правка Заказчика, в коммите §8)
VALIDATION: ast.parse OK; headless test\_check8.py 130/130; smoke UI offscreen test\_smoke8.py 28/28 (скан 359 строк, блокировка при Max, delete_selected, InstallWorker + verify_install); лимиты памяти соблюдены; test\ и old\ не изменены, временные файлы удалены; git status чистый, коммит §8
NEXT_ACTION: Проверить живьём: `py -3 main.pyw` → «Установленные скрипты» (своё / «вне программы»), удалить одну чужую строку при закрытом Max
---END---
