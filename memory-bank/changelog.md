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

> В `changelog_arch.md` перенесены дословно: «15.12.2026 — инвентаризация проекта и
> создание карты» (§4), «16.12.2026 — B11 …» (§5), «15.12.2026 — сборка проекта
> 3ds Max Script Manager (§1)» (§6), «16.12.2026 — §3 …» (§7), «16.12.2026 — §5 …» и
> «16.12.2026 — §4 …» (§8) — лимит 12 КБ.
