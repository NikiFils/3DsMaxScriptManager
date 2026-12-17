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


> В `changelog_arch.md` перенесены дословно: «16.12.2026 — §7: контракт `Installer`,
> перенос обработчиков, B22 и B24» и «16.12.2026 — §6: детект всех версий 3ds Max,
> «Закрыть», единый термин «скрипты», аудит `main.pyw`» (§9 — лимит 12 КБ);
> «16.12.2026 — §8: полное удаление, реестр (paths/origin, атомарность), скан (B17),
> техпроверка» (§10 — лимит 12 КБ).
