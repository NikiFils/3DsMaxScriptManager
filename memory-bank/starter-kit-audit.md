# Аудит стартового пакета на изучение (§15, 17.12.2026)

> Источник: `стартовый пакет на изучение\` — **только чтение** (48 файлов, 373 235 Б,
> SHA-256 свода `6222eee2cb9b…`; см. `_exchange\report.md` §3). Не часть кода проекта,
> в git не коммитится (добавлен в `.gitignore`). Значения `.env`/токенов не выводились:
> только факт наличия и имена ключей.

## 1. Состав пакета (что где)

| Папка | Что это | Файлов | Габарит |
|---|---|---|---|
| `_exe\` | сборка Python-проекта в один `.exe` (PyInstaller), кит версии 1.0 | 7 | 71 КБ |
| `_github-kit\` | GitHub: токен/`gh`, скриншоты экрана и окон, иконки, шаблоны CI | 17 | 89 КБ |
| `_Starter-kit\` | скелет проекта: правила, шаблоны памяти, `templates\`, промпт Архитектору | 21 | 98 КБ |
| `wrk\` | верстак набора (история и заметки) — **в проекты не копируется** | 2 | 6 КБ |
| `примеры из других программ\` | лаунчеры ArtFlow и PixForge, сборщик PixForge, `.spec` | 4 | 115 КБ |

Текстовые файлы прочитаны целиком (код — по структуре и ключевым функциям), бинарных в
пакете нет; скрытые (`.clinerules`, `.gitignore`, `.env`, `.env.example`, `.gitkeep`)
прочитаны, кроме значения `.env`.

## 2. `_exe\` — сборщик `.exe` (kit `build_exe.py`, 972 стр.)

`build_exe.py` (45 346 Б, шапка «версия 1.0») — универсальный: проектных имён внутри нет.

* **Корень проекта:** `--root` → env `STARTERKIT_PROJECT_ROOT` → родитель папки кита
  (`_exe`, `exe`, `build_kit`, `_build-kit`, `_build_kit`) → папка скрипта.
* **Точки входа:** в корне (не рекурсивно) сначала `*.pyw`, если их нет — `*.py`;
  не считаются: `build_exe.py`, `setup.py`, `conftest.py`, `conf.py`, `noxfile.py`,
  `test_*`, `check_*`, `_*`, `*_test.py`, `*_check.py`. Файл с `launcher`/`launch` в
  имени — лончер, собирается отдельным `<Имя>_launcher.exe`. Главный app из нескольких:
  имя = имя папки → начало имени папки → самый большой файл.
* **Имя `.exe`:** `safe_filename(имя папки)`: пробелы/знаки → `_`
  («3Ds Max Script Manager» → `3Ds_Max_Script_Manager.exe`); перекрывается `--name`.
* **Консоль:** `.pyw` → `--windowed`; `.py` → `--windowed`, если в AST есть импорт из
  `GUI_MODULES` (tkinter, customtkinter, flet, PySide2/6, PyQt5/6, wx, kivy, pygame,
  dearpygui, toga, pystray, webview), иначе `--console`.
* **`--hidden-import`:** сторонние модули, реально импортируемые точкой входа (разбор
  `ast`, без stdlib и локальных модулей, только установленные) + `COMMON_HIDDEN_IMPORTS`
  (`pillow_heif`, `pillow_avif`, `pyheif`, `openpyxl`, `fitz`, `gspread`, `tkinter`,
  `certifi`, `charset_normalizer`), если имя встречается в тексте входа и модуль стоит.
* **Flet 1.x:** при импорте `flet` — `--collect-all flet/flet_desktop/flet_web`,
  `--hidden-import flet.fastapi`; версии трёх пакетов только проверяются и печатаются.
* **Иконка:** `--icon` (путь от корня проекта) → иначе поиск: корень проекта
  (`<Имя>.ico`, `icon.ico`, `app.ico`, `logo.ico`) → `_github-kit\icon\`; не нашёл — молча
  собирает без иконки; при явном `--icon` без файла — `[ВНИМАНИЕ] Иконка не найдена…`.
* **Команда:** `python -m PyInstaller --noconfirm --clean --onefile --windowed --name X
  [--collect-all …] [--hidden-import …] [--icon …] --distpath <root>\OUT
  --workpath <root>\build\temp --specpath <root>\build\spec <точка входа>`.
* **Лог:** `OUT\build.log` (UTF-8; усечён при старте, потом дописывается вывод
  PyInstaller и команды). Консоль — шаги `[1/5]`…`[5/5]`.
* **Ошибка `3221225786` / `0xC0000142`:** один автоматический повтор с «чистым»
  окружением (`child_env()`: без `PYTHONHOME`/`PYTHONPATH`, `PYTHONUTF8=1`).
* **Python:** `MIN_PYTHON = (3, 10)`; старше порога — сам перезапускается на `py -3`,
  `py -3.13` … `py -3.10` (метка `STARTERKIT_BUILD_RELAUNCHED` от зацикливания).
  **`pip install` внутри сборщика нет ни одного** (зависимости ставит человек).
* **Ключи:** `--root`, `--script` (можно несколько, отключает автопоиск), `--name`,
  `--only app|launcher|both`, `--onedir`, `--windowed`/`--console`, `--icon`,
  `--hidden-import` (×N), `--collect-all` (×N), `--clean-all`, `--dry-run` (ничего не
  создаёт — ни `OUT\`, ни `build\`, ни лога), `--no-pause` (для CI), `--no-install`
  (устарел, ни на что не влияет).
* **Чего у сборщика НЕТ: `--add-data` / `--collect-data`.** Файл-данные проекта в `.exe`
  не попадают — для нашего `system_requirements.json` это надо решать в §16 (см. §7).
* Обёртки: `build_exe.bat`, `build_exe.ps1` — намеренно латиницей (cmd/PowerShell 5.1
  ломают кириллицу), ищут `py -3` → `python`, пробрасывают аргументы.
* `requirements.txt` — `pyinstaller` (+ `flet`/`flet-desktop`/`flet-web` для Flet).
* `README.md` — инструкция, «Известные проблемы» (зависание на pip, `flet_web` и
  `0xC0000142`, `ModuleNotFoundError`/hidden-import, код `3221225786`), раздел `[ДЛЯ ИИ]`
  (8 правил: только этот сборщик, не добавлять pip, не хардкодить имена, `--dry-run`
  перед сборкой, читать `OUT\build.log`, проверять запуск `.exe`).
* `.clinerules` — 6 правил + доп.: `*.spec`/`OUT/`/`build/`/`dist/` в git не идут;
  версию в шапке `build_exe.py` меняет только Заказчик.

## 3. `_github-kit\` — GitHub: токен, `gh`, скриншоты, иконки, CI

* **`github_config.py` (149 стр., в git не идёт).** `_load_dotenv()` читает `.env` рядом
  (формат `KEY=VALUE`, комментарии/пустые строки пропускаются, кавычки снимаются,
  заданные переменные окружения не перетираются). `GITHUB_TOKEN` = окружение или
  плейсхолдер `ВАШ_ТОКЕН_ЗДЕСЬ`; `TOKEN_ENV_VAR = "GH_TOKEN"` (gh читает токен из
  окружения, файл настроек пользователя не меняется); `GH_ENCODING = "utf-8"`.
  Помощники: `masked()` (`ghp_****p6HS` — только для логов/отчётов),
  `token_is_placeholder()`, `env_with_token()`, `run_gh(*args, check=True)` — при
  плейсхолдере `gh` **не запускается** (печатает «Токен не задан. Впишите реальный токен
  в .env.» и возвращает код 1), `check_auth()` (`gh auth status`), `__main__` — проверка
  авторизации без печати токена.
* **`.env`** — есть (84 Б), ключ только `REMOTE_PC_MCP_TOKEN`; `GITHUB_TOKEN` не задан
  (значения не выводились). **`.env.example`** — `GITHUB_TOKEN`, `REMOTE_PC_MCP_TOKEN`,
  опц. `SCREENSHOT_DIR`, `STARTERKIT_PROJECT_ROOT`.
* **`screenshot.py` (177 стр.)** — снимок всего экрана (Pillow/`ImageGrab`): `--dir`,
  `--out`, `--delay`, `--all-monitors`, `--monitor N` (WinAPI), `--region X Y Ш В`;
  по умолчанию `<корень>\screenshots`; файл не перезаписывается (`_2`, `_3`); код 2 —
  нет Pillow.
* **`screenshot_window.py` (363 стр., 17.6 КБ)** — снимок **одного окна** (Win32
  `PrintWindow`, пакет `uppercut-windows-window-capture`, только ctypes): окно не
  активируется, снимать можно фоном; `--list [заголовок]`, `--client` (без рамки),
  `--out`/`--dir`, `--delay`, `--restore`, `--timeout`, `--match substring|exact|glob|regex`,
  `--class-name`/`--pid`/`--hwnd`, `--first`, `--max-width`, `--fallback bitblt|screen|none`,
  `--no-full-content`, `--no-crop-to-frame`; коды 0/1/2/3; после `--restore` пауза 1.5 с.
* **`icon\`** (`README.md`, `.gitkeep`) — иконки кладёт Заказчик: `icon.ico` или
  `<ИмяПроекта>.ico` (16/32/48/256 px); ИИ иконки не рисует и PNG в ICO не конвертирует.
* **`screenshots\.gitkeep`** — папка есть всегда; в `.gitignore` не добавляется.
* **`templates\`** — `gitignore.template` (секреты, `*.exe`/`OUT/`/`build/`/`dist/`, мусор,
  `node_modules/`, `venv/`, `__pycache__/`), `python-ci.yml` (ubuntu, Python 3.12,
  `pip install -r requirements.txt`, `pytest` только если найден `test_*.py` — иначе
  шаг пропускается), `node-ci.yml`, `cpp-ci.yml`, `generic-ci.yml`.
* **`README.md` (30 КБ)** — полный порядок: токен/авторизация, скриншоты (MCP
  `remote-pc-mcp` или скрипты), иконки, выкладка кода, выкладка `.exe` **только**
  `gh release create` (никогда `git add`), требования (gh 2.105.0, Python 3.15.2,
  Pillow 13.0.0), `[ДЛЯ ИИ]` 9 правил.
* **`INSTRUCTIONS_FOR_CLINE.md`** (10 правил + команды), **`INSTRUCTIONS_FOR_DEEPSEEK.md`**
  (как Архитектор ставит задачи на GitHub/скриншоты, 12 КБ), **`.clinerules`**
  (структура + 9 правил), `.gitignore`, `requirements.txt` (`pillow`,
  `uppercut-windows-window-capture`).

## 4. `_Starter-kit\` и `wrk\`

* `_Starter-kit\.clinerules\workflow.md` (12.8 КБ) — версия правил из набора; наш
  `.clinerules\workflow.md` другой (SHA не совпадает): в проекте он новее — добавлен
  раздел «Архив `old\` — только чтение» и др. **Не перезаписывать.**
* `_Starter-kit\memory-bank\*_template.md` — 5 шаблонов (backlog, backlog_arch,
  backlog_frozen, changelog, project-map): в проекте их нет (рабочие копии созданы в §1
  и шаблоны удалены Заказчиком при переносе) — брать нечего.
* `_Starter-kit\templates\` (4 `.py` + `README.md`) — **SHA-256 совпадает** с нашими
  `templates\` (все 5 файлов: `about`, `app_meta`, `help`, `cli_output`, `README`).
* `_Starter-kit\_exchange\task.md`, `report_template.md`, `.gitignore`, `README.md`,
  `Стартовый текст для разговорного чата.txt` (промпт Архитектору: роли, 4 секции
  задачи, цикл, правила) — справочное, в проекте уже есть своё.
* `wrk\README.md` + `CHANGELOG.md` — верстак набора: как копировать `_exe`/`_github-kit`/
  `_Starter-kit` в проект, запуск проверок с `py -3 -B`, история набора (последняя
  запись 11.12.2026). **В проекты не копируется.**

## 5. Примеры из других программ: как делали лаунчеры и сборку

**Общее у двух лаунчеров** (`ArtFlow_launcher.pyw` 923 стр. и `PixForge_launcher.pyw`
958 стр. — почти один код):

* одна программа-лаунчер = установщик зависимостей. Читает список библиотек **из кода
  приложения** через `ast` (переменная `REQUIRED_PACKAGES`, формат
  `(import_name, pip_name, описание, обязательность)`), поэтому новая библиотека
  подхватывается без правки лаунчера; запасные источники — `requirements.txt` и
  встроенный `FALLBACK_PACKAGES`.
* поиск приложения: сначала папка лаунчера (`BASE`, в собранном `.exe` — папка `sys.executable`),
  затем родительская (собранный `OUT\<Имя>_launcher.exe` лежит в `OUT\`, исходники — в
  корне проекта).
* проверка «уже стоит»: в исходниках — `importlib.util.find_spec`; внутри собранного
  `.exe` — запрос к внешнему Python (`probe_installed`); `python_executable()` ищет
  `py -3`/`python` в PATH.
* установка — `pip install --user --upgrade <pkg>` построчно, лог в `<имя>_pip.log`,
  неустановившиеся пакеты запоминаются в `<имя>_skip_install.json`, чтобы не пробовать
  их каждый запуск (пример: `pillow-avif-plugin` под Python 3.15 — нет wheel).
* GUI — **tkinter** (стандартная библиотека; окно `LauncherWindow`: таблица
  «Пакет / Назначение / Версия / Состояние», кнопки «Проверить», «Установить»,
  «Закрыть», флажок «Повторить и «неустановимые»», журнал `ScrolledText`, зелёная
  плашка «Все зависимости установлены!»); работа — в потоке, обмен через `queue.Queue`.
* CLI-режимы: `--check`, `--install`/`--no-gui`, `--write-requirements` (+ `--force`),
  `--retry-all`, `--help`; при отказе tkinter — `MessageBoxW` через `ctypes`.
* **разница:** `PixForge_launcher` дополнительно умеет `launch_target()` — кнопка
  «Запустить» (`pythonw.exe <Имя>.pyw` или собранный `<Имя>.exe`); у ArtFlow кнопки
  «Запустить» нет намеренно (только установка). Все `.pyw` начинаются с
  `# -*- coding: utf-8 -*-` (не shebang): Windows-лаунчер уходит по shebang на
  Store-alias `python3.exe` → «Отказано в доступе».
