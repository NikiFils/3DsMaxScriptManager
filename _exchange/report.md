# Отчёт §18 — лаунчер `launcher.pyw` (tkinter), предупреждение в `main.pyw`, иконка PNG→ICO (B31, B32)

> **Scope Warning:** создано/изменено > 5 файлов: `launcher.pyw` (новый), `icon.ico` (новый),
> `main.pyw`, `build_exe.py` (docstring), память (`project-map.md` + архивы, `backlog.md` +
> `backlog_arch.md`, `changelog.md` + `changelog_arch.md`, `requirements-audit.md`),
> `_exchange\report.md`. `APP_VERSION` = 1.0 не менялся; `OUT\` пуст (фактическая сборка —
> §19); `old\`, `test\`, `GitHub\icon\*.png`, `стартовый пакет на изучение\` не тронуты.

## 0. Pre-flight

Трассировка: `main.pyw:25–51` (`_module_present`, `_fail_missing_module`, цикл по `PySide6`,
`psutil` до импорта Qt; `run_as_admin()` — после лока экземпляра и проверок), `main.pyw:66`
(`from app_meta import …`), `build_exe.py:80–93,467–502` (цели `main.pyw` →
`3Ds_Max_Script_Manager.exe`, `launcher.pyw` → `3DSM_Launcher.exe`; `find_icon`: `--icon` →
корень → `GitHub\icon`, кандидаты `<Имя>.ico`, `icon.ico`, …), `requirements.txt:7–8`
(`PySide6>=6.6`, `psutil>=5.9`), `GitHub\icon\` — только PNG 1254×1254 RGB (без альфа-канала,
1.87 МБ), `app_meta.py` — 4 константы, `.gitignore:38` (`GitHub/` не версионируется),
образцы — `PixForge_launcher.pyw` / `ArtFlow_launcher.pyw` (tkinter, `pip --user --upgrade`,
лог, CLI `--check`/`--install`).

Конфликты: (1) `app_meta.py` в корне, лаунчер может быть в `OUT\` — статичный `import app_meta`
(попадёт в `.exe`) + запасной импорт по пути (папка лончера → родитель); (2) `GitHub/` в
`.gitignore` — `icon.ico` в **корень** (`build_exe.find_icon` ищет корень первым → иконку
находят оба `.exe`); (3) `main.pyw` уже проверял `PySide6`/`psutil` — расширено до списка из
`requirements.txt`, имена `_module_present`/`_fail_missing_module` сохранены; (4) пути — от
`__file__` / папки `.exe`, диск не зашит.

Варианты иконки: (A) `GitHub\icon\icon.ico` — папка в `.gitignore`, в клоне иконки нет;
(B) **выбран** `icon.ico` в корне — версионируется, находится первым, PNG не трогаем.
Варианты лаунчера: (A) PySide6 — сам может отсутствовать; (B) **выбран** отдельный
`launcher.pyw` на tkinter (stdlib); (C) tkinter внутри `main.pyw` — не работает без PySide6.
Проверка Python: проба `py -3` → текущий интерпретатор → `python` из PATH, первый ≥ 3.15.
«Запустить»: сначала `3Ds_Max_Script_Manager.exe` рядом с лаунчером (Python не нужен), иначе
`main.pyw` через найденный Python 3.15+; UAC лаунчер не просит — `main.pyw`/`.exe` сами
вызывают `run_as_admin()` (нет двойного запроса прав).

## 1. Что изменено

| Файл | Что |
|---|---|
| `icon.ico` (новый) | PNG→ICO через Pillow (16/32/48/64/128/256; 131 291 Б); исходный PNG в `GitHub\icon\` не удалён |
| `launcher.pyw` (новый) | tkinter-лаунчер (только stdlib, PySide6 не импортирует): заголовок `f"{APP_TITLE} Launcher"` = «3ds Max Script Manager Launcher»; Python ≥ 3.15 (`probe_python`/`choose_python`/`python_problem`), `requirements.txt` (`parse_requirements`, `spec_satisfied` ≥ > ≤ < == != ~=), `collect`/`missing_requirements`; таблица «Пакет / Требуется / Есть / Состояние» (строка Python + пакеты); кнопки «Проверить снова», «Установить недостающее» (`pip install --user --upgrade --no-input` только недостающих, лог в окно и в `logs\launcher.log`, ошибки pip не роняют), «Запустить» (`launch_plan`/`launch_app`), «О программе»/«Справка» (F1/Esc, из `app_meta.py`); значок `icon.ico` (`iconbitmap`, fallback PNG); CLI `--check`/`--install`/`--version`/`--help`; пути `__file__`/`.exe` |
| `main.pyw:1–145` | `import re`; `app_meta` поднят выше проверок; блок §18: `MIN_PYTHON`/`LAUNCHER_EXE_NAME`/`REQUIREMENTS_FILE`, `python_version_problem`, `_requirement_entries`, `missing_dependencies`, `missing_dependencies_message`, `_show_fatal` (stderr → QMessageBox → MessageBoxW с `APP_TITLE`), `_fail_missing_dependencies`, `_fail_missing_module` (обёртка), `_module_present`; на модуле — проверка Python → проверка зависимостей → `import psutil`; всё до лока/UAC. Старый `from app_meta import …` (был :66) заменён комментарием |
| `build_exe.py:21–22,92` | только docstring/комментарий: иконка `icon.ico` в корне (§18), `GitHub\icon\*.ico` — запасное место; логика не менялась |
| `memory-bank\*` | `project-map.md` (строки `launcher.pyw`, `icon.ico`, лаунчер/сборка, §10 п.8) + `project-map_arch.md` (дословно §10 п.7–8, 3 строки §4, абзац §1); `backlog.md` (B31/B32 закрыты) + `backlog_arch.md` (строки дословно); `changelog.md` (§18) + `changelog_arch.md` (§12 дословно); `requirements-audit.md` §5.18 |
| `_exchange\report.md` | этот отчёт |

## 2. Почему так

`launcher.pyw` — отдельная программа: если PySide6 нет, приложение не стартует, а лаунчер
обязан работать и на голом Python, поэтому только stdlib + tkinter (как образцы). Логика
проверки вынесена в чистые функции (`parse_requirements`, `spec_satisfied`, `collect`,
`python_problem`, `launch_plan`) — тестируются headless, без окна и без реального pip.
`icon.ico` в корне — единственное место, которое и версионируется (`.gitignore` прячет
`GitHub/`), и которое `find_icon` проверяет первым, поэтому одна иконка обслуживает оба
`.exe` и окно лаунчера. В `main.pyw` проверки стоят до импорта Qt, лока экземпляра и
`run_as_admin()`: при нехватке зависимостей сообщение показывается без UAC (Qt → MessageBoxW
→ stderr). Лаунчер прав администратора не просит — `main.pyw`/`.exe` поднимают UAC сами.
`--dry-run` — без создания `OUT\`/`build\` (фактическая сборка — §19).

## 3. Как проверено

* `py -3 -B launcher.pyw --version` → `3ds Max Script Manager 1.0 (3DSM)`; `--check` → таблица
  `Python >=3.15 3.15.2 есть`, `PySide6 >=6.6 6.12.1 есть`, `psutil >=5.9 7.2.2 есть`,
  «ИТОГ: всё на месте — можно запускать» (код 0); `--help` — код 0.
* `test\_check18.py` (удалён после прогона) — **114/114**: ICO-заголовок + размеры (Pillow) + PNG
  цел; лаунчер импортируется без PySide6/tkinter, метаданные из `app_meta.py`; разбор
  `requirements.txt` (комментарии, `-r`, `[extra]`, `==`), 14 кейсов спек-операторов; `collect`
  на подменах и на реальных пакетах; Python 3.14.6/3.15.x, `probe_python` (реальный и
  несуществующая команда), `detect_pythons`; `pip_command`, `run_pip` без реального pip
  (пустой список; несуществующий бинарь → `(False, -1)`); `launch_plan`/`app_source_path`;
  CLI `--check`/`--version`/`--help` + лог во временном `3DSM_DATA_DIR`; `main.pyw`:
  `python_version_problem((3,10,4))`, `missing_dependencies` с подменой `present` и своим
  `requirements.txt`, текст сообщения (список, `pip install -r`, `3DSM_Launcher.exe`),
  `sys.exit(1)`, порядок «проверки до `run_as_admin()`», `APP_VERSION` = 1.0; `build_exe
  --dry-run` — 2 цели + `--icon "<корень>\icon.ico"` у обеих, `OUT\`/`build\` не созданы.
* `test\_smoke18.py` (удалён) — **38/38**: окно tkinter (заголовок «3ds Max Script Manager
  Launcher»), значок `icon.ico`, колонки и 3 строки таблицы, 5 кнопок и их состояния, журнал,
  «О программе»/«Справка» открываются/закрываются (F1/Esc), сценарии «нет psutil» (кнопка
  установки включается) и «Python 3.14.6» (красная подпись, кнопки выключены), `run_app` с
  подменой `launch_app` (успех и ошибка).
* Регресс (временный скрипт, удалён): главное окно `main.pyw` offscreen — 5 вкладок,
  «О программе»/«Справка», `APP_VERSION` 1.0 — OK.
* Уборка: `_check18`, `_smoke18`, `_regress18_tmp`, `test\sdm18_*`, `__pycache__`, временные
  скрипты памяти удалены.

## 4. Ручная проверка

1. `py -3 -B launcher.pyw --check` → таблица и «ИТОГ: всё на месте».
2. `py -3 launcher.pyw` → окно «3ds Max Script Manager Launcher» с иконкой; «О программе» и
   «Справка» (F1) открываются/закрываются; «Запустить» — запускает `main.pyw` (UAC спросит
   само приложение).
3. `py -3 -B build_exe.py --dry-run --no-pause` → 2 цели и `--icon "<корень>\icon.ico"` у обеих.
4. `git status --short` — пусто; `OUT\` пуст.

## 5. Не делалось / осталось

* Фактическая сборка `.exe` и запуск `3DSM_Launcher.exe` — **§19** (по задаче), `OUT\` пуст.
* `screenshots\` не наполнялся. PNG без альфа-канала — иконка непрозрачная (как исходник).
* Маркер/лок единственного экземпляра для лаунчера не делался (задачей не требуется).
* B28, B30 не трогались; `APP_VERSION` не менялась (меняет только Заказчик).

---RETURN---
STATUS: ok
CHANGED_FILES: launcher.pyw (новый), icon.ico (новый), main.pyw, build_exe.py (docstring), memory-bank/project-map.md, memory-bank/project-map_arch.md, memory-bank/backlog.md, memory-bank/backlog_arch.md, memory-bank/changelog.md, memory-bank/changelog_arch.md, memory-bank/requirements-audit.md, _exchange/report.md, _exchange/task.md (текст задачи §18 от Заказчика — в коммите)
VALIDATION: launcher.pyw --version/--check/--help (код 0, таблица Python 3.15.2/PySide6 6.12.1/psutil 7.2.2); test\_check18.py 114/114; test\_smoke18.py 38/38 (окно tkinter, «О программе»/«Справка», сценарии «нет пакета» и «Python 3.14»); регресс main.pyw offscreen — 5 вкладок OK; build_exe.py --dry-run --no-pause → 2 цели (3Ds_Max_Script_Manager.exe, 3DSM_Launcher.exe) + --icon "<корень>\icon.ico" у обеих; OUT/ и build/ не созданы; icon.ico 131 291 Б (16/32/48/64/128/256), PNG на месте; APP_VERSION = 1.0; память в лимитах (backlog 4.8 КБ, changelog 11.6 КБ, project-map 11.9 КБ); временные файлы удалены
NEXT_ACTION: §19 — фактическая сборка `py -3 build_exe.py` (проверить запуск обоих .exe и иконку); при желании — скриншоты лаунчера в screenshots\
---END---

