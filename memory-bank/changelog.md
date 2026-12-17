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
> В `changelog_arch.md` перенесена дословно запись «17.12.2026 — §20: UI-порядок — вкладки `Установка`/`Удаление`, растяжение/скролл, фильтры/сортировка, футер, справочник 2025–2027, иконка `GitHub\icon\icon.ico`» (§24 — лимит 12 КБ).
