from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QStackedWidget, QWidget,
    QLabel, QMessageBox, QScrollArea, QSizePolicy, QFileDialog, QGroupBox, QComboBox,
)
from .app import get_app
from .tables import build_tables_widget, selected_columns
from .filters import build_filter_widget


class Explorer(QDialog):
    def __init__(self, dataset, title="DataFrames", max_rows=8):
        super().__init__()
        self.setWindowTitle(title)
        self.setWindowFlags(
            self.windowFlags()
            | Qt.WindowType.WindowMinimizeButtonHint
            | Qt.WindowType.WindowMaximizeButtonHint
        )
        self.setSizeGripEnabled(True)

        self.ds = dataset
        self.type_combos: dict[str, QComboBox] = {}
        self.max_rows = max_rows
        self.selected: list[str] = []
        self.getters: dict = {}
        self.view = None

        # ---- page 0: column types + tables ----------------------------
        tables_page = QWidget()
        page0 = QVBoxLayout(tables_page)
        page0.addWidget(self._build_types_box())
        self.tables_holder = QVBoxLayout()
        self.tables_holder.setContentsMargins(0, 0, 0, 0)
        page0.addLayout(self.tables_holder)
        self.refresh_tables()

        tables_scroll = QScrollArea()
        tables_scroll.setWidgetResizable(True)
        tables_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        tables_scroll.setWidget(tables_page)

        # ---- page 1: filters ------------------------------------------
        self.options_page = QWidget()
        page1 = QVBoxLayout(self.options_page)
        self.hint = QLabel(
            "Text columns: click or drag to pick values (nothing picked = no filter). "
            "Numbers and dates: set a min and/or max (untouched = no limit)."
        )
        self.hint.setWordWrap(True)

        self.filters_layout = QHBoxLayout()
        self.filters_layout.setContentsMargins(0, 0, 0, 0)
        self.filters_layout.setSpacing(16)
        container = QWidget()
        container.setLayout(self.filters_layout)
        self.filters_scroll = QScrollArea()
        self.filters_scroll.setWidgetResizable(True)
        self.filters_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.filters_scroll.setWidget(container)

        self.skipped = QLabel()
        self.skipped.setWordWrap(True)
        self.skipped.setStyleSheet("color: gray;")

        page1.addWidget(self.hint)
        page1.addWidget(self.filters_scroll)
        page1.addWidget(self.skipped)
        page1.addStretch()

        # ---- stack + bottom bar ---------------------------------------
        self.stack = QStackedWidget()
        self.stack.addWidget(tables_scroll)
        self.stack.addWidget(self.options_page)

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

        self.show_page(0)
        screen_h = self.screen().availableGeometry().height()
        self.resize(1100, min(tables_page.sizeHint().height() + 80, int(screen_h * 0.9)))

    # ---- page 0 helpers -----------------------------------------------
    def _build_types_box(self) -> QGroupBox:
        box = QGroupBox("Column types (change a type if it looks wrong)")
        inner = QWidget()
        row = QHBoxLayout(inner)
        row.setContentsMargins(4, 4, 4, 4)
        row.setSpacing(12)

        for col in self.ds.columns():
            label = self.ds.types[col]
            items = list(self.ds.type_choices)
            if label not in items:
                items.append(label)          # e.g. Boolean / Other, shown but not selectable later
            cb = QComboBox()
            cb.addItems(items)
            cb.setCurrentText(label)
            cb.currentTextChanged.connect(lambda t, c=col: self.on_type_changed(c, t))

            cell = QWidget()
            v = QVBoxLayout(cell)
            v.setContentsMargins(0, 0, 0, 0)
            v.setSpacing(2)
            v.addWidget(QLabel(f"<b>{col}</b>"))
            v.addWidget(cb)
            row.addWidget(cell)
        row.addStretch(1)
        cb = QComboBox()
        self.type_combos[col] = cb

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setWidget(inner)
        scroll.setFixedHeight(inner.sizeHint().height() + scroll.horizontalScrollBar().sizeHint().height() + 4)

        QVBoxLayout(box).addWidget(scroll)
        return box

    def on_type_changed(self, col, label):
        previous = self.ds.types[col]
        keep = selected_columns(self.view)
        try:
            self.ds.set_type(col, label)
            self.refresh_tables(keep)
        except Exception as e:

            self.ds.set_type(col, previous)
            cb = self.type_combos[col]
            cb.blockSignals(True)
            cb.setCurrentText(previous)
            cb.blockSignals(False)
            QMessageBox.warning(self, "Type conversion failed", f"Could not convert '{col}' to {label}:\n{e}")

    def refresh_tables(self, keep=()):
        previews = self.ds.previews()        
        page, view = build_tables_widget(previews, self.max_rows, "header")

        while self.tables_holder.count():
            w = self.tables_holder.takeAt(0).widget()
            if w:
                w.deleteLater()
        self.tables_holder.addWidget(page)
        self.view = view

        cols = view.model()._cols
        for name in keep:
            if name in cols:
                view.selectColumn(cols.index(name))

    # ---- navigation ---------------------------------------------------
    def show_page(self, i):
        for j in range(self.stack.count()):
            policy = QSizePolicy.Policy.Preferred if j == i else QSizePolicy.Policy.Ignored
            self.stack.widget(j).setSizePolicy(policy, policy)
        self.stack.setCurrentIndex(i)
        if not self.isMaximized():
            self.adjustSize()

    def go_next(self):
        if self.stack.currentIndex() == 0:
            cols = selected_columns(self.view)
            if not cols:
                QMessageBox.information(self, "No columns", "Select at least one column first.")
                return
            self.selected = cols
            self.build_filters_page(cols)
            self.show_page(1)
            self.back_btn.setVisible(True)
            self.next_btn.setText("Export to Excel")
        else:
            self.export()

    def go_back(self):
        self.show_page(0)
        self.back_btn.setVisible(False)
        self.next_btn.setText("Next")

    # ---- page 1 -------------------------------------------------------
    def build_filters_page(self, cols):
        info = self.ds.profile(cols)

        while self.filters_layout.count():
            w = self.filters_layout.takeAt(0).widget()
            if w:
                w.deleteLater()
        self.getters.clear()

        skipped, widgets = [], []
        for c in cols:
            p = info[c]
            if p["kind"] == "skipped":
                skipped.append(f"{c} ({p['reason']})")
                continue
            widget, getter = build_filter_widget(c, p)
            self.filters_layout.addWidget(widget, 0, Qt.AlignmentFlag.AlignTop)
            self.getters[c] = getter
            widgets.append(widget)
        self.filters_layout.addStretch(1)

        self.skipped.setText("Not filterable: " + "; ".join(skipped) if skipped else "")

        tallest = max((w.sizeHint().height() for w in widgets), default=0)
        self.filters_scroll.setFixedHeight(
            tallest + self.filters_scroll.horizontalScrollBar().sizeHint().height() + 4
        )

    def export(self):
        filters = {c: g() for c, g in self.getters.items()}
        path, _ = QFileDialog.getSaveFileName(
            self, "Export to Excel", "export.xlsx", "Excel files (*.xlsx)"
        )
        if not path:
            return
        if not path.lower().endswith(".xlsx"):
            path += ".xlsx"
        try:
            n_rows = self.ds.export_excel(self.selected, filters, path)
        except Exception as e:
            QMessageBox.critical(self, "Export failed", str(e))
            return
        QMessageBox.information(self, "Exported", f"{n_rows} rows exported to:\n{path}")


def explore(dataset, title="DataFrames", max_rows=8):
    get_app()
    Explorer(dataset, title, max_rows).exec()