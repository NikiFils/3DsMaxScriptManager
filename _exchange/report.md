# Отчёт §15 — Аудит стартового пакета (exe/GitHub/лаунчер) + план §16–§19

> **Scope Warning:** изменено/создано > 5 файлов — `memory-bank/starter-kit-audit.md` (новый,
> 28.9 КБ), `memory-bank/requirements-audit.md` (§5.16), `memory-bank/backlog.md` (B29–B32),
> `memory-bank/changelog.md` + `changelog_arch.md`, `memory-bank/project-map.md` +
> `project-map_arch.md`, `.gitignore`, `_exchange/report.md`. Код не менялся; `APP_VERSION`
> = 1.0; `OUT\`, `GitHub\`, `screenshots\` пусты; стартовый пакет не изменён.

## 0. Pre-flight

Трассировка: `стартовый пакет на изучение\` — 48 файлов / 373 235 Б, 5 папок (`_exe` 7,
`_github-kit` 17, `_Starter-kit` 21, `wrk` 2, `примеры из других программ` 4). Прочитаны
`_exe\build_exe.py` (972 стр.), `README.md` (19 КБ), `.clinerules`, `.bat`/`.ps1`;
`_github-kit\github_config.py` (149 стр.), `README.md` (30 КБ), `.clinerules`,
`INSTRUCTIONS_FOR_*`, `screenshot*.py`, `templates\*`, `icon\README.md`; `_Starter-kit\`
(`templates\*` — сверка SHA-256 с нашими: совпали 5/5; `workflow.md` в проекте новее);
`wrk\`; примеры — `ArtFlow_launcher.pyw` (923 стр.), `PixForge_launcher.pyw` (958),
`build_exe.py` (586), `ArtFlow_launcher.spec`. Конфликты: лимиты памяти —
`changelog.md` 12 166 Б и `project-map.md` 12 154 Б у потолка 12 288 Б, `backlog.md`
6 518 Б; поэтому **сначала** архивы (`changelog_arch.md` +§13 дословно;
`project-map_arch.md` +12 строк §4), потом сокращение и правки. Наш `.clinerules\workflow.md`
и `.gitignore` от набора отличаются — не перезаписывались. Стартовый пакет в git не
входил (`?? стартовый пакет…`) → добавлен в `.gitignore`. Варианты (по 4 на каждую цель,
сравнение — `starter-kit-audit.md` §6): сборка — (A) кит `_exe\` **выбран**, (B) свой
сборщик по образцу PixForge, (C) ручной PyInstaller/`.spec`, (D) GitHub Actions;
выкладка — (A) `_github-kit\` + `gh release create` **выбран**, (B) токен в URL remote,
(C) REST API вручную, (D) `.exe` в git; лаунчер — (A) отдельная программа на tkinter по
образцам ArtFlow/PixForge **выбран**, (B) на PySide6, (C) `.bat`/`.ps1`, (D) только
предупреждение в `main.pyw`.

## 1. Что изменено

| Файл | Что |
|---|---|
| `memory-bank\starter-kit-audit.md` (новый) | карта пакета по папкам (что за файлы, как устроены); разбор лаунчеров/сборщиков; варианты + выбор; карта «что откуда брать»; факты pyinstaller/gh/доступа; риски; план §16–§19 |
| `memory-bank\requirements-audit.md` | §5.16: аудит + план §16–§19 (B29–B32), риски, зависимости задач |
| `memory-bank\backlog.md` | B29 (§16 сборка .exe), B30 (§17 GitHub), B31 (§18 лаунчер), B32 (§19 предупреждение); B28 не тронута; 7 954 Б ≤ 8 КБ |
| `memory-bank\changelog.md` / `changelog_arch.md` | запись §15 сверху; §13 дословно → архив (9 632 Б); ссылка на архив обновлена |
| `memory-bank\project-map.md` / `project-map_arch.md` | `стартовый пакет на изучение\` (только чтение), `starter-kit-audit.md`, строка сборки `.exe`, `.gitignore`, §9, §10 п.8; 12 строк §4 дословно → архив (11 566 Б) |
| `.gitignore` | + `стартовый пакет на изучение/` (пакет в git не идёт) |
| `_exchange\report.md` | этот отчёт |

## 2. Почему так

* **Кит, а не свой код:** `_exe\build_exe.py` уже умеет автопоиск `main.pyw`, `--windowed`,
  hidden-import из AST (`PySide6`, `psutil`), `--dry-run`, `OUT\build.log`, повтор при
  `0xC0000142`; правило кита запрещает обход. Свой сборщик (как в примере PixForge) —
  дублирование с зашитыми именами.
* **Выкладка — только `gh release create`:** `.exe` в git нельзя; токен — из `.env`/`GITHUB_TOKEN`
  → `GH_TOKEN` (`github_config.py`), в логи только `masked()`.
* **Лаунчер на tkinter:** он нужен ровно тогда, когда PySide6 не установлен; tkinter —
  часть Python, 0 новых зависимостей, код-образец (ArtFlow/PixForge) есть.
* **Сначала архивы, потом сокращение** — правило лимитов: `changelog_arch.md` и
  `project-map_arch.md` пополнены дословно, потом живые файлы сокращены/дополнены.
* **Пакет — только чтение:** ничего не запускалось, `.env` не печатался (только имена
  ключей), `old\`/`test\` не тронуты, `.py`/`.dlo…` (B27/B28) не трогались.

## 3. Как проверено

* **Факты (только чтение):** Python 3.15.2 (`C:\Python315\python.exe`); `pyinstaller`
  **6.22.3** установлен в 3.15.2 (`pip show`, код 0; `find_spec('PyInstaller')` → True);
  `PySide6` 6.12.1, `psutil` 7.2.2; `gh` **2.105.0** → `gh auth status`: «Logged in to
  github.com account NikiFils (keyring)», active; `git` есть, `remote` нет, ветка `master`;
  Pillow импортируется; `uppercut-windows-window-capture` установлен.
* **Доступ к `_github-kit`:** `.env` есть (84 Б), ключ только `REMOTE_PC_MCP_TOKEN`;
  `GITHUB_TOKEN` не задан → `github_config.run_gh()` вернёт «Токен не задан» (для §17:
  `gh` уже авторизован через keyring, либо PAT в `GitHub\.env`). Токены не выводились.
* **Стартовый пакет не изменён:** 48 файлов / 373 235 Б / SHA-256 свода
  `6222eee2cb9b5b11f6248f7c9983c4c562ad2e471300af94f24ccc3018bda486` — до и после аудита
  совпал; `OUT\`, `GitHub\`, `screenshots\` — пусты; `APP_VERSION` = 1.0 (не менялся).
* **Лимиты памяти:** backlog 7 954 Б (≤ 8 192), changelog 9 632 Б, project-map 11 566 Б
  (≤ 12 288); архивы пополнены дословно до сокращения.
* **Сверка шаблонов:** `_Starter-kit\templates\*` = наши `templates\*` (SHA-256, 5/5).
* Временные файлы проверок (`_tmp_*.py/.txt`) удалены; `git status --short` — пусто.

## 4. Ручная проверка

1. Открыть `memory-bank\starter-kit-audit.md` — §6 варианты, §7 «что откуда брать», §8 факты.
2. `py -3 -m pip show pyinstaller` → 6.22.3; `gh --version` → 2.105.0; `gh auth status` →
   NikiFils.
3. `git log --oneline -3` — коммит §15; `git status --short` — пусто.

## 5. Не делалось / осталось

* **Не реализовывались** (по задаче): сборка `.exe`, выкладка на GitHub, лаунчер,
  правки `main.pyw`; `OUT\`, `GitHub\`, `screenshots\` не наполнялись; CI не добавлялся.
* **Решить до §16:** нет `--add-data` у kit-сборщика → `system_requirements.json` в `.exe`
  (рекомендация: в скопированном `_exe\build_exe.py` автодобавлять `--add-data "<корень>\*.json;."`);
  имя `.exe` (`3Ds_Max_Script_Manager.exe` или `--name 3DSM`); иконки нет (`.ico` кладёт
  Заказчик); в `.gitignore` нет `*.spec` (добавить); `python-ci.yml` ищет `test_*.py` —
  наши тесты `test\_check*.py` в `.gitignore` (шаг CI будет пропущен — нужен ли CI?).
* **Решить до §17:** имя репозитория (без пробелов); токен — `gh` через keyring или PAT в
  `GitHub\.env`; `GitHub/` убрать из `.gitignore`, если он станет частью репозитория; тег
  релиза (`v1.0` или `v1.0.0`); скриншоты — отдельной подзадачей.
* **Решение Заказчика:** кнопка «Запустить» в лаунчере (как у PixForge) или только
  установка (как у ArtFlow).
* `APP_VERSION` 1.0 не менялась; поднимать — только Заказчику перед релизом.

---RETURN---
STATUS: ok
CHANGED_FILES: memory-bank/starter-kit-audit.md (новый), memory-bank/requirements-audit.md, memory-bank/backlog.md, memory-bank/changelog.md, memory-bank/changelog_arch.md, memory-bank/project-map.md, memory-bank/project-map_arch.md, .gitignore, _exchange/report.md
VALIDATION: 48 файлов / 373 235 Б / SHA-256 6222eee2… совпал до и после; pyinstaller 6.22.3 (3.15.2), gh 2.105.0 (auth: NikiFils), git есть (remote нет, master); лимиты: backlog 7 954 / changelog 9 632 / project-map 11 566 Б; OUT\GitHub\screenshots пусты; токены не выводились; временные файлы удалены
NEXT_ACTION: Заказчик решает 3 вопроса для §16–§18 (имя репозитория, иконка .ico, кнопка «Запустить» в лаунчере) и запускает §16 — сборку .exe китом `_exe\`
---END---
