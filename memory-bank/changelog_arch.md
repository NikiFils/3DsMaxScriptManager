# История изменений — архив старых записей

> Записи переносятся сюда дословно при перерасходе `changelog.md` (лимит 12 КБ).
> Архив не правится и не чистится — только пополняется. Перенос: 16.12.2026, задача §4.

## 15.12.2026 — инвентаризация проекта и создание карты

* Проведён полный аудит корня `D:\Vibe Coding projects\3D Max`: 58 файлов в 12
  папках, включая скрытые (`.clinerules`, `.gitignore`, `.env`, `.gitkeep`).
  Текстовые файлы прочитаны напрямую, бинарные `.mzp` — только метаданные и
  zip-листинг (без распаковки и декомпиляции). Непрочитанных файлов нет.
* Созданы рабочие файлы памяти из шаблонов `_Starter-kit\memory-bank\`: `project-map.md`
  (дерево до 4 уровней, описание наборов `_exe` / `_github-kit` / `_Starter-kit`,
  полный перечень 16 файлов `Скрипты в 3д Макс` с размерами, датами, назначением
  и признаком дубликата/версии, целевая платформа, раздел «Не удалось прочитать /
  подозрительное»), `changelog.md`, `backlog.md`, `backlog_arch.md`,
  `backlog_frozen.md`; создан `_exchange\report.md`.
* В `Скрипты в 3д Макс` и служебных наборах ничего не изменялось и не удалялось;
  найденные скрипты не запускались; `APP_VERSION` не менялся (в проекте его нет —
  рекомендация в отчёте).
* Побочный артефакт сессии (не проектный): IDE создала `.vscode\settings.json`
  (44 Б, `python.terminal.useEnvFile`) — отмечен в `project-map.md` §7.
* Проверено: обход `Get-ChildItem -Recurse -Force` (58 файлов + 12 папок),
  SHA-256 всех 16 файлов папки скриптов (9 `.py` уникальны; `sculptTool_v1.0.mzp`
  в корне и в `old\` — один хеш), размеры файлов памяти в пределах лимитов
  (project-map ≤ 12 КБ, backlog ≤ 8 КБ, changelog ≤ 12 КБ), временные файлы
  проверки удалены.

## 16.12.2026 — B11: окна «О программе»/«Справка», правило `old\`, аудит общего уровня (§2)

* B11 закрыта: `main.pyw` импортирует `app_meta.py`, литерала «3ds Max Deployer»
  больше нет. Заголовок главного окна — `APP_TITLE` (+ « (Администратор)», если
  `is_admin()`). Добавлены `about_text()`, `help_text()`, `InfoDialog`,
  `build_about_dialog()`, `build_help_dialog()`, методы `show_about()`/`show_help()`;
  вход — меню «Справка» главного окна (пункты «Справка» с клавишей `F1` и
  «О программе»). Логика развёртывания не менялась, `APP_VERSION` остался `1.0`.
* `main.pyw`: 866 → 969 стр., 40 127 → 45 624 Б (SHA-256 `ac85cf692891…`), CRLF/UTF-8.
* В `.clinerules\workflow.md` добавлен раздел «Архив `old\` — только чтение»: читать
  можно, изменять/удалять/перемещать/копировать без указания «взять из `old\`» — нельзя.
* `memory-bank\project-map.md` переписан: структура с `old\` (архив: 16 файлов,
  1 115 502 Б) и `test\_скрипты на тест\` (4 файла), окна «О программе»/«Справка»,
  импорт `app_meta`; прежней папки `срипты на тест\` в корне уже нет.
* Аудит общего уровня `D:\Vibe Coding projects\3D Max` (только чтение): `.vscode\`,
  `memory-bank\`, `_exe\`, `_github-kit\`, `_Starter-kit\`; `_exchange\` в общем уровне
  отсутствует. Список «можно удалить» — в `_exchange\report.md`.
* Проверено headless (PySide6 6.11.2, Python 3.14, `QT_QPA_PLATFORM=offscreen`): 10/10
  проверок — импорт метаданных, тексты окон, сборка обоих `QDialog`, заголовок окна,
  меню «Справка» с `F1`, привязка пунктов меню к окнам. SHA-256 4 файлов
  `test\_скрипты на тест\` не изменились; `old\` не изменялся; временные файлы удалены.

## 15.12.2026 — сборка проекта 3ds Max Script Manager (§1)

* Новый корень `D:\Vibe Coding projects\3D Max\3Ds Max Script Manager`: скопирован
  актуальный деплойер `…\Скрипты в 3д Макс\3D Max — копия ×7.py` → `main.pyw`
  (байт-в-байт: 40 127 Б, SHA-256 `d031b78c2839d6…`, кодировка UTF-8 и CRLF
  сохранены, код не рефакторился).
* Создан `app_meta.py` — ровно 4 строки: `APP_NAME = "3DSM"`,
  `APP_TITLE = "3ds Max Script Manager"`, `APP_AUTHOR = "NikiFils"`,
  `APP_VERSION = "1.0"` (UTF-8 без BOM, CRLF).
* Из старого корня перенесены память (`memory-bank\`: project-map, changelog,
  backlog, backlog_arch, backlog_frozen) и скелет из `_Starter-kit`:
  `.clinerules\`, `templates\`, `.gitignore`. `_exe\` и `_github-kit\` не копировались.
* `project-map.md` переписан под новый корень (имя 3ds Max Script Manager / код 3DSM,
  автор NikiFils, точка входа `main.pyw`, разделение «код деплойера (.py)» и
  «контент/примеры (.ms/.mcr/.mzp)» в `срипты на тест\`). В `backlog.md` закрыты
  B01, B02, B08 (стало `§1`), добавлена B11 (подключить окна «О программе»/«Справка»).
* Проверено: SHA-256 и размеры 4 файлов `срипты на тест\` до/после совпадают;
  `main.pyw` = исходник по SHA-256; старый корень только читался, `_exchange\task.md`
  не изменён; временные файлы проверки удалены.

> Перенесено из `changelog.md` дословно: 16.12.2026 задача §5 (лимит 12 КБ) — «16.12.2026 — B11 …»;
> 16.12.2026 задача §6 (лимит 12 КБ) — «15.12.2026 — сборка проекта … (§1)».

## 16.12.2026 — §3: причина сбоя запуска, requirements.txt, git init, аудит требований 1–7

* Причина «не запускается»: зависимости разнесены по интерпретаторам — `py -3` (3.15.2)
  без `PySide6`, `py -3.14` (3.14.6) без `psutil`; аварийная ветка `psutil` строила
  `QMessageBox` без `QApplication` (падение Qt), а `run_as_admin()` уходил в UAC до
  проверок — у `.pyw` нет консоли, ошибка не видна. Поставлен `psutil 7.2.2` в 3.14.
* `main.pyw` (969 → 994 стр., 45 624 → 46 905 Б, SHA-256 `803c61c4b0d4…`): `import importlib.util`; проверка
  зависимостей `_module_present()` / `_fail_missing_module()` до импорта Qt (сообщение +
  подсказка `"<python>" -m pip install PySide6`); `run_as_admin()` перенесён после
  проверок и импорта `app_meta`; `input()` в `__main__` — только при интерактивной
  консоли. Логика деплойера не менялась, `APP_VERSION` остался `1.0`.
* Создан `requirements.txt` (`PySide6>=6.6`, `psutil>=5.9`).
* `.gitignore` дополнен: `old/`, `test/`, `GitHub/`, `.vscode/`, `*.pyc`, `*.pyo`
  (`OUT/`, `.env`, `__pycache__/` уже были). `git init` + корневой коммит: 18 файлов,
  `old\` и `test\` не попали, `git status` чистый.
* Создан `memory-bank\requirements-audit.md`: аудит пп. 1–7 (1–4 частично, 5–7 нет) и
  5 вариантов архитектуры (A модульный монолит, B реестр обработчиков установки,
  C внешний анализатор `.max`, D ядро без Qt + CLI, E веб — отклонён).
* Память: `project-map.md` актуализирован (запуск, `requirements.txt`, `.git`,
  планируемые `OUT\`/`GitHub\`, чистка общего уровня); `backlog.md` — B03, B07, B10, B13
  закрыты, B05/B06 → `backlog_frozen.md`, B01/B02/B08/B11 → `backlog_arch.md`, заведены
  B14–B20.
* Проверено: `ast.parse` OK (994 стр., CRLF, 46 905 Б); headless-тест 14/14 (PySide6
  6.11.2, offscreen): импорт `main.pyw`, оба окна, меню, `F1`, ветка «нет модуля»;
  `py -3 main.pyw` печатает «Не найден модуль PySide6…» и выходит без UAC; SHA-256
  `test\` и состав `old\` не изменились; временный тест удалён.

> Перенесено из `changelog.md` дословно при перерасходе лимита 12 КБ (задача §7).

## 16.12.2026 — §5: Python 3.15.2 подтверждён (PySide6 6.12.1), проект переключён на `py -3`

* Окружение: `py -3` = **3.15.2** (`C:\Python315`), `PySide6 6.12.1` (user site
  `…\Roaming\Python\Python315\site-packages`, тянет Addons/Essentials/Pdf/WebEngine) +
  `psutil 7.2.2` — импортируются; резерв `py -3.14` = 3.14.6 (PySide6 6.11.2 + psutil
  7.2.2). Пакеты не ставились (установил Заказчик).
* Headless на 3.15.2 (`test\_env_check5.py`, offscreen, `py -3 -B`, временный, удалён):
  **18/18** — импорт `main.pyw`, `_module_present` (3), `about_text`/`help_text`, оба окна
  (заголовки, открытие/закрытие), заголовок «… (Администратор)», меню `['Справка',
  'О программе']`, `F1`, привязка пунктов меню, комбобокс версий. Smoke точки входа
  (`runpy`, offscreen, 5 с, `test\_smoke5.py`, удалён): окно открыто, «Не найден модуль»
  и трейсбеков нет.
* `main.pyw` не менялся (994 стр., 46 905 Б, SHA-256 `803c61c4b0d4…`), `APP_VERSION` = `1.0`.
* Переключение: `project-map.md` — основной `py -3` (3.15.2), команда `py -3 main.pyw`,
  3.14 — резерв, пометки «пока рабочий 3.14» убраны; §9/§10 актуализированы.
  `requirements.txt` — шапка: факт 3.15 (PySide6 6.12.1 + psutil 7.2.2), установка
  `py -3 -m pip install -r requirements.txt`; версии требований те же.
* Память: `backlog.md` — **B21 закрыта** (PySide6 в 3.15, headless 18/18), B12 уточнён
  (живой запуск `py -3 main.pyw` под UAC + скриншоты).
* Git: коммит §5; `old\`, `test\` в коммит не попали; `git status` чистый.

> Перенесено из `changelog.md` дословно при перерасходе лимита 12 КБ (задача §8).

## 16.12.2026 — §4: проверка Python 3.15.2 (PySide6 нет), унификация окружения

* Проверка `py -3` (3.15.2, `C:\Python315`, по умолчанию): `psutil 7.2.2` импортируется,
  **`PySide6` отсутствует** (`find_spec` → `None`, `pip show PySide6` → not found; нет ни в
  `C:\Python315\Lib\site-packages`, ни в user site). Ожидание Заказчика не подтвердилось —
  зафиксировано в отчёте; пакеты **не ставились** (запрет задачи). `pip index versions
  PySide6` для 3.15 отдаёт 6.12.1 / 6.12.0 — установка возможна.
* `py -3.14` (3.14.6): `PySide6 6.11.2` + `psutil 7.2.2` — комплект полный.
* `main.pyw` **не изменялся** (994 стр., 46 905 Б, CRLF, SHA-256 `803c61c4b0d4…`),
  `ast.parse` OK на 3.15.2 и 3.14.6. `py -3 main.pyw` → «❌ Не найден модуль PySide6…» и
  выход без UAC (штатная ветка §3). Headless-тест `test\_env_check.py` (offscreen,
  временный, удалён): 3.14.6 — **18/18** (импорт `main.pyw`, оба окна, меню «Справка»,
  `F1`, заголовок, комбобокс версий); 3.15.2 — **4/4** (ast + структура, GUI невозможен).
* `requirements.txt`: версии без изменений (`PySide6>=6.6`, `psutil>=5.9`), обновлена
  шапка — основной `py -3`, резервный `py -3.14`, факт по модулям.
* Память: `project-map.md` — основной интерпретатор **Python 3.15.2 (`py -3`)**, резервный
  3.14.6, команда запуска `py -3 main.pyw` (пока рабочий запуск — `py -3.14 main.pyw`),
  §9/§10 актуализированы; из-за лимита 12 КБ §5 (дерево `old\`) и §7 (таблица окон)
  вынесены в новый `project-map_arch.md`. `backlog.md` — заведена B21 (поставить PySide6 в
  3.15 и повторить headless), уточнена B12.
* Git: коммит §4 (проверка 3.15 + память); `old\`, `test\` в коммит не попали. Самая старая
  запись (инвентаризация 15.12.2026) дословно перенесена в новый `changelog_arch.md`.

> Перенесено из `changelog.md` дословно при перерасходе лимита 12 КБ (задача §8).

## 16.12.2026 — §7: контракт `Installer`, перенос обработчиков, B22 и B24

* Создан `installers.py` (473 стр., ядро без Qt): `Target`, `Report`, базовый `Installer`
  (`can_handle(file) -> float`, `install(file, target) -> Report`), обработчики
  `MsInstaller`, `PyInstallerFile`, `McrInstaller`, `MzpInstaller`, `PluginInstaller`,
  `UnknownInstaller`; реестр `HANDLERS`, выбор `max(confidence)` с порогом 0.5
  (`installer_for`), fallback-цепочка `install_file` (кандидаты ≥ 0.3, каждый один раз —
  в текущем наборе no-op, задел §8). `can_handle` = расширение (0.8) + содержимое
  (`macroScript`, `pymxs`, zip-листинг, `MZ`), лимит 1.0.
* `main.pyw` (1044 → 941 стр., 50 149 → 44 411 Б): `InstallWorker.run` только собирает
  файлы → `install_file` → `Report` → строки «Отчёта установки»/«Журнала»; `registry.json`
  по-прежнему пишет воркер (тип/путь — из `Report`). `_handle_mzp` — тонкая обёртка над
  `MzpInstaller` с реальным результатом (мёртвая ветка «Ошибка распаковки MZP» убрана),
  `_create_macro` и `shutil/zipfile/tempfile` из `main.pyw` удалены.
* Поведение `.ms/.mse/.py/.mcr/.mzp/.dll/.dlm` сохранено (папки, типы в отчёте,
  `registry.json`, Startup-лаунчер, уведомление Max).
* B22: zip-slip — проверка путей (`resolve()` + `parents`) до `extractall`, архив с
  выходом за целевую папку отклоняется; файлы корня `.mzp` без `install.ms`/`setup.ms` →
  `scripts` (было — корень Max); путь Startup — `scripts\Startup`.
* B24: `.mcr`-обёртка только у `MsInstaller` (`.ms/.mse`); `.py` — копия в `scripts` без
  обёртки (+строка в «Журнал»); `.dlu/.dlt/.flt` → `UnknownInstaller` (отказ, ничего не
  пишется); перезапись `.mcr` (обёртки и принесённого макроса) — предупреждение в «Журнал».
* Память: `requirements-audit.md` §5.8, `backlog.md` (B22/B24 → готово и в
  `backlog_arch.md`, B15 — частично, открыта до §8), `changelog_arch.md` — +§3,
  `project-map.md` — `installers.py`, размеры, §7.
* Проверено: `ast.parse` OK (`main.pyw` 941 стр., `installers.py` 473 стр.); headless
  `test\_check7.py` (offscreen, `py -3 -B`, временный, удалён) — **110/110**; smoke окна
  offscreen — 3 версии Max, заголовок, about/help, `APP_VERSION` = `1.0`.
* Git: коммит §7; `old\`, `test\` в коммит не попали; `git status` чистый.

## 16.12.2026 — §6: детект всех версий 3ds Max, «Закрыть», единый термин «скрипты», аудит `main.pyw`

* Детект (`MaxDetector`, `main.pyw` 994 → 1044 стр.): путь из реестра берётся и значениями
  `Location`/`Installdir` прямо в ключе версии (у `26.0` нет подключа `Setup`); внутренний
  номер → год (`_to_year`: 16.0→2014, 24.0→2022, 26.0→2024); в Uninstall, если
  `InstallLocation` без `3dsmax.exe` (AdODIS пишет `C:\Program Files\Autodesk`), пробуется
  `<InstallLocation>\3ds Max <год>`; папка пользователя — `<год> - 64bit` (с `3dsmax.ini`),
  иначе `<год>` (`_user_locale_dir`); локаль — только `^[A-Z]{3}$` (отсекает «ENU — копия»),
  приоритет `ENU`. Итог: программа видит **3ds Max 2014, 2022, 2024** (все ENU) вместо одного 2014.
* Расхождение `2014` vs `24.0`: год из `DisplayName` Uninstall против внутреннего номера
  ключа реестра (`24.0` = 3ds Max 2022).
* `InfoDialog`: подпись кнопки `Close` → «Закрыть» (оба окна).
* B14 (единый термин «скрипты»): метка «📦 Установленные скрипты», about/help («скриптов и
  плагинов» убрано, в справку добавлено определение термина), подтверждение удаления,
  уведомление Max («скрипт/скрипты»). Логика установки не менялась, `APP_VERSION` = `1.0`.
* Аудит `main.pyw`: `requirements-audit.md` §5 — карта кода, ключи реестра и пути, расширения,
  ошибки, баги B22–B26, эскиз контракта `Installer` (без реализации).
* Память: `backlog.md` — B12 и B14 закрыты, B16 уточнён, заведены B22–B26; закрытые строки
  (B03, B07, B10, B12, B13, B14, B21) дословно → `backlog_arch.md`. `changelog_arch.md` — +§1.
  `project-map.md` — детект, размер `main.pyw`, §6.
* Проверено: `ast.parse` OK (1044 стр.); headless `test\_check6.py` (offscreen, `py -3 -B`,
  временный, удалён) — **32/32**: `_to_year` (5), детект 3 версий с путями и папками,
  комбобокс `3ds Max 2024 (ENU) / 2022 (ENU) / 2014 (ENU)`, кнопка «Закрыть» в обоих окнах,
  тексты B14.
* Git: коммит §6; `old\`, `test\` в коммит не попали; `git status` чистый.

> Перенесено из `changelog.md` дословно при перерасходе лимита 12 КБ (задача §9).

## 16.12.2026 — §8: полное удаление, реестр (paths/origin, атомарность), скан (B17), техпроверка

* `installers.py` (473 → 790 стр.): в контракт добавлен `uninstall(record, targets) -> Report`;
  `InstallRecord` (старый `path` и новый `paths`); реализации `uninstall`: `MsInstaller`
  (файл + `.mcr`-обёртка), `PyInstallerFile`, `McrInstaller`, `PluginInstaller`,
  `MzpInstaller` (всё принесённое + Startup-лаунчеры `_AutoDeploy_*`), `UnknownInstaller` —
  отказ; диспетчеры `uninstall_file`/`uninstall_record`. Защита: `allowed_uninstall_roots` /
  `is_safe_uninstall_path` — удаление только внутри стандартных папок Max, корень Max
  (`3dsmax.exe`) и чужие пути не трогаются. `MzpInstaller._deploy` пишет в `Report.dest` и
  Startup-лаунчер (иначе `uninstall` его не найдёт).
* `verify_install(report, target, registry_file)` — техпроверка без Max: файлы на месте/не
  пусты/размер = исходнику, `.mcr`-обёртка, Startup-лаунчер `.mzp`, запись реестра; воркер
  при провале даёт «❌ Ошибка: проверка не пройдена: <причины>» + строку в «Журнал».
* `registry_store.py` (новый, 174 стр., без Qt): `load/save` (атомарно: tmp + `os.replace`),
  `normalize_entry` (старый формат → `paths`/`origin`), `add(paths=...)`, `remove`,
  `is_installed`, `remove_keys_for_paths`, `registry_paths`. B23: атомарность закрыта
  (мьютекс/логи — нет).
* `inventory.py` (новый, 366 стр., без Qt): скан стандартных папок Max (системные
  `scripts/plugins/macroScripts`, пользовательские `scripts/usermacros/Scripts\Startup`,
  легаси `<год>\<язык>`, пакеты `ApplicationPlugins`), стоковые `Macro_*.mcr` и `.ini/.log/.txt`
  пропускаются; `origin` = own (путь в реестре или `_AutoDeploy_*`) / foreign; `remove_foreign`
  — удаление «чужого» + поиск по имени + чистка устаревших записей реестра.
* `main.pyw` (941 → 1013 стр.): реестр через `registry_store`; воркер пишет `paths=dest` и
  вызывает `verify_install`; таблица «Установленные» — 6-я колонка «Источник» («установлено
  программой» / «вне программы (вручную)»), «🔄 Обновить» пересканирует; `delete_selected` —
  полное удаление, блокировка при запущенном Max, предупреждение для «чужого»; справка
  обновлена; `import json` убран (не использовался).
* Факт на машине: пользовательские `2014`, `2014 - 64bit`, `2022 - 64bit`, `2024`,
  `2024 - 64bit` (+ легаси `2014\ENU`, `2024\ENU`); системные `3ds Max 2014/2022/2024`;
  пакеты — `ProgramData\Autodesk\ApplicationPlugins` (16), `%APPDATA%\...\ApplicationPlugins`
  (`Scene Converter`), `Program Files\Autodesk\ApplicationPlugins` нет. Скан: 359 строк =
  15 своих + 344 «вне программы» (макросы 238, плагины 45 + 7 папок, скрипты 1 + 32 папки,
  Startup 3 + 1 папка, пакеты 17).
* Память: `requirements-audit.md` §5.9; `backlog.md` (B17 закрыта → `backlog_arch.md`, B23 —
  частично, B15 — до §9, заведена B27 в `backlog_frozen.md`); `changelog_arch.md` — +§5, §4;
  `project-map.md` — новые модули, §9/§10.
* Проверено: headless `test\_check8.py` (`py -3 -B`) — **130/130**; smoke UI offscreen
  `test\_smoke8.py` — **28/28** (таблица 359 строк, справка, блокировка при Max,
  `delete_selected`, `InstallWorker.run` с техпроверкой). Временные файлы удалены.
* Git: коммит §8; `old\`, `test\` в коммит не попали; `git status` чистый.

> Перенесено из `changelog.md` дословно при перерасходе лимита 12 КБ (задача §10).


## 16.12.2026 — §9: `.dlu/.dlt/.flt` и пакеты `ApplicationPlugins`, совместимость, drag-and-drop, B15 закрыта

* `installers.py` (790 → 936 стр.): `DluInstaller` — `.dlu/.dlt/.flt`: если рядом есть
  `PackageContents.xml` (папка файла или выше, до 3 уровней) — пакет целиком в
  `ApplicationPlugins` (`ProgramData` → `Program Files\Autodesk` → `%APPDATA%`, первая
  доступная для записи: `package_install_roots`/`choose_package_root`), иначе — в `plugins`
  выбранной версии; `registry_type` = `package` / `plugin`, в реестре путь-папка или файл;
  `uninstall` — по типу `package` или расширению (`_uninstall_handler_for` → `DluInstaller`);
  `verify_install` для `package` проверяет наличие `PackageContents.xml` в папке пакета.
  `DluInstaller` добавлен в `HANDLERS` (перед `UnknownInstaller`).
* `compat.py` (новый, 284 стр., без Qt): `read_manifest`/`find_manifest` (`SeriesMin`/
  `SeriesMax` из `<RuntimeRequirements>`, настоящие манифесты — годы `2024`), эвристика для
  `.ms/.mse` (`maxVersion() >= 26000` → 2024, упоминание «3ds Max 20XX»), общее
  предупреждение для плагина без манифеста; `check(file, version) -> CompatVerdict`
  (`level`: none/ok/warning, `message`, `source`, `series_min/max`, `log_line`).
  **Только предупреждение** — установка не блокируется.
* `maxdrop.py` (новый, 92 стр., без Qt): аудит drag-and-drop (4 варианта, в докстринге) и
  выбранный минимум — `prepare_drop_folder`: копия `.ms/.mcr/.mzp` в
  `%LOCALAPPDATA%\AutoDeploy\DropToMax`, дальше пользователь перетаскивает файл в окно Max
  сам; эмуляция броска не делается (нет надёжного способа: `.ms/.mcr` в ассоциациях —
  только `Edit`→notepad, `.mzp` — класс без команды, `.mse` — `NoOpen`, COM `Max.Application`
  отсутствует).
* `main.pyw` (1013 → 1100 стр.): `QUEUE_EXTENSIONS` (+ `.dlu/.dlt/.flt`) — фильтр файлов,
  область перетаскивания и справка; флажок «🔎 Проверять совместимость» (вкл.) → параметр
  `InstallWorker(check_compat=...)`, предупреждение идёт в «Журнал» и в «Отчёт установки»
  (`✅ Успешно ⚠️ …`); кнопка «📂 Подготовить перетаскивание в Max» (`prepare_drop_to_max`);
  справка — разделы про совместимость, `.dlu/.dlt/.flt`/`ApplicationPlugins` и перетаскивание.
* Память: `requirements-audit.md` §5.10; `backlog.md` — B15 закрыта (дословно в
  `backlog_arch.md`), заведена B28 (остальные расширения плагинов `.dlo/.dlr/.dle/.dla/.gup`);
  `changelog_arch.md` — +§7, §6 (дословно, лимит 12 КБ); `project-map.md` — новые модули.
* Проверено: headless `test\_check9.py` — **72/72**, smoke UI offscreen `test\_smoke9.py` —
  **23/23** (флажок, кнопка, отчёт с ⚠️, about/help, `InstallWorker` с/без проверки);
  реальные манифесты машины читаются (`MAXtoA_2024`, `VRay3dsMax2024`, `Curlipse 3ds Max 2024` —
  `SeriesMin/SeriesMax = 2024`). Временные файлы удалены.
* Git: коммит §9; `old\`, `test\` в коммит не попали; `git status` чистый.

> Перенесено из `changelog.md` дословно при перерасходе лимита 12 КБ (задача §11).


## 17.12.2026 — §14: второй экземпляр, логи без усечения + ротация, B25, B26 (B23/B25/B26 закрыты)

* `single_instance.py` (новый, 112 стр., без Qt): именованный мьютекс Windows `CreateMutexW`
  (`ERROR_ALREADY_EXISTS` → `already_running`), `SingleInstanceLock.acquire/release`,
  `default_name(APP_NAME)`, `show_already_running(title)` (`MessageBoxW`); `main.pyw:101–109` —
  лок до `run_as_admin()` (без UAC-каскада), сообщение и выход, `atexit` + `closeEvent`.
* `log_manager.py` (новый, 103 стр., без Qt): `data_dir()` (`3DSM_DATA_DIR` или
  `%LOCALAPPDATA%\AutoDeploy`), `log_dir()` = `…\logs`, `append` (дописывание, не усечение),
  `append_marker`/`session_marker`, `rotate` (1 МиБ × 3 копии). `clear_logs()` в `main.pyw`
  заменён на `start_log_session()`; `log_message`/`log_error` пишут через `log_manager`.
* `max_detect.py` (новый, 173 стр., без Qt), B25: `is_excluded_name` — слово-ключ по границе
  слова в имени папки/`DisplayName` (не по всему пути), `is_valid_max_root`, `drives`,
  `search_roots`, `discover_roots` (учёт `Program Files\Autodesk\…`, лог: папок проверено /
  исключено / найдено / время). `MaxDetector` использует модуль.
* `main.pyw` (1100 → 1110 стр.), B26: `InstallWorker._abort_for_running_max` — строка отчёта на
  каждый оставшийся файл, прогресс до максимума, запись в журнал «Откат не требуется: …» /
  «До прерывания ничего не установлено»; справка — логи/ротация/один экземпляр.
* Память: `requirements-audit.md` §5.11 + актуализация §5.1/§5.2; `backlog.md` — B23/B25/B26
  закрыты (дословно в `backlog_arch.md`); `project-map.md` (+ `project-map_arch.md` §8, §10).
* Проверено: headless `test\_check14.py` — **56/56**; smoke offscreen `test\_smoke14.py` —
  **54/54**; живой детект версий — 2024/2022/2014. Временные файлы удалены.
* Git: коммит §14; `old\`, `test\` в коммит не попали; `git status` чистый.

> Перенесено из `changelog.md` дословно при перерасходе лимита 12 КБ (задача §11).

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

> Перенесено из `changelog.md` дословно при перерасходе лимита 12 КБ (задача §12).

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

> Перенесено из `changelog.md` дословно при перерасходе лимита 12 КБ (задача §13).


## 17.12.2026 — §13: оценка системы под 3ds Max и под сцену (B20 закрыта)

* **Аудит источников железа (только чтение).** (A) только `platform`/`psutil` — без GPU → отказ;
  (B) WMI `Win32_VideoController` через PowerShell → медленно и внешний процесс; (C) **реестр
  Windows (`winreg`, stdlib) + `psutil` + `platform`** — **выбран**; (D) DXGI через `ctypes` →
  сложный COM. Марка CPU — `ProcessorNameString`; видеокарты —
  `…\Control\Class\{4d36e968-…}\000N`: `DriverDesc` + `HardwareInformation.qwMemorySize` (старый
  `MemorySize` — REG_DWORD, у ≥ 2 ГБ переполнен — не используется). Виртуальные адаптеры (RDP,
  зеркала, Basic Display, VMware/Parsec/AnyDesk/Citrix…) отсеиваются по имени; дубли схлопываются.
* **Факт на машине (17.12.2026):** Windows 10 (10.0.19045) 64-bit, Intel Core i7-14700KF
  (20 ядер / 28 потоков), RAM 63.8 ГБ, NVIDIA GeForce RTX 4080 SUPER 16.0 ГБ VRAM (+ 4 виртуальных
  адаптера — отсеяны), диски C: 573.5/953.2 ГБ, D: 174.9/465.8, E: 432.3/1862.9.
* `system_requirements.json` (новый, schema 1): требования Autodesk для 2014, 2021, 2022, 2023,
  2024 — ОС (сборка), RAM/рекомендуемая, CPU-порог (пометка `cores_evidence: "оценка"` — Autodesk
  число ядер не задаёт), GPU/VRAM/DirectX, диск; у каждой версии `source` и `evidence:
  документация`; общая пометка `checked_note` — онлайн-сверка не выполнена (autodesk.com 403,
  web.archive.org 429). Версии 2020 и 2025+ не добавлялись — «нет данных», без выдумок.
* `system_estimate.py` (новый, 963 стр., без Qt): `SystemInfo`/`GpuInfo`/`DiskInfo`,
  `collect_system` (подмены `gpu_entries`/`disks`/`memory`), `is_virtual_gpu`, `read_gpu_registry`,
  `gpus_from_entries`, `load_requirements`/`available_versions`/`requirements_for`,
  `estimate_for_max(version)` → `SystemEstimate` (потянет / на пределе / не потянет / нет данных;
  детали по ОС, RAM, CPU, GPU, диску «что / требуется / есть / оценка / примечание»; понимает `26.0`),
  `estimate_for_scene(scene_info)` → `SceneEstimate` (класс нагрузки по узлам 20 000/150 000 и
  тяжёлым подсистемам в именах классов; ориентир RAM 8/16/32 ГБ; нет анализа/ошибка/пустая сцена →
  «недостаточно данных»), `heavy_subsystems`, `format_system_estimate`, `format_scene_estimate`;
  оговорка «оценка, не гарантия» (`DISCLAIMER`) в каждом результате.
* `main.pyw` (1413 → 1582 стр.): пятая вкладка «🖥 Оценка системы» — строка железа, «🎯 Версия
  3ds Max» (установленные + справочник, подписи «(установлена)»/«(справочник)»), «🔄 Обновить
  железо» (`refresh_system_estimate`), «🧮 Оценить систему» (`run_system_estimate`, пересчёт при
  смене версии), вердикт и таблица 5 колонок «Параметр / Требуется / Есть / Оценка / Примечание»,
  блок «🎬 Оценка сцены» (`run_scene_estimate`, автообновление после анализа сцены), оговорка
  «оценка, не гарантия»; прежние 4 вкладки не менялись; справка — новый раздел.
* **Вердикты на машине Заказчика:** 2024 — потянет, 2022 — потянет, 2014 — потянет; 2020 — нет
  данных (версии нет в справочнике).
* Проверено: headless `test\_check13.py` — **145/145** (справочник, GPU-разбор, `collect_system`
  реальный и с подменами, вердикты ok/tight/low/unknown по каждому параметру, нет версии → «нет
  данных», оценки сцены: нет анализа / ошибка / timeout / пустая / лёгкая / средняя / тяжёлая /
  RAM 0 / недостающие плагины, отчёты, справочник не изменён, Qt не импортирован); smoke UI
  offscreen `test\_smoke13.py` — **48/48** (5 вкладок, список версий, реальное железо, сценарии
  «потянет/на пределе/не потянет/нет данных», «Обновить железо», автооценка сцены после анализа,
  справка и «О программе», `APP_VERSION` = 1.0). Временные файлы удалены.
* Память: `requirements-audit.md` §5.15 + §2 (треб. 7 — закрыто); `backlog.md` — B20 закрыта
  (дословно в `backlog_arch.md`); `changelog_arch.md` — +§11 (дословно, лимит 12 КБ);
  `project-map.md` — `system_estimate.py`, `system_requirements.json`, вкладка, проверки.
  Git: коммит §13; `old\`, `test\` в коммит не попали; `git status` чистый.

> Перенесено из `changelog.md` дословно при перерасходе лимита 12 КБ (задача §15).

> Перенесено из `changelog.md` дословно при перерасходе лимита 12 КБ (задача §18).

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

> Перенесено дословно из `changelog.md` — §23 (лимит 12 КБ).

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

> Перенесено дословно из `changelog.md` — §20 (лимит 12 КБ, задача §24).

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

## §26: перенесено из `changelog.md` (лимит 12 КБ)

## 17.12.2026 — §24: кнопки «О программе»/«Справка», две вкладки, лаунчер, `_screenshots\` → `tools\`

* **§24 A01/A02 (`main.pyw`):** две отдельные кнопки «О программе» и «Справка» в углу
  полосы вкладок сверху справа (`setCornerWidget`, `INFO_BUTTON_STYLE` — рамка, фон,
  `:hover`, курсор-рука); `InfoDialog` — одно окно с `QTabWidget` и вкладками
  «О программе» и «Справка» (`INFO_TAB_ABOUT`/`INFO_TAB_HELP`), заголовок — по активной
  вкладке; кнопки и меню «Справка» открывают нужную вкладку; футер и 6 вкладок как были.
* **§24 B01–B03 (`launcher.pyw`):** «О программе»/«Справка» — в шапке справа; заголовок
  «3ds Max Script Manager Launcher» без версии (версия — в «О программе»); кнопка
  «Запустить 3ds Max Script Manager» + подсказка `run_hint`, `disabled`, пока нет
  Python 3.15+ или пакетов (`run_ready`, `set_run_hint`, `set_busy`).
* **§24 C01:** `_screenshots\` → `tools\` (`tools\tools\*.py`); `project_root` в
  `screenshot_window.py`/`screenshot.py` понимает набор `tools`; ссылки обновлены —
  `README.md`, `.clinerules\screenshots.md`, `tools\README.md`, `tools\.clinerules\`,
  `tools\templates\task_screenshots.md`.
* **§24 D/E:** скриншоты не переснимались (`screenshots\` — 7 PNG на месте);
  `_Project-kit\wrk\CHANGELOG.md` — запись 17.12.2026 (латиница `A01`, `_github-kit`
  как есть, механизм — в `tools\`).
* **Проверено:** `test\_check24.py` — **55/55** (offscreen Qt: кнопки в углу/стиль/вкладки/
  заголовки/клики и меню; tkinter: заголовок, кнопки наверху справа, `disabled`/`normal`
  и подсказка; `project_root` для 3 раскладок; состав `tools\` и `screenshots\`);
  `tools\tools\* --help` — код 0; `build_exe.py --dry-run` — 2 цели; временные снимки в
  `%TEMP%` просмотрены и удалены, тесты удалены.
* **Память:** `project-map.md` (+`project-map_arch.md` — §1 дословно), `backlog.md`,
  `changelog.md` (+`changelog_arch.md` — §20 дословно).

## 17.12.2026 — §23: плагины `.dlo/.dlr/.dle/.dla/.gup` (B28 закрыта), скриншоты окон, онлайн-сверка справочника

* **B28 (§23 A01):** `deployer\installers.py` — `DluInstaller.EXTENSIONS` = `.dlu/.dlt/.flt` +
  `.dlo/.dlr/.dle/.dla/.gup` (`can_handle` 0.8 + 0.1 за `MZ` + 0.1 за `PackageContents.xml`;
  манифест → пакет в `ApplicationPlugins`, иначе `plugins`; реестр `plugin`/`package`);
  `compat.PLUGIN_EXTS` и `inventory.FIND_NAME_EXTS` дополнены; `main.pyw` — `QUEUE_EXTENSIONS`
  (фильтр диалога, drop, справка «Куда устанавливается»); `README.md` — список расширений.
  Существующие типы не менялись.
* **Скриншоты (§23 B01):** изучен и применён набор `стартовые скриншоты\_Screenshot-kit` — окно
  рисует Windows через `PrintWindow` (`ctypes` + Pillow); скопирован в `_screenshots\`, правила —
  `.clinerules\screenshots.md`. Сняты `screenshots\01_main_window.png` … `07_launcher.png` (главное
  окно, «Удаление», «Окружение Max», «Оценка системы», «О программе», «Справка», лаунчер); данные
  вымышленные (`C:\TestMax\...`, `IsUserAnAdmin` подменён, `3DSM_DATA_DIR` и `LOCALAPPDATA` —
  временные), реальных путей/имён пользователя в кадре нет; `README.md` — раздел «Скриншоты».
* **Онлайн-сверка (§23 C01):** `autodesk.com` и `help.autodesk.com` — HTTP 403,
  `web.archive.org` — 429 (API `archive.org/wayback/available` отвечает: снимки есть для
  2016/2018/2019/2020, страницы не отдаются) → числа не менялись, «оценка» оставлена;
  `system_requirements.json` — пометка в `checked_note`.
* **Проверено:** `test\_check23.py` — **128/128** (5 расширений: `can_handle`, `install` в
  `plugins`, пакет в `ApplicationPlugins`, `verify_install`, `uninstall`; регресс `.ms/.py/.mcr/
  .dll/.dlu/.dlt/.flt/.mzp` и неизвестного; `QUEUE_EXTENSIONS` из `main.pyw` по AST); драйвер
  съёмки — 6 снимков, `make_screens.py` — лаунчер; тесты и временные папки удалены.
* **Память:** `project-map.md` (+`project-map_arch.md` — §5–9, §2, §10 дословно), `backlog.md`
  (B28 → `backlog_arch.md`), `changelog.md` (+`changelog_arch.md` — §19+§17 дословно),
  `requirements-audit.md` §5.23. Коммит §23; `old\`, `test\` не в коммите.

> В `changelog_arch.md` перенесена дословно запись «17.12.2026 — §19+§17: сборка `.exe` в `OUT\`
> и выкладка на GitHub — релиз `v1.0` (B29, B30 закрыты)» (§23 — лимит 12 КБ);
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

## §29: перенесено из `changelog.md` (лимит 12 КБ, дословно)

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

## §29: перенесено из `changelog.md` (лимит 12 КБ, дословно) — запись §27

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


## 18.12.2026 — §29: лаунчер — мост + подсказки; B34; CI; растягиваемые колонки

* **Лаунчер — мост (§29 A01):** строка-статус «Мост 3dsmax-mcp: доступен (3ds Max 2024 ENU,
  объектов: N)» / «установлен, но 3ds Max не отвечает» / «не установлен» (`BridgeState.label`)
  и кнопка «Установить мост». Команда — официальный установщик vino3dx:
  `powershell -NoProfile -ExecutionPolicy Bypass -Command "… irm https://raw.githubusercontent.com/
  vino3dx/3dsmax-mcp/main/scripts/install.ps1 | iex"` (без `--client`/`--yes` — работает на любом
  ПК с любым набором программ); перед установкой проверка `max_running()` (tasklist) — Max
  запущен → предупреждение «Закройте 3ds Max», установка не начинается; вывод установки — в
  журнал окна и `launcher.log`; после — «перезапустите 3ds Max». Реальная установка в задаче
  не запускалась (в тестах команда подменена). Python/пакеты/«Запустить» не сломаны.