* **`примеры…\build_exe.py` (586 стр.)** — проектный сборщик PixForge: жёсткий
  `REQUIRED_PYTHON=(3,15)` + автоперезапуск через `py -3.15`, две цели
  (`PixForge.pyw` → `OUT\PixForge.exe`, `PixForge_launcher.pyw` →
  `OUT\PixForge_launcher.exe`), `APP_HIDDEN_IMPORTS` (`flet.fastapi`, `pillow_heif`,
  `pillow_avif`, `openpyxl`, `fitz`, `gspread`), `LAUNCHER_HIDDEN_IMPORTS=("tkinter",)`,
  `--collect-all flet/flet_desktop/flet_web`, иконка из корня или `icon\`, лог
  `OUT\build.log`, тот же повтор при `0xC0000142`. По сути — ранняя версия kit-сборщика
  с зашитыми именами проекта.
* **`ArtFlow_launcher.spec` (57 стр.)** — ручной PyInstaller spec для лончера:
  `console=False`, `hiddenimports=['tkinter']` (ленивый импорт внутри
  `LauncherWindow.__init__`), `pathex=[SPECPATH]`, `exe name='ArtFlow_launcher'`;
  комментарий: приложение внутрь не упаковывается — `.exe` лончера остаётся маленьким.

## 6. Варианты для нашего проекта (≥ 3 на каждую цель) и выбор

**Сборка `.exe` в `OUT\`:**
| Вариант | Суть | Оценка |
|---|---|---|
| **A (выбран)** | скопировать `_exe\` из набора целиком и собрать `py -3 _exe\build_exe.py` | готовый, проверенный на других проектах путь: автопоиск `main.pyw`, `--windowed`, hidden-import (PySide6, psutil — из AST), `--dry-run`, лог `OUT\build.log`, повтор при `0xC0000142`; своего кода — ноль |
| B | свой сборщик по образцу `примеры…\build_exe.py` | дублирование; жёсткие имена и версии Python; поддерживать самим |
| C | ручные вызовы `pyinstaller`/свой `.spec` | легко забыть hidden-import/плагины Qt; правило кита прямо запрещает обход `build_exe.py` |
| D | сборка релиза в GitHub Actions (windows-runner) | долго, секреты, интернет; для 1.0 не нужно — `.exe` собирается локально |

**Выкладка на GitHub (`GitHub\`):**
| Вариант | Суть | Оценка |
|---|---|---|
| **A (выбран)** | копия `_github-kit\` в проект: `github_config.py` берёт токен из окружения/`.env` → `GH_TOKEN`, релиз — `gh release create v1.0.0 "OUT\…exe" --generate-notes`, код — `git push`, репозиторий — `gh repo create <Имя> --private --source . --remote origin --push` | токен не светится, `.exe` не попадает в git, всё уже описано и проверено (gh 2.105.0) |
| B | `git remote add https://<token>@github.com/…` | токен в `.git/config` и в истории команд — запрещено правилами |
| C | REST API GitHub через `urllib`/`requests` | больше своего кода, те же ошибки авторизации, новые зависимости |
| D | выкладывать `.exe` в git | ломает лимит 100 МБ и историю — запрещено |

