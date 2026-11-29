import polars as pl
from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QGroupBox, QTableView, QPushButton,
    QHeaderView, QAbstractItemView, QWidget,
)
from .app import get_app

class PolarsModel(QAbstractTableModel):
    def __init__(self, df: pl.DataFrame):
        super().__init__()
        self._cols = df.columns
        self._rows = df.rows()

    def rowCount(self, parent=QModelIndex()):
        return len(self._rows)

    def columnCount(self, parent=QModelIndex()):
        return len(self._cols)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        if role == Qt.ItemDataRole.DisplayRole:
            v = self._rows[index.row()][index.column()]
            return "" if v is None else str(v)
        if role == Qt.ItemDataRole.TextAlignmentRole:
            return Qt.AlignmentFlag.AlignCenter
        return None

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return self._cols[section]
        return None

def make_table(df: pl.DataFrame, max_rows=6, selectable=False) -> QTableView:
    view = QTableView()
    view.setModel(PolarsModel(df))
    view.setAlternatingRowColors(True)
    view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)

    # fixed row height, so the height computation below is exact
    ROW_H = 30
    vh = view.verticalHeader()
    vh.setVisible(False)
    vh.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
    vh.setDefaultSectionSize(ROW_H)

    header = view.horizontalHeader()
    header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    header.setStretchLastSection(True)

    # scrolling
    view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    view.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    view.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)

    scrollbar_css = """
        QScrollBar:vertical { background: #2a2a2a; width: 14px; margin: 0; }
        QScrollBar::handle:vertical { background: #888; min-height: 30px; border-radius: 6px; margin: 2px; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }

        QScrollBar:horizontal { background: #2a2a2a; height: 14px; margin: 0; }
        QScrollBar::handle:horizontal { background: #888; min-width: 30px; border-radius: 6px; margin: 2px; }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
        QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: none; }
    """

    if selectable:
        view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectColumns)
        view.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
        header.setSectionsClickable(True)
        view.setStyleSheet(
            scrollbar_css
            + "QTableView::item:selected { background-color: #8fd18f; color: black; }"
            + "QHeaderView::section:checked { background-color: #5fae5f; color: black; }"
        )
    else:
        view.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        view.setStyleSheet(scrollbar_css)

    # height = visible rows + header (+ the scrollbar strip only when rows overflow)
    n = max(min(df.height, max_rows), 1)
    extra = 14 if df.height > max_rows else 0
    view.setFixedHeight(n * ROW_H + header.sizeHint().height() + 2 * view.frameWidth() + extra)
    return view



def build_tables_widget(dfs: dict, max_rows=6, select_from=None):
    """Stacked group boxes with tables. Returns (widget, selectable_view_or_None)."""
    page = QWidget()
    layout = QVBoxLayout(page)
    layout.setContentsMargins(0, 0, 0, 0)

    selectable_view = None
    for name, df in dfs.items():
        is_sel = name == select_from
        box = QGroupBox(name + ("  (click or drag to select columns)" if is_sel else ""))
        box_layout = QVBoxLayout(box)
        view = make_table(df, max_rows, selectable=is_sel)
        if is_sel:
            selectable_view = view
        box_layout.addWidget(view)
        layout.addWidget(box)
    return page, selectable_view


def selected_columns(view: QTableView) -> list[str]:
    cols = view.model()._cols
    picked = sorted(idx.column() for idx in view.selectionModel().selectedColumns())
    return [cols[i] for i in picked]