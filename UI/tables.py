import polars as pl
from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QGroupBox, QTableView, QPushButton,
    QHeaderView, QAbstractItemView,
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

def make_table(df: pl.DataFrame, max_rows=15, selectable=False) -> QTableView:
    view = QTableView()
    view.setModel(PolarsModel(df))
    view.setAlternatingRowColors(True)
    view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    view.verticalHeader().setVisible(False)

    header = view.horizontalHeader()
    header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    header.setStretchLastSection(True)

    if selectable:
        view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectColumns)
        view.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)  # click toggles, drag selects groups
        header.setSectionsClickable(True)
        view.setStyleSheet(
            "QTableView::item:selected { background-color: #8fd18f; color: black; }"
            "QHeaderView::section:checked { background-color: #5fae5f; color: black; }"
        )
    else:
        view.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)

    n = max(min(df.height, max_rows), 1)
    view.setFixedHeight(
        n * view.verticalHeader().defaultSectionSize()
        + header.sizeHint().height()
        + view.horizontalScrollBar().sizeHint().height()
        + 2 * view.frameWidth()
    )
    return view


def show_dataframes_stacked(dfs: dict, title="DataFrames", max_rows=15, select_from=None) -> list[str]:
    """Show the tables. If select_from is a key of dfs, columns of that table
    can be selected and are returned when OK is clicked."""
    get_app()
    dialog = QDialog()
    dialog.setWindowTitle(title)
    layout = QVBoxLayout(dialog)

    selectable_view = None
    for name, df in dfs.items():
        box = QGroupBox(name + ("  (click or drag to select columns you want to see at the end result.)" if name == select_from else ""))
        box_layout = QVBoxLayout(box)
        view = make_table(df, max_rows, selectable=(name == select_from))
        if name == select_from:
            selectable_view = view
        box_layout.addWidget(view)
        layout.addWidget(box)

    ok = QPushButton("OK")
    ok.clicked.connect(dialog.accept)
    layout.addWidget(ok)

    dialog.resize(1000, dialog.sizeHint().height())

    if not dialog.exec() or selectable_view is None:
        return []

    cols = selectable_view.model()._cols
    picked = sorted(idx.column() for idx in selectable_view.selectionModel().selectedColumns())
    return [cols[i] for i in picked]