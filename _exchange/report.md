# Отчёт по задаче §6 — аудит `main.pyw`, детект всех версий 3ds Max, «Закрыть», термин «скрипты»

**Scope Warning: изменено/создано > 5 файлов** — `main.pyw`, `memory-bank\*` (6 файлов),
`_exchange\report.md`, коммит §6 (+ `_exchange\task.md` — правка Заказчика, как в §3–§5).

## 0. Pre-flight

| Проверка | Команда | Результат |
|---|---|---|
| реестр Max | `HKLM\SOFTWARE\Autodesk\3dsMax` | `24.0` (пусто, только `ACADVERTICALID…`), `26.0` (`Location`/`Installdir` = `…\3ds Max 2024`, `DefaultLanguage=ENU`) |
| реестр Max (x86) | `WOW6432Node\Autodesk\3dsMax` | `16.0` — только `CadManagerControl`, пути нет |
| Uninstall | `…\Uninstall` (64 + x86) | `Autodesk 3ds Max 2014` (`InstallLocation=…\3ds Max 2014\`), `Autodesk 3ds Max 2022` (`24.3.0.3404`, `InstallLocation=C:\Program Files\Autodesk`), `Autodesk 3ds Max 2024` (`26.1.0.2270`, то же) |
| диски | `Program Files*\Autodesk` | `3dsmax.exe` есть в **2014, 2022, 2024**; `3ds Max 2009` (x86) — без exe (не установка); ключей `MAX-*`/`:409` нет |
| `%LOCALAPPDATA%\Autodesk\3dsMax` | каталоги | `2014\ENU` (создала программа), `2014 - 64bit\ENU` (с `3dsmax.ini`), `2022 - 64bit\ENU`, `2024\ENU`, `2024 - 64bit\ENU` (+7 локалей, «ENU — копия») |
| что видела программа **до** правок | `MaxDetector` headless | **1 элемент**: `3ds Max 2014 (ENU)` |
| `main.pyw` до правок | размеры | 994 стр., 46 905 Б, SHA-256 `803c61c4b0d4…`; лимиты: backlog 6 385 Б, changelog 10 041 Б, project-map 11 259 Б |

**Варианты:** **A** — только ветка реестра (2022 не видно, папка пользователя неверная);
**B (выбран)** — реестр + Uninstall + папка пользователя/локаль, точечные правки в `MaxDetector`;
**C** — детект на обходе дисков (шире задачи, медленно).

## 1. Что изменено

| Файл | Что именно |
|---|---|
| `main.pyw:188-238` | `MaxDetector`: `INTERNAL_YEAR_OFFSET`/`_to_year` (26.0→2024, 16.0→2014), `_user_locale_dir` (`<год> - 64bit` с `3dsmax.ini`, иначе `<год>`; локаль `^[A-Z]{3}$`, приоритет ENU, «ENU — копия» отброшена), `_add_version_from_path` нормализует год |
| `main.pyw:279-297` | реестр: путь берётся и значениями `Location`/`Installdir` прямо в ключе версии (у `26.0` нет подключа `Setup`), затем `MAX-*` |
| `main.pyw:332-340` | Uninstall: если в `InstallLocation` нет `3dsmax.exe` (AdODIS → `C:\Program Files\Autodesk`), пробуется `<InstallLocation>\3ds Max <год>` |
| `main.pyw:690` | `InfoDialog`: `QDialogButtonBox.Close` → подпись **«Закрыть»** (оба окна — одна кнопка) |
| `main.pyw:610-612, 636, 645-648, 657, 807, 892` | B14: единый термин **«скрипты»** — уведомление Max, «О программе», справка, метка «📦 Установленные скрипты», подтверждение удаления |
| `main.pyw:173` | шапка детектора: «(без изменений)» → §6 |
| `memory-bank\requirements-audit.md` | раздел **«5. Полный аудит `main.pyw` (§6)»**: 5.1 карта кода, 5.2 реестр/пути, 5.3 версия/язык, 5.4 расширения, 5.5 ошибки, 5.6 баги B22–B26, **5.7 эскиз контракта `Installer`** |
| `memory-bank\backlog.md` + `backlog_arch.md` | B12, B14 → готово (§6), B16 уточнён, заведены **B22–B26**; закрытые строки (B03, B07, B10, B12, B13, B14, B21) дословно → архив; 7 918 Б |
| `memory-bank\changelog.md` + `changelog_arch.md` | запись `§6` сверху; «15.12.2026 — сборка проекта (§1)» дословно → архив; 11 127 Б |
| `memory-bank\project-map.md` | `main.pyw` 1044 стр./50 149 Б/`a82c93e3e95f…`; §4, §8, §9, §10; 11 665 Б |

## 2. Почему так

**Причина «видно только 2014».** Ключ `24.0` в реестре — пустая заглушка (пути нет), `26.0`
держит путь значениями `Location`/`Installdir` в самом ключе, а код искал только `<ver>\Setup\Location`
и `MAX-*` — оба промахнулись. Uninstall для 2022/2024 даёт `InstallLocation = C:\Program Files\Autodesk`
(каталог AdODIS) — `3dsmax.exe` там нет, установка отбрасывалась как «нестандартная». Обход дисков
запускается только при `force_refresh`/пустом списке — а список был не пуст (2014 из Uninstall).
**`2014` vs `24.0`** — это год из `DisplayName` Uninstall против внутреннего номера ключа реестра
(`24.0` = 3ds Max **2022**); теперь все записи — годы (`_to_year`), сортировка 2024 → 2022 → 2014.

**Папка пользователя.** Код брал `…\Autodesk\3dsMax\<год>` и создавал там `usermacros`; реальная
папка Max 2014+ — `<год> - 64bit` (в ней `3dsmax.ini`), её и берём. Локаль — только `^[A-Z]{3}$`
(в `2024 - 64bit` рядом лежит мусорная «ENU — копия», которую прежний выбор по `mtime` мог взять).

**Логика установки не менялась** (`.mzp/.mcr/.dll/.ms` — как было); правки только в детекте,
кнопке и текстах. `APP_VERSION` = `1.0`, не трогал.

**Ключевые находки аудита:** `APP_DIR` не используется; `LOG_DIR` жёстко `AutoDeploy` и
`clear_logs()` стирает логи при каждом старте; `_handle_mzp` — zip-slip (`extractall` без
проверки путей) и копирование файлов корня архива в **корень Max**, когда нет `install.ms`;
`_handle_mzp` всегда `True` (мёртвая ветка ошибки); `.mcr`-обёртка создаётся для любого расширения
не из списка (`.py` через `fileIn` в Max не работает, `.dlu/.dlt/.flt` уходят в `scripts`);
`registry.json` без атомарности/замка, второй экземпляр не запрещён; `EXCLUDE_KEYWORDS` по
подстроке всего пути; при «Max запущен» — `break` без строк отчёта и без откатов.
Контракт `Installer` (эскиз): `can_handle(file) -> confidence 0..1`, `install(file, target) -> Report`,
реестр `HANDLERS`, выбор `max(confidence)` с порогом 0.5, fallback-цепочка при `ok=False`,
обработчики `Ms/Py/Mcr/Mzp/Plugin/Dlu/DragDropToMax/ScriptManager` + `UnknownInstaller`.

## 3. Как проверено

| Проверка | Результат |
|---|---|
| `ast.parse` | OK, 1044 стр. (было 994) |
| headless `test\_check6.py` (offscreen, `py -3 -B`, 3.15.2, временный — удалён) | **32/32 PASS** |
| `_to_year` | 26.0→2024, 24.0→2022, 16.0→2014, «2024»→2024, `unknown`→`unknown` |
| детект (3 версии) | 2024 / 2022 / 2014 — `C:\Program Files\Autodesk\3ds Max <год>`, ENU, `3dsmax.exe` на месте, `usermacros` = `…\<год> - 64bit\ENU\usermacros` |
| комбобокс UI | `3ds Max 2024 (ENU)`, `3ds Max 2022 (ENU)`, `3ds Max 2014 (ENU)` — 3 элемента, `userData` заполнен |
| кнопка закрытия | «Закрыть» в обоих окнах (текст кнопки прочитан) |
| B14 | метка «📦 Установленные скрипты»; в about/help нет «скриптов и плагинов»; в справке — определение термина |
| `APP_VERSION` | `1.0`, не менялся; версия в «Справке» = версии в «О программе» |
| `test\` / `old\` | SHA-256 4 файлов = §6; `old\` не тронут |
| git | коммит §6; `old\`, `test\` не в коммите; `git status --short` пуст |
| лимиты | backlog 7 918 Б (≤8 КБ), changelog 11 127 Б (≤12 КБ), project-map 11 665 Б (≤12 КБ) |
| уборка | 8 временных файлов в `test\` удалены; `__pycache__` (от живого запуска B12) удалён |

**Чек-лист интерфейса:** окна открываются/закрываются, кнопка «Закрыть», литералов
названия/версии в диалогах нет, `APP_VERSION` не менялся, скриншоты отложены (B12).

## 4. Ручная проверка

1. `py -3 main.pyw` → UAC → окно «3ds Max Script Manager (Администратор)»; «Версия 3ds Max» —
   три пункта: 2024, 2022, 2014.
2. «Справка» (`F1`) и «О программе» — кнопка «Закрыть»; в справке — абзац «Терминология».
3. `git status --short` → пусто; `git log --oneline` → коммиты §3…§6.

## 5. Не делалось / осталось

- Контракт `Installer` — только эскиз (§7 / B15), реализации нет.
- Новые подзадачи: **B22** (mzp: zip-slip, корневые файлы, мёртвая ветка), **B23** (registry/логи,
  второй экземпляр), **B24** (`.mcr`-обёртка, перезапись `.mcr`), **B25** (`EXCLUDE_KEYWORDS`,
  обход дисков), **B26** (прерывание). B16 — осталось матрица версий и пути до 2013.
- Установок в 3ds Max не выполнялось; в системе было запущено 3 процесса `3dsmax.exe` (Заказчик) —
  статус «ЗАПУЩЕН» это подтвердил.
- `APP_VERSION` — `1.0`; `OUT\`, `GitHub\`, `screenshots\` не наполнялись; `3dsmaxbatch.exe` не
  использовался; `old\`, `test\`, `task.md` не изменялись. Логи в `%LOCALAPPDATA%\AutoDeploy`
  перезаписаны штатным `clear_logs()` при headless-старте; `registry.json` (15 записей) не менялся.

---RETURN---
STATUS: ok
CHANGED_FILES: main.pyw, memory-bank/requirements-audit.md, memory-bank/backlog.md, memory-bank/backlog_arch.md, memory-bank/changelog.md, memory-bank/changelog_arch.md, memory-bank/project-map.md, _exchange/report.md, .git (коммит §6)
VALIDATION: ast.parse OK (1044 стр.); headless test\_check6.py на py -3 (3.15.2, offscreen, -B) — 32/32; детект видит 3ds Max 2014/2022/2024 (ENU) с путями C:\Program Files\Autodesk\3ds Max <год> и user-папкой <год> - 64bit\ENU; комбобокс — 3 элемента; кнопка закрытия «Закрыть» в обоих окнах; APP_VERSION 1.0 не менялся; test\ SHA-256 = §6, old\ не тронут; лимиты: backlog 7918 Б, changelog 11127 Б, project-map 11665 Б; git: коммит §6, old\/test\ не в коммите, status чист; временные файлы удалены
NEXT_ACTION: запустить `py -3 main.pyw` и убедиться, что в списке «Версия 3ds Max» три пункта (2024, 2022, 2014), а в окнах «О программе»/«Справка» кнопка «Закрыть»
---END---
