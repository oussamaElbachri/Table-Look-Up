from PySide6.QtWidgets import QDialog, QVBoxLayout, QPushButton, QLabel, QFileDialog
from PySide6.QtCore import Qt
from .app import get_app

def select_file(title="File selector") -> str:
    get_app()
    dialog = QDialog()
    dialog.setWindowTitle(title)
    dialog.resize(450, 150)

    path = {"value": ""}

    browse_btn = QPushButton("Browse...")
    label = QLabel("No file selected")
    label.setWordWrap(True)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    ok_btn = QPushButton("OK")
    ok_btn.setEnabled(False)

    def browse():
        p, _ = QFileDialog.getOpenFileName(
            dialog, "Select a file", "",
            "Data files (*.csv *.xlsx);;CSV files (*.csv);;Excel files (*.xlsx);;All files (*)",
        )
        if p:
            path["value"] = p
            label.setText(p)
            ok_btn.setEnabled(True)

    browse_btn.clicked.connect(browse)
    ok_btn.clicked.connect(dialog.accept)

    layout = QVBoxLayout(dialog)
    layout.addWidget(browse_btn)
    layout.addWidget(label)
    layout.addWidget(ok_btn)

    return path["value"] if dialog.exec() else ""