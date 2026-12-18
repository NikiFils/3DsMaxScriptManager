"""§33: единые элементы интерфейса главного окна — панель фильтров и сортировка по заголовку.

Qt-виджеты (а не ядро): пакет `deployer\\` остаётся без Qt (CI проверяет его импорт без
PySide6), поэтому общий виджет живёт в корне рядом с `main.pyw`.

* `FilterBar` — одна строка `[🔎 Поиск] [Фильтр: …] [Фильтр: …] [Сортировка: … ↑/↓]`.
  Порядок и вид одинаковы во всех шести вкладках: поиск слева и растягивается, затем
  комбобоксы-фильтры (сколько нужно вкладке), последними — сортировка и кнопка
  направления. Комбобоксы сжимаются (`AdjustToMinimumContentsLengthWithIcon`), поэтому
  на 1000×700 и 900×620 строка остаётся одной строкой.
* `HeaderSort` — сортировка по клику на заголовок столбца: первый клик — по возрастанию,
  повторный — по убыванию, в заголовке стрелка `▲`/`▼`. Согласование с выпадающей
  «Сортировкой» — `sort_choice()`: последний выбор пользователя (клик или комбо) главнее.
* `filter_report_rows` / `sort_report_rows` — строки «Отчёта установки» (что / тип / куда /
  статус) — чистые функции, тестируются без окон.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import (QComboBox, QHBoxLayout, QLabel, QLineEdit, QSizePolicy,
                               QTableWidget, QToolButton, QWidget)

from deployer import table_sort

# --- Стрелки-индикаторы сортировки в заголовке (и на кнопке направления) ---
ARROW_ASC = "▲"
ARROW_DESC = "▼"
SORT_LABEL = "Сортировка:"
#: Сколько символов гарантированно видно в сжатом комбобоксе
MIN_COMBO_CHARS = 8


def _make_combo(parent: QWidget, items: Sequence[Tuple[str, Any]],
                tooltip: str = "") -> QComboBox:
    """Комбобокс одного вида для всех вкладок: подсказка, пункты, сжатие по ширине."""
    combo = QComboBox(parent)
    if tooltip:
        combo.setToolTip(tooltip)
    for text, data in items:
        combo.addItem(str(text), userData=data)
    combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    combo.setMinimumContentsLength(MIN_COMBO_CHARS)
    combo.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
    return combo


class FilterBar(QWidget):
    """§33 A01: единая панель фильтров — поиск, фильтры и сортировка в одну строку."""

    changed = Signal()          # изменился любой фильтр, поиск или сортировка
    sortChanged = Signal()      # изменились только ключ сортировки или направление

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(6)
        # Поиск — первым (слева) и растягивается; фильтры и сортировка добавляются правее.
        self.search = QLineEdit(self)
        self.search.setClearButtonEnabled(True)
        self.search.setMinimumWidth(120)
        self.search.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.search.textChanged.connect(self._emit_changed)
        self._layout.addWidget(self.search, 1)
        self._filters: List[QComboBox] = []
        self.sort: Optional[QComboBox] = None
        self.direction: Optional[QToolButton] = None
        self._descending = False

    # --- сборка панели ----------------------------------------------------------
    def set_search(self, placeholder: str, tooltip: str = "") -> QLineEdit:
        """Настроить поле поиска (подсказка-образец ввода) и вернуть его."""
        self.search.setPlaceholderText(str(placeholder or ""))
        if tooltip:
            self.search.setToolTip(str(tooltip))
        return self.search

    def add_filter(self, label: str, items: Sequence[Tuple[str, Any]],
                   tooltip: str = "") -> QComboBox:
        """Добавить комбобокс-фильтр слева направо (перед сортировкой)."""
        combo = _make_combo(self, items, tooltip)
        combo.currentIndexChanged.connect(self._emit_changed)
        self._layout.addWidget(QLabel(str(label), self))
        self._layout.addWidget(combo)
        self._filters.append(combo)
        return combo

    def add_sort(self, items: Sequence[Tuple[str, Any]], tooltip: str = "",
                 label: str = SORT_LABEL) -> QComboBox:
        """Добавить комбобокс сортировки и кнопку направления ↑/↓ (всегда последними)."""
        combo = _make_combo(self, items, tooltip)
        combo.currentIndexChanged.connect(self._emit_sort_changed)
        self._layout.addWidget(QLabel(str(label), self))
        self._layout.addWidget(combo)
        button = QToolButton(self)
        button.setText(ARROW_ASC)
        button.setAutoRaise(True)
        button.setToolTip("Направление сортировки: клик — по убыванию / по возрастанию")
        button.clicked.connect(self._toggle_direction)
        self._layout.addWidget(button)
        self.sort = combo
        self.direction = button
        return combo

    # --- состояние --------------------------------------------------------------
    @property
    def descending(self) -> bool:
        """Сортировка по убыванию? (кнопка направления)"""
        return self._descending

    def set_descending(self, descending: bool) -> None:
        """Показать направление без сигналов (синхронизация с заголовком/настройками)."""
        self._descending = bool(descending)
        if self.direction is not None:
            self.direction.setText(ARROW_DESC if self._descending else ARROW_ASC)

    def sort_key(self) -> Any:
        """Ключ сортировки из комбобокса (None — сортировки нет)."""
        return self.sort.currentData() if self.sort is not None else None

    def set_sort_key(self, key: Any) -> bool:
        """Выбрать пункт сортировки по ключу без сигналов (False — такого пункта нет)."""
        if self.sort is None or key in (None, ""):
            return False
        for index in range(self.sort.count()):
            if self.sort.itemData(index) == key:
                self.sort.blockSignals(True)
                self.sort.setCurrentIndex(index)
                self.sort.blockSignals(False)
                return True
        return False

    def sort_choice(self) -> Tuple[Any, bool]:
        """Что выбрано в панели: `(ключ, по_убыванию)`."""
        return (self.sort_key(), self._descending)

    # --- сигналы ----------------------------------------------------------------
    def _toggle_direction(self) -> None:
        self.set_descending(not self._descending)
        self._emit_sort_changed()

    def _emit_changed(self, *_args: Any) -> None:
        self.changed.emit()

    def _emit_sort_changed(self, *_args: Any) -> None:
        self.sortChanged.emit()
        self.changed.emit()


class HeaderSort(QObject):
    """§33 A02: сортировка по клику на заголовок столбца (повторный клик — реверс).

    `keys` — по ключу на столбец (`None` — столбец не сортируется, например флажок).
    Клик: другой столбец — по возрастанию, тот же — реверс. В заголовке активного
    столбца стрелка `▲`/`▼`. Итоговая сортировка — `sort_choice()`: пока активен
    заголовок, главнее он; выбор в комбобоксе «Сортировка» (или кнопка ↑/↓) снимает
    активность заголовка (`clear()`) — последний выбор пользователя и есть приоритет.
    """

    changed = Signal()          # пользователь кликнул по заголовку (сортировка изменилась)

    def __init__(self, table: QTableWidget, keys: Sequence[Optional[str]],
                 parent: Optional[QObject] = None) -> None:
        super().__init__(parent if parent is not None else table)
        self.table = table
        self.keys: List[Optional[str]] = list(keys)
        self.column: int = -1
        self.key: Optional[str] = None
        self.descending: bool = False
        self._base_labels: List[str] = []
        for index in range(table.columnCount()):
            item = table.horizontalHeaderItem(index)
            self._base_labels.append(item.text() if item is not None else "")
        header = table.horizontalHeader()
        header.setSectionsClickable(True)
        header.setSortIndicatorShown(False)
        header.sectionClicked.connect(self._on_clicked)

    @property
    def active(self) -> bool:
        """Заголовок сейчас задаёт сортировку?"""
        return bool(self.key)

    def clear(self) -> None:
        """Снять сортировку по заголовку (выбор в панели фильтров — последний)."""
        if self.column < 0 and not self.key:
            return
        self.column = -1
        self.key = None
        self.descending = False
        self._update_labels()

    def activate(self, key: Optional[str], descending: bool = False) -> bool:
        """Включить сортировку по ключу столбца без сигнала `changed` (False — нет такого)."""
        if not key:
            return False
        for index, column_key in enumerate(self.keys):
            if column_key == key:
                self.column = index
                self.key = str(key)
                self.descending = bool(descending)
                self._update_labels()
                return True
        return False

    def sort_choice(self, combo_key: Any, combo_descending: bool = False) -> Tuple[Any, bool]:
        """Итоговая сортировка: клик по заголовку (если активен) или выбор в панели."""
        if self.key:
            return (self.key, self.descending)
        return (combo_key, bool(combo_descending))

    def header_texts(self) -> List[str]:
        """Текущие надписи заголовков (со стрелкой у активного столбца)."""
        texts: List[str] = []
        for index in range(self.table.columnCount()):
            item = self.table.horizontalHeaderItem(index)
            texts.append(item.text() if item is not None else "")
        return texts

    def _on_clicked(self, index: int) -> None:
        """Клик по заголовку: новый столбец — по возрастанию, тот же — реверс."""
        key = self.keys[index] if 0 <= index < len(self.keys) else None
        if not key:
            return
        if self.column == index:
            self.descending = not self.descending
        else:
            self.column = index
            self.key = str(key)
            self.descending = False
        self._update_labels()
        self.changed.emit()

    def _update_labels(self) -> None:
        """Стрелка ↑/↓ — только у активного столбца."""
        for index, label in enumerate(self._base_labels):
            text = label
            if index == self.column:
                arrow = ARROW_DESC if self.descending else ARROW_ASC
                text = f"{label} {arrow}".strip()
            item = self.table.horizontalHeaderItem(index)
            if item is not None:
                item.setText(text)


# --- §33 A01/A02: строки «Отчёта установки» (чистые функции, без Qt-окон) -----------------

REPORT_STATUS_OK = "ok"
REPORT_STATUS_ERROR = "error"
REPORT_STATUS_SKIPPED = "skipped"
REPORT_STATUS_LABELS: Dict[str, str] = {
    REPORT_STATUS_OK: "успешно",
    REPORT_STATUS_ERROR: "ошибка",
    REPORT_STATUS_SKIPPED: "пропущено",
}
#: Порядок статусов при сортировке по столбцу «Статус»: успешные → пропуск → ошибки
REPORT_STATUS_ORDER: Dict[str, int] = {
    REPORT_STATUS_OK: 0,
    REPORT_STATUS_SKIPPED: 1,
    REPORT_STATUS_ERROR: 2,
}
REPORT_SORT_NAME = "name"
REPORT_SORT_KIND = "kind"
REPORT_SORT_DEST = "dest"
REPORT_SORT_STATUS = "status"
REPORT_SORT_KEYS: Tuple[str, ...] = (REPORT_SORT_NAME, REPORT_SORT_KIND,
                                     REPORT_SORT_DEST, REPORT_SORT_STATUS)
REPORT_SORT_LABELS: Dict[str, str] = {
    REPORT_SORT_NAME: "файл",
    REPORT_SORT_KIND: "тип",
    REPORT_SORT_DEST: "куда установлено",
    REPORT_SORT_STATUS: "статус",
}


def report_status_key(ok: bool, message: str = "") -> str:
    """§33: статус строки отчёта — `ok` / `skipped` («уже установлено») / `error`."""
    if ok:
        return REPORT_STATUS_OK
    if str(message or "").strip().lower().startswith("уже установлено"):
        return REPORT_STATUS_SKIPPED
    return REPORT_STATUS_ERROR


def report_row(name: str, kind: str, dest: str, status: bool, message: str = "",
               hint: str = "") -> Dict[str, Any]:
    """§33: строка «Отчёта установки» — как её хранит таблица (сразу с ключами сортировки)."""
    status_text = "✅ Успешно" if status else f"❌ Ошибка: {message}"
    if status and message:               # предупреждение о совместимости рядом с успехом (§9)
        status_text += f" ⚠️ {message}"
    return {"name": str(name), "kind": str(kind or "неизвестно"), "dest": str(dest or ""),
            "status": status_text, "status_key": report_status_key(status, message),
            "message": str(message or ""), "ok": bool(status), "hint": str(hint or "")}


def report_kinds(rows: Sequence[Dict[str, Any]]) -> List[str]:
    """§33: значения фильтра «Тип» «Отчёта установки» — по текущим строкам."""
    return sorted({str(row.get("kind", "")) for row in rows if row.get("kind")})


def filter_report_rows(rows: Sequence[Dict[str, Any]], query: Any = "", kind: Any = "",
                       status: Any = "") -> List[Dict[str, Any]]:
    """§33 A01: поиск (файл / куда / статус), тип файла и статус «Отчёта установки»."""
    needle = str(query or "").strip().lower()
    wanted_kind = str(kind or "")
    wanted_status = str(status or "")
    result: List[Dict[str, Any]] = []
    for row in rows:
        if wanted_kind and str(row.get("kind", "")) != wanted_kind:
            continue
        if wanted_status and str(row.get("status_key", "")) != wanted_status:
            continue
        if needle:
            haystack = " ".join((str(row.get("name", "")), str(row.get("dest", "")),
                                 str(row.get("status", "")))).lower()
            if needle not in haystack:
                continue
        result.append(row)
    return result


def sort_report_rows(rows: Sequence[Dict[str, Any]], key: Any = REPORT_SORT_NAME,
                     reverse: bool = False) -> List[Dict[str, Any]]:
    """§33 A02: сортировка отчёта — файл (естественно), тип, куда, статус (по смыслу)."""
    chosen = str(key or REPORT_SORT_NAME)

    def sort_key(row: Dict[str, Any]) -> Tuple[Any, ...]:
        name = table_sort.natural_key(row.get("name"))
        if chosen == REPORT_SORT_KIND:
            return (table_sort.text_key(row.get("kind")), name)
        if chosen == REPORT_SORT_DEST:
            return (table_sort.natural_key(row.get("dest")), name)
        if chosen == REPORT_SORT_STATUS:
            return (REPORT_STATUS_ORDER.get(str(row.get("status_key")), 9), name)
        return (name,)

    return sorted(rows, key=sort_key, reverse=bool(reverse))
