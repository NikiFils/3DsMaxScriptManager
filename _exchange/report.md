# Отчёт — §10: универсальный детект версий 3ds Max (B16)

> **Scope Warning:** создано/изменено > 5 файлов: `max_versions.py` (новый), `max_detect.py`,
> `main.pyw`, `inventory.py`, `memory-bank/` (4 файла + 2 архива), `_exchange/report.md`.

## 0. Pre-flight

Трассировка: `main.pyw:179–370` `MaxDetector` (`_to_year` :193, `_user_locale_dir` :204,
`_add_version_from_path` :227, `get_versions` :260: реестр `Autodesk\3dsMax` :268,
Uninstall :307, обход дисков :348) → перенесено в ядро `max_detect.py` (без Qt);
`max_detect.py:82` `root_version` (было — только `\d{4}` в имени папки); `main.pyw:712` `self.ver`
(QComboBox) и `:960–971` `load_versions` (сброс на индекс 0, модальное окно при 0 версий);
`inventory.py:107` `locale_dir_of` (берёт `usermacros.parent`), `:118` `legacy_user_dir`.

Конфликты: `Target.from_dict` (`installers.py:57`) читает только известные ключи — новые ключи
версии (`bits`, `internal`, `source`) установку/удаление не ломают. `inventory.locale_dir_of` при
`usermacros` в `UI\usermacros` дал бы неверную папку локали → порядок источников изменён
(`startup` → `scripts_user` → `usermacros`), для текущих раскладок результат тот же.

Факты (машина, 17.12.2026): реестр `HKLM\SOFTWARE\Autodesk\3dsMax` — `24.0` (подраздел-заглушка
`[ACADVERTICALID]-[ACADPRODUCTID]:[ACADLOCALEID]`), `26.0` (`Installdir`/`Location`,
`DefaultLanguage=ENU`), `WOW6432Node` → `16.0`; `Program Files\Autodesk` — 2014/2022/2024
(есть `3dsmax.exe`), `Program Files (x86)\Autodesk\3ds Max 2009` — без `3dsmax.exe`; пользовательские
`2014`, `2014 - 64bit`, `2022 - 64bit`, `2024`, `2024 - 64bit` (локали `CHS/DEU/ENU/FRA/JPN/KOR/PTB`
+ «ENU — копия»; `3dsmax.ini` — в `2014/2022/2024 - 64bit`). Документация Autodesk (и выдержки в
поиске): `MAX-1:409\Installdir` — с Max 9, **до 2013 ключ включал код языка** (`:409` ENU,
`:407` DEU); последняя 32-bit сборка — 2013 (15.0); 2025 = 27.0, 2026 = 28.0; `2012 - 32bit\enu`
существует; `usermacros` у старых сборок встречается как `…\ENU\UI\usermacros`.

Варианты: (1) оставить детект в `main.pyw` — не тестируется headless без Qt/UAC; (2) **выбран**
ядро `max_detect.detect_versions` + справочник `max_versions.py` (матрица «внутренний номер ↔ год ↔
битность ↔ пути»; кандидаты путей перебором существующих: `<год> - 64bit` → `- 32bit` → `<год>` →
`<внутренний>…`; `usermacros` → `UI\usermacros` → `UI\MacroScripts`), `MaxDetector` — обёртка с
кэшем; (3) «нестандартные»: (а) показывать с пометкой — путает список и цели установки;
(б) **выбран** не считать установкой + строка в журнале (как в §14).

## 1. Что изменено

* `max_versions.py` (новый, 251 стр., без Qt): матрица `VersionInfo`/`KNOWN_VERSIONS` — 21 строка
  (9.0→«9», 10.0→2008, 11.0→2009, 12.0→2010 … 15.0→2013, 16.0→2014 … 24.0→2022, 25.0→2023,
  26.0→2024, 27.0→2025, 28.0→2026, 29.0→2027) с основанием: **машина** (16.0/24.0/26.0),
  **документация** (9.0–15.0, 27.0, 28.0), **формула** (+1998: 17.0–23.0, 25.0, 29.0); битность
  (32/64 до 2013, 64 с 2014); `internal_to_year`, `year_to_internal`, `bits_for`,
  `bits_from_paths`/`bits_from_name`, `is_locale_dir_name` (три буквы, регистр не важен),
  `LCID_LOCALES`/`locale_from_registry_subkey`, `user_folder_names`/`user_base_candidates`.
* `max_detect.py` (173 → 642 стр.): `detect_versions`, `registry_candidates`, `pick_location`,
  `user_locale_dir`, `user_subpaths`, `build_version_entry`, `app_plugin_packages`,
  `version_from_text`, `root_version` (понимает `3ds Max 9`); реестр `Autodesk\3dsMax`,
  `3dsMaxDesign`, `WOW6432Node`, `Uninstall`; `MAX-n:409`; «нестандартные» — пропуск + строка в журнале.
* `main.pyw` (1110 → 1037 стр.): `MaxDetector.get_versions` → `max_detect.detect_versions` (кэш),
  `_add_version_from_path`/старый разбор реестра и Uninstall удалены (`winreg`/`re` больше не
  импортируются); UI — `load_versions(force_refresh, interactive)`, `_version_label`,
  `_selection_index`, `_remember_version_selection`, `NO_MAX_MESSAGE`/`NO_MAX_DETAIL`,
  `load_selected_version`/`save_selected_version` (`version_selection.json`), справка.
* `inventory.py` (366 → 372 стр.): `locale_dir_of` (порядок `startup` → `scripts_user` →
  `usermacros`), скан `usermacros` по фактическому пути из детекта.
* Память: `requirements-audit.md` §5.12 (+ §5.1); `backlog.md` — B16 закрыта (строка дословно →
  `backlog_arch.md`); `changelog.md` — запись §10, §8 → `changelog_arch.md`; `project-map.md`,
  `project-map_arch.md` (дерево папок и подробности §4).