**Лаунчер (установка баз/библиотек):**
| Вариант | Суть | Оценка |
|---|---|---|
| **A (выбран)** | отдельная программа `3DSM_launcher.pyw` (tkinter) по образцам ArtFlow/PixForge: `REQUIRED_PACKAGES` в `main.pyw` через `ast` → проверка → `pip install --user --upgrade`; окно + CLI (`--check`/`--install`), лог, skip-файл; собирается тем же `build_exe.py` как `<Имя>_launcher.exe` | работает, когда PySide6/psutil ещё **не** стоят (tkinter — часть Python), 0 новых зависимостей, код-образец уже есть; имя файла с `launcher` kit-сборщик распознаёт сам |
| B | лаунчер на PySide6 | бессмысленно: чтобы показать окно, нужен установленный PySide6 — как раз то, чего может не быть |
| C | `.bat`/`.ps1` | нет окна и прогресса; политика машины может запрещать `.bat` (сказано в `_exe\README.md`); PowerShell 5.1 ломает кириллицу без BOM |
| D | только предупреждение в `main.pyw`, без лаунчера | уже есть `_module_present`/`_fail_missing_module` (§3), но сам поставить пакеты не может (UAC + `.pyw` без консоли); остаётся как дополнение — §19 |

**Рекомендация:** A + A + A; лаунчер — tkinter-образец (без кнопки «Запустить» или с
ней — решение Заказчика), имя `3DSM_launcher.pyw` (в имени есть `launcher`).

