"""
Main application window for PDF Tool GUI.
"""

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QMenuBar, QStatusBar, QLabel, 
    QPushButton, QMessageBox
)
from PyQt6.QtCore import Qt, QSettings
from PyQt6.QtGui import QAction, QKeySequence

from pdf_tool import __version__
from pdf_tool.gui.tabs import SplitTab, MergeTab, CompressTab


class MainWindow(QMainWindow):
    """Main application window with tabbed interface."""
    
    def __init__(self):
        super().__init__()
        self.settings = QSettings("PDFTool", "PDFTool")
        self.setup_ui()
        self.load_settings()
        
    def setup_ui(self):
        """Initialize the main window UI."""
        self.setWindowTitle(f"PDF Tool v{__version__}")
        self.setMinimumSize(900, 700)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Tab widget
        self.tab_widget = QTabWidget()
        
        # Create tabs
        self.split_tab = SplitTab()
        self.merge_tab = MergeTab()
        self.compress_tab = CompressTab()
        
        # Add tabs
        self.tab_widget.addTab(self.split_tab, "Split")
        self.tab_widget.addTab(self.merge_tab, "Merge")
        self.tab_widget.addTab(self.compress_tab, "Compress")
        
        # Set keyboard shortcuts for tabs
        self.tab_widget.setTabToolTip(0, "Ctrl+1")
        self.tab_widget.setTabToolTip(1, "Ctrl+2")
        self.tab_widget.setTabToolTip(2, "Ctrl+3")
        
        layout.addWidget(self.tab_widget)
        
        # Menu bar
        self.create_menu_bar()
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")
        
        # Keyboard shortcuts
        self.setup_shortcuts()
        
    def create_menu_bar(self):
        """Create application menu bar."""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("&File")
        
        exit_action = QAction("E&xit", self)
        exit_action.setShortcut(QKeySequence("Ctrl+Q"))
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Help menu
        help_menu = menubar.addMenu("&Help")
        
        about_action = QAction("&About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
        
    def setup_shortcuts(self):
        """Setup keyboard shortcuts."""
        # Tab shortcuts
        shortcut_1 = QAction(self)
        shortcut_1.setShortcut(QKeySequence("Ctrl+1"))
        shortcut_1.triggered.connect(lambda: self.tab_widget.setCurrentIndex(0))
        self.addAction(shortcut_1)
        
        shortcut_2 = QAction(self)
        shortcut_2.setShortcut(QKeySequence("Ctrl+2"))
        shortcut_2.triggered.connect(lambda: self.tab_widget.setCurrentIndex(1))
        self.addAction(shortcut_2)
        
        shortcut_3 = QAction(self)
        shortcut_3.setShortcut(QKeySequence("Ctrl+3"))
        shortcut_3.triggered.connect(lambda: self.tab_widget.setCurrentIndex(2))
        self.addAction(shortcut_3)
        
    def show_about(self):
        """Show about dialog."""
        QMessageBox.about(
            self,
            "About PDF Tool",
            f"<h2>PDF Tool v{__version__}</h2>"
            "<p>A professional tool for PDF manipulation.</p>"
            "<p>Features:</p>"
            "<ul>"
            "<li>Split PDFs by page ranges</li>"
            "<li>Merge multiple PDFs</li>"
            "<li>Compress PDFs with multiple levels</li>"
            "</ul>"
            "<p>Built with PyQt6</p>"
        )
        
    def load_settings(self):
        """Load application settings."""
        # Restore window geometry
        geometry = self.settings.value("geometry")
        if geometry:
            self.restoreGeometry(geometry)
            
    def closeEvent(self, event):
        """Handle window close event."""
        # Save settings
        self.settings.setValue("geometry", self.saveGeometry())
        
        # Stop any running workers
        self.split_tab.stop_worker()
        self.merge_tab.stop_worker()
        self.compress_tab.stop_worker()
        
        event.accept()
