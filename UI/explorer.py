from typing import Callable
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QStackedWidget, QWidget,
    QListWidget, QAbstractItemView, QLabel, QMessageBox, QScrollArea, QSizePolicy
)
from PySide6.QtCore import Qt
from .app import get_app
from .tables import build_tables_widget, selected_columns


LIST_STYLE = """
QListWidget::item { padding: 4px; }
QListWidget::item:selected { background-color: #8fd18f; color: black; }
"""


class Explorer(QDialog):
    def __init__(self, dfs, select_from, get_options: Callable[[list[str]], dict], title, max_rows):
        super().__init__()
        self.setWindowFlags(
            self.windowFlags()
            | Qt.WindowType.WindowMinimizeButtonHint
            | Qt.WindowType.WindowMaximizeButtonHint
        )
        self.setSizeGripEnabled(True)
        self.setWindowTitle(title)
        self.get_options = get_options

        # Page 0: tables with column selection
        tables_page, self.view = build_tables_widget(dfs, max_rows, select_from)

        # Page 1: one drop-down per selected column
        self.selected: list[str] = []
        self.choices: dict[str, list[str]] = {}
        self.lists: dict[str, QListWidget] = {}

        tables_page, self.view = build_tables_widget(dfs, max_rows, select_from)

        # Page 1: one multi-select list per selected column, side by side
        self.options_page = QWidget()
        page_layout = QVBoxLayout(self.options_page)
        self.hint = QLabel()
        self.hint.setWordWrap(True)

        self.lists_layout = QHBoxLayout()
        self.lists_layout.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        lists_container = QWidget()
        lists_container.setLayout(self.lists_layout)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(lists_container)

        self.skipped = QLabel()
        self.skipped.setWordWrap(True)
        self.skipped.setStyleSheet("color: gray;")

        page_layout.addWidget(self.hint)
        page_layout.addWidget(scroll)
        page_layout.addWidget(self.skipped)

        self.stack = QStackedWidget()
        self.stack.addWidget(tables_page)
        self.stack.addWidget(self.options_page)

        # Bottom bar
        self.back_btn = QPushButton("Back")
        self.back_btn.setVisible(False)
        self.next_btn = QPushButton("Next")
        self.back_btn.clicked.connect(self.go_back)
        self.next_btn.clicked.connect(self.go_next)
        bar = QHBoxLayout()
        bar.addWidget(self.back_btn)
        bar.addStretch()
        bar.addWidget(self.next_btn)

        layout = QVBoxLayout(self)
        layout.addWidget(self.stack)
        layout.addLayout(bar)
        self.resize(1000, self.sizeHint().height())

    def go_next(self):
        if self.stack.currentIndex() == 0:
            cols = selected_columns(self.view)
            if not cols:
                QMessageBox.information(self, "No columns", "Select at least one column first.")
                return
            self.selected = cols
            self.build_options_page(cols)
            self.stack.setCurrentIndex(1)
            self.back_btn.setVisible(True)
            self.next_btn.setText("OK")
        else:
            self.choices = {
                c: [i.text() for i in lw.selectedItems()]
                for c, lw in self.lists.items()
            }
            self.accept()

    def go_back(self):
        self.stack.setCurrentIndex(0)
        self.back_btn.setVisible(False)
        self.next_btn.setText("Next")

    def build_options_page(self, cols):
        options = self.get_options(cols)

        # clear previous columns (and the trailing stretch)
        while self.lists_layout.count():
            item = self.lists_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.lists.clear()

        for c in cols:
            if c not in options:
                continue

            lw = QListWidget()
            lw.addItems(options[c])
            lw.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
            lw.setStyleSheet(LIST_STYLE)
            lw.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            lw.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

            # size from the text itself
            fm = lw.fontMetrics()
            text_w = max(fm.horizontalAdvance(t) for t in options[c] + [c])
            row_h = lw.sizeHintForRow(0) if lw.count() else 20
            lw.setFixedSize(text_w + 40, row_h * lw.count() + 2 * lw.frameWidth() + 2)

            col = QWidget()
            col_layout = QVBoxLayout(col)
            col_layout.setContentsMargins(0, 0, 0, 0)
            col_layout.setSpacing(2)
            col_layout.addWidget(QLabel(f"<b>{c}</b>"))
            col_layout.addWidget(lw)
            col.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

            # AlignTop here (on the widget) is what keeps it from stretching vertically
            self.lists_layout.addWidget(col, 0, Qt.AlignmentFlag.AlignTop)
            self.lists[c] = lw

        self.lists_layout.addStretch(1)   # keeps the columns packed to the left

        skipped = [c for c in cols if c not in options]
        self.hint.setText("Click or drag to pick values. A column with nothing selected is not filtered.")
        self.skipped.setText(
            ("Skipped (too many unique values): " + ", ".join(skipped)) if skipped else ""
        )




def explore(dfs: dict, select_from: str, get_options, title="DataFrames", max_rows=6):
    """Returns (selected_columns, {column: chosen_value_or_None}); ([], {}) if cancelled."""
    get_app()
    dlg = Explorer(dfs, select_from, get_options, title, max_rows)
    if dlg.exec():
        return dlg.selected, dlg.choices
    return [], {}