## 7. Карта «что откуда брать»

| Наш шаг | Откуда | Что именно | Нюанс |
|---|---|---|---|
| §16 сборка `.exe` | `_exe\` | папку **целиком** → `<проект>\_exe\` (`build_exe.py`, `.bat`, `.ps1`, `README.md`, `requirements.txt`, `.clinerules`, `.gitignore`) | имя `_exe` не менять — по нему сборщик понимает, что корень проекта — родитель; `.bat` на машине может быть запрещён политикой → запускать `py -3 _exe\build_exe.py` |
| §17 выкладка | `_github-kit\` | папку целиком, **без `.env`** (там чужой `REMOTE_PC_MCP_TOKEN` — не переносить; образец `.env.example` скопировать как `.env`, Заказчик впишет свой `GITHUB_TOKEN`) | `github_config.py` в `.gitignore` уже есть; `GitHub\` убрать из `.gitignore`, если логика выкладки будет в нём; в `.gitignore` добавить `*.spec`; `screenshots\` в `.gitignore` не добавлять |
| §17 CI | `_github-kit\templates\python-ci.yml` | → `.github\workflows\python-ci.yml` | наши тесты — `test\_check*.py` (в `test\`, gitignored) → шаг `pytest` будет пропущен; решить, нужен ли CI вообще |
| §17 скриншоты | `_github-kit\screenshot.py`, `screenshot_window.py` | скрипты из набора; Pillow и `uppercut-windows-window-capture` уже установлены | файлы → `screenshots\` (сейчас пустая); снимать все вкладки/диалоги, не 1–2 кадра |
| §16/§17 иконка | `_github-kit\icon\` | пуст (только `README.md`) → `.exe` без иконки | попросить Заказчика положить `icon.ico` или `3Ds_Max_Script_Manager.ico`; ИИ не рисует |
| §18 лаунчер | `примеры из других программ\` | брать **идею и структуру** (tkinter + `ast`-список + pip + skip-файл + CLI), код писать свой под `3DSM`, без проектных имён ArtFlow/PixForge | имя файла с `launcher` в корне → kit-сборщик сам сделает второй `.exe`; в `main.pyw` завести `REQUIRED_PACKAGES` (его читает лаунчер) |
| §19 предупреждение | `main.pyw:30–55` | уже есть `_module_present`/`_fail_missing_module` (PySide6, psutil) — дополнить текстом «запустите лаунчер» и проверкой его наличия | `run_as_admin()` уже после проверок (§3) — порядок не ломать |
| `_Starter-kit\` | — | брать нечего: `templates\*` и `.gitignore`-правила у нас уже есть (SHA совпал), `workflow.md` в проекте новее | не копировать, не перезаписывать |
| `wrk\` | — | не копируется | — |

## 8. Проверка фактов (17.12.2026, только чтение)

| Что | Результат |
|---|---|
| Python `py -3` | 3.15.2 (`C:\Python315\python.exe`) |
| `pyinstaller` в 3.15.2 | **есть**, 6.22.3 (`pip show pyinstaller`, код 0) |
| `PySide6` / `psutil` | 6.12.1 / 7.2.2 (в том же интерпретаторе) |
| `gh` CLI | **есть**, `C:\Program Files\GitHub CLI\gh.EXE`, 2.105.0 |
| Авторизация `gh` | `gh auth status` → `Logged in to github.com account NikiFils (keyring)`, active account: true; токен не печатался |
| `git` | есть (`C:\Program Files\Git\cmd\git.EXE`); remote — **нет** (`git remote -v` пусто); ветка `master` |
| Скриншоты | Pillow импортируется (есть); `uppercut-windows-window-capture` установлен |
| `_github-kit\.env` | файл есть (84 Б), ключ только `REMOTE_PC_MCP_TOKEN`; `GITHUB_TOKEN` не задан → `github_config.run_gh()` вернёт «Токен не задан»; `gh` при этом уже авторизован через keyring |
| Целостность пакета | 48 файлов / 373 235 Б / SHA-256 свода `6222eee2cb9b…` — до и после аудита совпал (`.env` не изменялся, ничего не запускалось) |

## 9. Риски и что решить в §16–§19

1. **Данные в `.exe`.** `system_estimate.REQUIREMENTS_FILE =
   Path(__file__).resolve().parent / "system_requirements.json"` (в onefile `__file__` —
   внутри `_MEIPASS`), а у kit-сборщика **нет `--add-data`** → без решения оценка системы
   в `.exe` скажет «нет данных». Варианты: (a) **рекомендуется** — в скопированном
   `_exe\build_exe.py` автоматически добавлять `--add-data "<корень>\*.json;."` для
   JSON-файлов корня (универсально, без имён проекта); (b) сложить справочник в
   python-модуль (генерировать при сборке); (c) смириться с «нет данных» в `.exe`.
2. **Имя `.exe`:** `3Ds_Max_Script_Manager.exe` (из имени папки) или `--name 3DSM` —
   выбрать в §16.
3. **PySide6 в `.exe`:** hidden-import берётся из AST (`PySide6`, `psutil`), плагины Qt
   собирает hook PyInstaller — обязательно проверить запуск собранного `.exe` (окно,
   5 вкладок), а не только код возврата сборки.
4. **Иконки нет** — `.exe` будет без неё; решение Заказчика (положить `.ico`).
5. **CI:** шаблон `python-ci.yml` ищет `test_*.py`; наши тесты — `test\_check*.py`
   (папка `test\` в `.gitignore`) → шаг тестов будет пропущен. Либо не добавлять CI,
   либо описать в задаче.
6. **Токен:** `.env` в проекте пока нет и `GITHUB_TOKEN` в окружении не задан;
   `run_gh()` без него не работает. Для §17: либо `gh` уже авторизован (keyring —
   работает), либо Заказчик вписывает PAT в `GitHub\.env` (в git не попадёт).
7. **`.gitignore`:** `*.spec` не закрыт (добавить), `GitHub/` закрыт (в §17 убрать,
   если он станет частью репозитория); `OUT/`, `build/`, `dist/`, `*.exe` уже есть.
8. `APP_VERSION = 1.0` не меняется; тег релиза `v1.0`/`v1.0.0` — по решению Заказчика.

## 10. План §16–§19 (подробно — `requirements-audit.md` §5.16, `backlog.md` B29–B32)

* **§16 / B29 — сборка `.exe` в `OUT\`:** копия `_exe\`, `--dry-run`, решение по (a)
  `--add-data`, `py -3 _exe\build_exe.py`, проверка запуска, лог и размер.
* **§17 / B30 — выкладка на GitHub в `GitHub\`:** копия `_github-kit\` (без `.env`),
  `GitHub\.env.example`, `.gitignore`, `gh repo create`/`push`, `gh release create`,
  скриншоты, README-картинки.
* **§18 / B31 — лаунчер `3DSM_launcher.pyw`:** tkinter-установщик зависимостей
  (`REQUIRED_PACKAGES` в `main.pyw`), окно + CLI, `--check`/`--install`, лог, skip-файл,
  сборка `*_launcher.exe`.
* **§19 / B32 — проверка окружения в `main.pyw`:** предупреждение при нехватке
  библиотек с советом запустить лаунчер (поверх существующего `_fail_missing_module`).


