"""
File list widget with drag-drop support for PDF Tool GUI.
"""

from pathlib import Path
from PyQt6.QtWidgets import (
    QListWidget, QListWidgetItem, QAbstractItemView, 
    QMenu, QMessageBox, QFileDialog
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QAction, QKeyEvent

from pdf_tool.core.pdf_utils import validate_pdf


class FileListWidget(QListWidget):
    """
    Custom list widget for managing PDF files with drag-drop support.
    
    Features:
        - Drag and drop from OS file manager
        - Internal reordering via drag-drop
        - File validation on drop
        - Context menu for file operations
        - Multi-selection support
    
    Signals:
        files_changed: Emitted when file list changes
        file_validated: Emitted when a file passes/fails validation
    """
    
    files_changed = pyqtSignal(list)
    file_validated = pyqtSignal(str, bool)
    
    def __init__(self, parent=None, allow_multiple=True):
        super().__init__(parent)
        self.allow_multiple = allow_multiple
        self.setup_ui()
        
    def setup_ui(self):
        """Initialize the file list UI."""
        # Enable drag and drop
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setAcceptDrops(True)
        self.setDragEnabled(True)
        
        # Selection mode
        if self.allow_multiple:
            self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        else:
            self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        
        # Enable context menu
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_context_menu)
        
        # Visual settings
        self.setAlternatingRowColors(True)
        
    def dragEnterEvent(self, event):
        """Handle drag enter event."""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)
            
    def dragMoveEvent(self, event):
        """Handle drag move event."""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)
            
    def dropEvent(self, event):
        """Handle drop event from external sources."""
        mime_data = event.mimeData()
        
        if mime_data.hasUrls():
            urls = mime_data.urls()
            files_added = []
            
            for url in urls:
                if url.isLocalFile():
                    file_path = url.toLocalFile()
                    if self.add_file(file_path):
                        files_added.append(file_path)
            
            if files_added:
                event.acceptProposedAction()
                self.files_changed.emit(self.get_files())
        else:
            super().dropEvent(event)
            self.files_changed.emit(self.get_files())
            
    def add_file(self, file_path: str) -> bool:
        """
        Add a file to the list after validation.
        
        Args:
            file_path: Path to the PDF file
            
        Returns:
            True if file was added, False otherwise
        """
        path = Path(file_path)
        
        if not self.allow_multiple and self.count() > 0:
            self.clear()
            
        for i in range(self.count()):
            if self.item(i).data(Qt.ItemDataRole.UserRole) == str(path):
                return False
        
        is_valid = validate_pdf(file_path)
        self.file_validated.emit(file_path, is_valid)
        
        if not is_valid:
            return False
        
        item = QListWidgetItem()
        item.setText(f"{path.name}")
        item.setToolTip(str(path.absolute()))
        item.setData(Qt.ItemDataRole.UserRole, str(path))
        
        try:
            size = path.stat().st_size
            size_str = self.format_size(size)
            item.setStatusTip(f"Size: {size_str}")
        except:
            pass
        
        self.addItem(item)
        return True
        
    def add_files_dialog(self):
        """Open file dialog to add PDF files."""
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Select PDF Files",
            "",
            "PDF Files (*.pdf);;All Files (*)"
        )
        
        added = []
        for file_path in files:
            if self.add_file(file_path):
                added.append(file_path)
        
        if added:
            self.files_changed.emit(self.get_files())
            
    def remove_selected(self):
        """Remove selected items from the list."""
        for item in self.selectedItems():
            self.takeItem(self.row(item))
        self.files_changed.emit(self.get_files())
        
    def move_up(self):
        """Move selected items up."""
        current_row = self.currentRow()
        if current_row > 0:
            item = self.takeItem(current_row)
            self.insertItem(current_row - 1, item)
            self.setCurrentRow(current_row - 1)
            self.files_changed.emit(self.get_files())
            
    def move_down(self):
        """Move selected items down."""
        current_row = self.currentRow()
        if current_row < self.count() - 1:
            item = self.takeItem(current_row)
            self.insertItem(current_row + 1, item)
            self.setCurrentRow(current_row + 1)
            self.files_changed.emit(self.get_files())
            
    def clear_all(self):
        """Clear all items from the list."""
        self.clear()
        self.files_changed.emit([])
        
    def get_files(self) -> list:
        """Get list of all file paths."""
        files = []
        for i in range(self.count()):
            file_path = self.item(i).data(Qt.ItemDataRole.UserRole)
            if file_path:
                files.append(file_path)
        return files
        
    def show_context_menu(self, position):
        """Show context menu for file operations."""
        menu = QMenu(self)
        
        add_action = QAction("Add Files...", self)
        add_action.triggered.connect(self.add_files_dialog)
        menu.addAction(add_action)
        
        if self.selectedItems():
            menu.addSeparator()
            
            remove_action = QAction("Remove Selected", self)
            remove_action.triggered.connect(self.remove_selected)
            menu.addAction(remove_action)
            
            menu.addSeparator()
            
            move_up_action = QAction("Move Up", self)
            move_up_action.triggered.connect(self.move_up)
            menu.addAction(move_up_action)
            
            move_down_action = QAction("Move Down", self)
            move_down_action.triggered.connect(self.move_down)
            menu.addAction(move_down_action)
        
        if self.count() > 0:
            menu.addSeparator()
            clear_action = QAction("Clear All", self)
            clear_action.triggered.connect(self.clear_all)
            menu.addAction(clear_action)
        
        menu.exec(self.mapToGlobal(position))
        
    def keyPressEvent(self, event: QKeyEvent):
        """Handle keyboard shortcuts."""
        if event.key() == Qt.Key.Key_Delete:
            self.remove_selected()
        elif event.key() == Qt.Key.Key_Up and event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            self.move_up()
        elif event.key() == Qt.Key.Key_Down and event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            self.move_down()
        else:
            super().keyPressEvent(event)
            
    @staticmethod
    def format_size(size_bytes: int) -> str:
        """Format file size in human-readable format."""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"