## 2. Почему так

Матрица — таблица соответствий, а не список лет: неизвестная версия получает год из имени
папки/`DisplayName`, пути — современную схему (fallback), основание каждой строки помечено.
Детект — в `max_detect` (без Qt): проверяется headless без UAC; `MaxDetector` — кэш для UI.
Пути пользователя — перебор кандидатов по факту наличия (`3dsmax.ini` — приоритет): понимаются и
старые (`- 32bit`, `UI\usermacros`, `enu` строчная), и новые схемы без списка годов.
`MAX-n:409`: `Installdir` ищется в любом подразделе ключа версии (`MAX-*` первыми) — до 2013 в
имени был код языка (`MAX-1:407` = DEU), а на машине у `24.0` — заглушка
`[ACADVERTICALID]-…:[ACADLOCALEID]`. «Нестандартные» без `3dsmax.exe` — не установка (иначе
становятся целью установки), только строка в журнале. Выбор версии — в `version_selection.json`
(обновление списка и перезапуск не сбрасывают); модальное окно при 0 версий — только по кнопке.

## 3. Как проверено

* Headless `test\_check10.py` (`py -3 -B`) — **72/72**: матрица (переводы 9.0→«9» … 29.0→2027,
  формула, битность, `MAX-1:407`→DEU, «ENU — копия», кандидаты папок); `pick_location` (значения
  ключа, `MAX-*` первыми, заглушка 24.0, `InstallDir`/`English`); детект на temp-дереве: 6 версий
  2025…2012 (2025 без папок → ENU; 2022 с `enu` строчной; 2012 — 32-bit, DEU, `UI\usermacros`;
  дубль registry+Uninstall; `3ds Max 2009` без exe — пропуск; 1 версия), обход дисков — 7 установок
  включая `3ds Max 9` (год из имени, 64-bit по пути), SDK отсеян; пакеты `ApplicationPlugins` в
  журнал; живой детект — **2024, 2022, 2014** (ENU, 64-bit, `C:\Program Files\Autodesk\…`).
* Smoke UI offscreen `test\_smoke10.py` — **20/20**: комбобокс = 3 версии новые сверху, подписи
  `3ds Max 2024 (ENU)`; выбор пишется в `version_selection.json`; `load_versions()` не сбрасывает
  выбор (2022); восстановление из файла после сброса; подпись 32-bit `3ds Max 2012 (DEU, 32-bit)`;
  `_selection_index` (версия+путь → версия → 0); 0 версий — `NO_MAX_MESSAGE`, кнопка «Установить»
  выключена; возврат версий; тексты «О программе»/«Справка». Журнал: `📦 Пакеты ApplicationPlugins:
  …ProgramData… — 16`, `…\AppData\Roaming\… — 1`, `🎯 Детект 3ds Max: версий — 3 (2024, 2022, 2014)`.
  Временные файлы удалены; `old\`, `test\`, `OUT\`, `GitHub\`, `screenshots\` не менялись.

## 4. Ручная проверка

1. `py -3 main.pyw`: в «Версия 3ds Max» — 2024 / 2022 / 2014 (новые сверху); выбрать 2022 → нажать
   «Обновить список версий» → выбор остался 2022; перезапустить программу → снова выбран 2022.
2. «Обновить список версий»: в `install_log.txt` — «🔎 Обход дисков: …», «📦 Пакеты
   ApplicationPlugins: …», «🎯 Детект 3ds Max: версий — 3 (2024, 2022, 2014)».
3. На ПК с другим количеством версий (1/5) — в списке ровно найденные, установка/удаление/скан
   работают как раньше.
4. 0 версий: в комбобоксе «❌ 3ds Max не найден — нажмите «Обновить список версий»», кнопка
   «Установить» выключена; по кнопке — окно с пояснением.

## 5. Не делалось / осталось

* Живых установок Max до 2013 и 2025+ на машине нет: старые/новые схемы покрыты документацией
  Autodesk (`MAX-1:<LCID>`, `2012 - 32bit`, `MAX-1:409` с Max 9) и temp-деревом тестов; в матрице
  это помечено (`evidence`), не выдано за факт.
* `Autodesk\3dsMaxDesign` (3ds Max Design 2010–2015) добавлен в источники реестра, но на машине
  не проверялся — продукт не установлен.
* Скриншоты не делались (`screenshots\` не наполняется); B28 (`.dlo/.dlr/.dle/.dla/.gup`) не трогалась.
* `APP_VERSION` не менялся (`1.0`); рекомендация: `APP_VERSION 1.0 → 1.1` (универсальный детект
  версий, сохранение выбора версии) — правку делает Заказчик.
* Живой запуск окна под UAC (п. 4.1–4.4) — по ограничению задачи не выполнялся, покрыт offscreen-smoke.

---RETURN---
STATUS: ok
CHANGED_FILES: max_versions.py (new), max_detect.py, main.pyw, inventory.py, memory-bank/requirements-audit.md, memory-bank/backlog.md, memory-bank/backlog_arch.md, memory-bank/changelog.md, memory-bank/changelog_arch.md, memory-bank/project-map.md, memory-bank/project-map_arch.md, _exchange/report.md
VALIDATION: test\_check10.py 72/72; test\_smoke10.py 20/20 (offscreen); живой детект 2024/2022/2014 (ENU, 64-bit); временные файлы удалены; лимиты памяти соблюдены; git status чистый
NEXT_ACTION: проверьте вручную по §4 (комбобокс версий, сохранение выбора, «Обновить список версий» с логом) и при необходимости обновите APP_VERSION (рекомендация: 1.0 → 1.1)
---END---