* **Подсказки (§29 A02):** лаунчер — свой `WidgetTooltip` (задержка 450 мс, показ/скрытие) на
  кнопки, таблицу, журнал, строку моста; программа — тексты через `setToolTip` (кнопки, поля,
  фильтры, таблицы, вкладки `TAB_TOOLTIPS`) + `TooltipFilter` на `QApplication`: галочка снята —
  события `QEvent.ToolTip` съедаются (ничего не всплывает, тексты и вёрстка целы). Галочка
  «Показывать подсказки» — слева от «О программе»/«Справка» в обоих окнах; настройка —
  `deployer\ui_settings.py` (`%LOCALAPPDATA%\AutoDeploy\ui_settings.json`, ключ `tooltips`).
* **B34 (§29 B01):** аудит (варианты — `requirements-audit.md` §5.29); `mcp_bridge.parse_macros`/
  `list_macros` (`macros.list()` через `execute_maxscript`, вывод в поле `output`, обрезанный
  хвост отбрасывается и помечается `truncated`); `health_check.bridge_macro_check` — макросы и
  скрипты (`MACRO_KINDS`): поиск по файлу-источнику и по имени (`.py` → обёртка `<имя>_py`) →
  «загружен» с пометкой «макрос виден в 3ds Max»; не нашли / мост недоступен — прежний статус.
