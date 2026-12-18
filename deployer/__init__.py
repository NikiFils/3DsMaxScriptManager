# -*- coding: utf-8 -*-
"""deployer — ядро «3ds Max Script Manager» без Qt (§16).

Пакет собран из корневых модулей переносом без изменения логики: внутри —
относительные импорты (`from . import ...`). В корне проекта остаются точка
входа `main.pyw`, метаданные `app_meta.py` и справочник требований
`system_requirements.json`.

Модули:
    installers        — контракт Installer, реестр HANDLERS, установка, удаление, техпроверка
    registry_store    — registry.json: атомарная запись, нормализация старых записей
    inventory         — скан установленного в папках Max
    compat            — совместимость с версией Max (манифест пакета + эвристика)
    environment_scan  — окружение Max: рендеры, плагины, мосты, софт, патчи
    health_check      — проверка работоспособности в запущенном Max
    log_manager       — дописывание и ротация логов
    max_detect        — детект установленных версий 3ds Max
    mcp_bridge        — §27: клиент моста 3dsmax-mcp (запущенный Max: статус, MAXScript, классы)
    max_versions      — матрица версий (внутренний номер ↔ год ↔ битность)
    maxdrop           — подготовка папки для перетаскивания в Max
    scene_analysis    — анализ сцены .max (3dsmaxbatch.exe + MAXScript-зонд)
    single_instance   — защита от второго экземпляра (именованный мьютекс)
    system_estimate   — оценка системы и сцены; справочник — `system_requirements.json`
    ui_settings       — §29: настройки интерфейса (подсказки, ширины колонок) — `ui_settings.json`
"""
