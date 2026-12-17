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

> В `changelog_arch.md` перенесены дословно: «17.12.2026 — §12: анализ сцены .max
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