* **CI (§29 C01):** `.github\workflows\ci.yml` — `syntax` (ubuntu, `ast.parse` всех `.py`/`.pyw`,
  без `old/`, `test/`, `OUT/`, `build/`) и `imports` (windows-latest, импорт `app_meta` и модулей
  `deployer\`); без тестов, сборки, pip и секретов. `README.md` — раздел «CI».
* **Колонки (§29 D01):** `configure_table_columns` + `ColumnKeeper` — `QHeaderView.Interactive`,
  `stretchLastSection`, сохранение ширин (`ui_settings.json`, ключи `report`, `installed`, `env`,
  `scene`, `health`, `estimate`) с задержкой 400 мс и при закрытии; лаунчер — ширины `Treeview`
  (`launcher_packages`); прокрутка по пикселям и растяжение §20 сохранены.
* **Файлы:** `deployer\ui_settings.py` (новый), `deployer\mcp_bridge.py`, `deployer\health_check.py`,
  `deployer\__init__.py`, `main.pyw`, `launcher.pyw`, `.github\workflows\ci.yml` (новый),
  `README.md`, память (`backlog.md`, `backlog_arch.md`, `changelog.md`, `changelog_arch.md`,
  `project-map.md`, `project-map_arch.md`, `requirements-audit.md`).
* **Проверено:** `test\_check29.py` — **130/130** (ui_settings; `parse_macros`/`list_macros` +
  `FakeBridge`; B34 `health_check` с мостом/без, `.py`→`_py`, плагины; CI YAML + компиляция
  встроенного Python; лаунчер — `BridgeState`, `probe_bridge`, команда vino3dx, `run_bridge_install`
  на безопасной команде, GUI: кнопка/статус/предупреждение о запущенном Max/лог/«перезапустите
  Max»/подсказки вкл-выкл/ширины; `main.pyw` offscreen: 6 вкладок, галочка слева от About/Help,
  фильтр подсказок съедает `ToolTip`, 6 таблиц Interactive+stretch+хранители, сохранение/применение
  ширин; регресс: `.ms` install/uninstall; живой мост Макса — `list_macros` отдал список). Временные
  файлы и тест удалены; `APP_VERSION` 1.0 не менялась.

> Перенесено дословно из `changelog.md` (§32 — лимит 12 КБ).

## 18.12.2026 — §30+§28: шапка/меню/подсказки/лаунчер → скриншоты, пересборка `.exe`, релиз `v1.0`

* **Меню убрано (§30 A01):** левое меню `QMenuBar` «Справка» удалено; «О программе»/«Справка» —
  только кнопками справа; `F1` сохранён (`QAction` на окне с `QKeySequence("F1")`, без полосы меню).
* **Шапка — две строки (§30 A02):** верхняя — галочка «Показывать подсказки» + «О программе» +
  «Справка» (справа), нижняя — полоса 6 вкладок на всю ширину (`setCornerWidget` не используется);
  на 1000×700 и 900×620 «Оценка системы» видна целиком.
* **Подсказки по делу (§30 A03):** убраны дубли-повторы («Установить», «О программе», «Справка»,
  «Обновить», «Выбрать все», подписи таблиц/строк); оставлены/переписаны содержательные:
  «Блок если Max запущен» («Не даёт установить/удалить, пока открыт 3ds Max (файлы могут быть
  заняты)»), «Проверять совместимость» («Предупреждать, если скрипт заявлен под другую версию
  (не блокирует установку)»), «Подготовить перетаскивание в Max» («Скопировать файлы в папку и
  открыть её — перетащите в окно Max вручную»), вкладка «Оценка системы» («оценка по справочнику,
  не гарантия»), фильтры/сортировка/поиск (на «Проверке» добавлен поиск); в лаунчере — то же
  («Установить мост»: «Необязательно. Ставит 3dsmax-mcp (vino3dx)… Перед установкой закройте
  3ds Max.»).
* **Лаунчер — мост (§30 A04):** `BridgeState.label` коротко («доступен (3ds Max 2024 ENU,
  объектов: 0)» / «установлен · 3ds Max не запущен» / «не установлен»), новый `BridgeState.hint` —
  пояснение под строкой мелким серым («необязателен · что даёт» / «запустите 3ds Max — тогда мост
  заработает»); в окне `bridge_hint`, `refresh_bridge` обновляет обе строки; справка обновлена.
* **Скриншоты (§28 A):** `screenshots\` — 9 PNG пересняты на вымышленных данных (`C:\TestMax\…`,
  драйвер `test\_shot30.py` удалён): 6 вкладок, «О программе»/«Справка», лаунчер с новой строкой
  моста и пояснением; каждый кадр просмотрен — реальных путей/имён нет; README — шапка/подсказки/мост.
* **Сборка и релиз (§28 B/C):** `py -3 build_exe.py --no-pause` → `OUT\3Ds_Max_Script_Manager.exe`,
  `OUT\3DSM_Launcher.exe`, `OUT\build.log`; лаунчер `--check`/`--version`; `build\`/`__pycache__`
  убраны; коммит `§30+§28`, `git push`, `gh release upload v1.0 … --clobber`;
  `gh release view v1.0 --json` — 2 ассета, не draft, SHA-256 локальных = digest.
* **Проверено:** `test\_check30.py` (удалён) — **43/43**: AST, нет `menuBar`; offscreen
  `MainWindow` — 6 вкладок, corner пуст, шапка выше вкладок, дубли подсказок убраны, содержательные
  на месте, фильтр подсказок по галочке + сохранение, вкладки влезают на 1000×700 и 900×620;
  лаунчер — 3 состояния моста (строка + пояснение), `bridge_hint` в окне, дублей нет; 9 снимков;
  сборка и релиз проверены отдельно.
* **Файлы:** `main.pyw`, `launcher.pyw`, `README.md`, `screenshots\` (9 PNG),
  `OUT\*.exe` (не в git), память (`changelog.md`, `project-map.md`, `backlog.md`,
  `requirements-audit.md`), `_exchange\report.md`. `APP_VERSION` 1.0 не менялась.

## 18.12.2026 — §31: B35 (полный список макросов через файл-дамп), B36 (CI на GitHub — фикс UTF-8), `.exe`, релиз `v1.0`

* **B35 — аудит и реализация.** Причина обрезки: `mcpH_execute_maxscript` (mcp_system.ms) режет
  `output` жёстко на 32768 символах (`substring … + "\n...(truncated)"`), а `macros.list()` печатает
  ~296 КБ. Варианты: (A) `execute_maxscript` — упирается в лимит; (B) параметры/пагинация у
  `macros.list()` — их нет (`macros`: new/load/run/list/edit, `list()` возвращает `OkClass`, только
  печать); (C) `execute_python`/`list_max_classes` — не про макросы; (D) **выбран**: дамп в файл —
  MAXScript `openLog <файл> mode:"w" outputOnly:true` + `macros.list()` + `flushLog`/`closeLog`,
  Python читает файл локально (мост localhost) и удаляет; (E) чтение Listener через .NET/Win32 —
  хрупко; (F) скан папок — не «виден в Max»; (G) `read_text_file` моста (`maxChars` 200000) —
  не нужен, файл на этой же машине. Реализовано в `deployer\mcp_bridge.py`: `MACRO_DUMP_NAME`,
  `MACRO_DUMP_CODE`, `_dump_path_from_result`, `_read_dump`, `_list_macros_via_dump`; `list_macros`
  — сначала дамп (полный список, `truncated=False`), при неудаче — прежний путь по `output`
  (как §29, `truncated=True`); `BridgeUnavailable`/ошибки MAXScript — как раньше. Поведение
  `health_check.bridge_macro_check` и плагинов не менялось.
* **B36 — CI.** Оба прогона после §30+§28 — **красные**: `imports` (windows-latest) падал на
  `print("Импортировано модулей: …")` — cp1252 stdout → `UnicodeEncodeError` (в `syntax` на ubuntu
  всё зелено). Фикс: `env: PYTHONIOENCODING: utf-8` на уровне workflow + `sys.stdout.reconfigure(
  encoding="utf-8", errors="replace")` в обоих питон-шагах; импорт ядра и раньше проходил (16/16).
  Прогон после push: **50242446138** (`2d2ab18`) — `success`, оба задания зелёные (B36 закрыта).
* **Живая проверка B35:** Max 2024 ENU с мостом — `list_macros()`: **1946** макросов (1924 имени),
  `truncated=False`, файл-дамп удалён; прежний путь (`output`) — 221 строка, `truncated=True`.
* **Проверено:** `test\_check31.py` (удалён) — **35/35** (юнит: код дампа, разбор пути, полный
  список 1200 строк, fallback ×3, `BridgeUnavailable`, ошибка MAXScript; живой мост; `ci.yml`:
  `PYTHONIOENCODING`, `reconfigure` в 2 шагах, YAML, оба шага проходят под `PYTHONIOENCODING=cp1252`,
  без `reconfigure` — `UnicodeEncodeError`). `.exe` пересобраны, релиз `v1.0` перезалит (§31 C).
* **Файлы:** `deployer\mcp_bridge.py`, `.github\workflows\ci.yml`, `README.md`, память
  (`changelog.md`, `backlog.md`, `backlog_arch.md`, `project-map.md`, `project-map_arch.md`,
  `requirements-audit.md`), `_exchange\report.md`; `OUT\*.exe` (не в git).
