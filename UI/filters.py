from PySide6.QtCore import Qt, QDate, QDateTime, QTime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QListWidget,
    QPushButton, QAbstractItemView, QDoubleSpinBox, QDateEdit, QDateTimeEdit,
    QSizePolicy,
)

LIST_STYLE = """
QListWidget { border: 1px solid palette(mid); }
QListWidget::item { padding: 1px 6px; }
QListWidget::item:selected { background-color: #8fd18f; color: black; }
"""
MAX_VISIBLE_ROWS = 8


def _column(col, *children) -> QWidget:
    w = QWidget()
    lay = QVBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(2)
    lay.addWidget(QLabel(f"<b>{col}</b>"))
    for c in children:
        lay.addWidget(c) if isinstance(c, QWidget) else lay.addLayout(c)
    w.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
    return w


def _categorical(col, info):
    values = info["values"]
    lw = QListWidget()
    lw.addItems(values)
    lw.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
    lw.setStyleSheet(LIST_STYLE)
    lw.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    lw.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

    text_w = max(lw.fontMetrics().horizontalAdvance(t) for t in values + [col])
    visible = min(len(values), MAX_VISIBLE_ROWS)
    lw.setFixedSize(text_w + 50, lw.sizeHintForRow(0) * visible + 2 * lw.frameWidth() + 2)

    all_btn, none_btn = QPushButton("All"), QPushButton("None")
    all_btn.clicked.connect(lw.selectAll)
    none_btn.clicked.connect(lw.clearSelection)
    btns = QHBoxLayout()
    btns.addWidget(all_btn)
    btns.addWidget(none_btn)

    def get():
        return {"kind": "values", "values": [i.text() for i in lw.selectedItems()]}

    return _column(col, lw, btns), get


def _numeric(col, info):
    lo, hi = info["min"], info["max"]
    is_int = info["label"] == "Integer"
    conv = int if is_int else float
    touched = {"min": False, "max": False}

    def make(value, key):
        s = QDoubleSpinBox()
        s.setDecimals(0 if is_int else 4)
        s.setRange(lo, hi)
        s.setValue(value)
        s.setGroupSeparatorShown(True)
        s.setFixedWidth(130)
        s.valueChanged.connect(lambda _v, k=key: touched.__setitem__(k, True))
        return s

    min_s, max_s = make(lo, "min"), make(hi, "max")
    form = QFormLayout()
    form.addRow("Min", min_s)
    form.addRow("Max", max_s)
    hint = QLabel(f"data: {lo:,} to {hi:,}")
    hint.setStyleSheet("color: gray;")

    def get():
        return {
            "kind": "range",
            "min": conv(min_s.value()) if touched["min"] else None,
            "max": conv(max_s.value()) if touched["max"] else None,
        }

    return _column(col, form, hint), get


def _date(col, info):
    lo, hi = info["min"], info["max"]
    is_dt = info["label"] == "Datetime"
    touched = {"from": False, "to": False}

    def q(v):
        d = QDate(v.year, v.month, v.day)
        return QDateTime(d, QTime(v.hour, v.minute, v.second)) if is_dt else d

    def make(value, key):
        if is_dt:
            e = QDateTimeEdit()
            e.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
            e.setDateTimeRange(q(lo), q(hi))
            e.setDateTime(q(value))
            e.dateTimeChanged.connect(lambda _v, k=key: touched.__setitem__(k, True))
        else:
            e = QDateEdit()
            e.setDisplayFormat("yyyy-MM-dd")
            e.setDateRange(q(lo), q(hi))
            e.setDate(q(value))
            e.dateChanged.connect(lambda _v, k=key: touched.__setitem__(k, True))
        e.setCalendarPopup(True)
        e.setFixedWidth(160)
        return e

    from_e, to_e = make(lo, "from"), make(hi, "to")
    form = QFormLayout()
    form.addRow("From", from_e)
    form.addRow("To", to_e)

    def val(e):
        return e.dateTime().toPython() if is_dt else e.date().toPython()

    def get():
        return {
            "kind": "range",
            "min": val(from_e) if touched["from"] else None,
            "max": val(to_e) if touched["to"] else None,
        }

    return _column(col, form), get


def build_filter_widget(col: str, info: dict):
    """Returns (widget, getter). getter() gives the filter dict for this column."""
    if info["kind"] == "categorical":
        return _categorical(col, info)
    if info["kind"] == "numeric":
        return _numeric(col, info)
    return _date(col, info)