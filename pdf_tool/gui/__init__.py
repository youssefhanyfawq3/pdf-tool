"""
PDF Tool GUI Module.

Provides a PyQt6-based graphical interface for PDF operations.
"""

import sys
from PyQt6.QtWidgets import QApplication

from pdf_tool.gui.main_window import MainWindow


def launch_gui():
    """Launch the PDF Tool GUI application."""
    app = QApplication(sys.argv)
    app.setApplicationName("PDF Tool")
    app.setApplicationVersion("1.0.0")
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == '__main__':
    launch_gui()
