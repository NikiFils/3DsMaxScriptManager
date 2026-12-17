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

> В `changelog_arch.md` перенесены дословно: «16.12.2026 — §7: контракт `Installer`,
> перенос обработчиков, B22 и B24» и «16.12.2026 — §6: детект всех версий 3ds Max,
> «Закрыть», единый термин «скрипты», аудит `main.pyw`» (§9 — лимит 12 КБ).
