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

> В `changelog_arch.md` перенесены дословно записи «17.12.2026 — §24: кнопки «О программе»/«Справка», две вкладки, лаунчер, `_screenshots\` → `tools\`» и «17.12.2026 — §23: плагины `.dlo/.dlr/.dle/.dla/.gup`, скриншоты окон, онлайн-сверка справочника» (§26 — лимит 12 КБ).

> В `changelog_arch.md` перенесена дословно запись «17.12.2026 — §20: UI-порядок — вкладки `Установка`/`Удаление`, растяжение/скролл, фильтры/сортировка, футер, справочник 2025–2027, иконка `GitHub\icon\icon.ico`» (§24 — лимит 12 КБ).
