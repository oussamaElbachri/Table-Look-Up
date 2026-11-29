import sys
from PySide6.QtWidgets import QApplication

def get_app() -> QApplication:
    """Return the single QApplication, creating it on first call."""
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyle("Fusion")
    return app