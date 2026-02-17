"""
Merge tab implementation for PDF Tool GUI.
"""

from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QLineEdit, QFileDialog,
    QGroupBox, QCheckBox, QMessageBox, QProgressBar
)
from PyQt6.QtCore import Qt

from pdf_tool.gui.widgets.file_list import FileListWidget
from pdf_tool.gui.widgets.log_window import LogWindow
from pdf_tool.gui.workers import PDFMergeWorker


class MergeTab(QWidget):
    """Tab for merging PDF files."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.worker = None
        self.setup_ui()
        
    def setup_ui(self):
        """Initialize the merge tab UI."""
        layout = QVBoxLayout(self)
        
        # Input files section
        input_group = QGroupBox("Input Files (drag to reorder)")
        input_layout = QVBoxLayout(input_group)
        
        # File list
        self.file_list = FileListWidget(allow_multiple=True)
        self.file_list.setMinimumHeight(150)
        input_layout.addWidget(self.file_list)
        
        # Buttons for file management
        btn_layout = QHBoxLayout()
        
        self.btn_add = QPushButton("Add Files...")
        self.btn_add.clicked.connect(self.add_files)
        btn_layout.addWidget(self.btn_add)
        
        self.btn_remove = QPushButton("Remove")
        self.btn_remove.clicked.connect(self.file_list.remove_selected)
        btn_layout.addWidget(self.btn_remove)
        
        self.btn_up = QPushButton("Move Up")
        self.btn_up.clicked.connect(self.file_list.move_up)
        btn_layout.addWidget(self.btn_up)
        
        self.btn_down = QPushButton("Move Down")
        self.btn_down.clicked.connect(self.file_list.move_down)
        btn_layout.addWidget(self.btn_down)
        
        self.btn_clear = QPushButton("Clear All")
        self.btn_clear.clicked.connect(self.file_list.clear_all)
        btn_layout.addWidget(self.btn_clear)
        
        btn_layout.addStretch()
        input_layout.addLayout(btn_layout)
        
        # Drag hint
        hint = QLabel("Drag and drop files here or click 'Add Files...'")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setStyleSheet("color: gray; font-style: italic;")
        input_layout.addWidget(hint)
        
        layout.addWidget(input_group)
        
        # Output section
        output_group = QGroupBox("Output")
        output_layout = QVBoxLayout(output_group)
        
        # Output file
        file_layout = QHBoxLayout()
        file_layout.addWidget(QLabel("Output file:"))
        self.output_file = QLineEdit()
        self.output_file.setPlaceholderText("Select output file...")
        self.btn_output = QPushButton("Browse...")
        self.btn_output.clicked.connect(self.browse_output)
        file_layout.addWidget(self.output_file)
        file_layout.addWidget(self.btn_output)
        output_layout.addLayout(file_layout)
        
        # Bookmarks checkbox
        self.add_bookmarks = QCheckBox("Add bookmarks for each source file")
        output_layout.addWidget(self.add_bookmarks)
        
        layout.addWidget(output_group)
        
        # Progress bar
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        layout.addWidget(self.progress)
        
        # Execute button
        self.btn_execute = QPushButton("Merge PDFs")
        self.btn_execute.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                padding: 10px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #388E3C;
            }
            QPushButton:disabled {
                background-color: #BDBDBD;
            }
        """)
        self.btn_execute.clicked.connect(self.execute_merge)
        layout.addWidget(self.btn_execute)
        
        # Log window
        log_group = QGroupBox("Operation Log")
        log_layout = QVBoxLayout(log_group)
        self.log_window = LogWindow()
        log_layout.addWidget(self.log_window)
        
        self.btn_clear_log = QPushButton("Clear Log")
        self.btn_clear_log.clicked.connect(self.log_window.clear_log)
        log_layout.addWidget(self.btn_clear_log)
        
        layout.addWidget(log_group)
        
    def add_files(self):
        """Add files via dialog."""
        self.file_list.add_files_dialog()
        
    def browse_output(self):
        """Browse for output file."""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Merged PDF",
            "merged.pdf",
            "PDF Files (*.pdf);;All Files (*)"
        )
        if file_path:
            # Ensure .pdf extension
            if not file_path.lower().endswith('.pdf'):
                file_path += '.pdf'
            self.output_file.setText(file_path)
            
    def execute_merge(self):
        """Execute the merge operation."""
        # Get files
        files = self.file_list.get_files()
        if not files:
            QMessageBox.warning(self, "No Files", "Please add at least one PDF file.")
            return
            
        output_file = self.output_file.text()
        if not output_file:
            QMessageBox.warning(self, "No Output", "Please select an output file.")
            return
            
        # Clear log
        self.log_window.clear_log()
        self.log_window.info(f"Starting merge operation...")
        self.log_window.info(f"Files to merge: {len(files)}")
        
        # Create worker
        add_bookmarks = self.add_bookmarks.isChecked()
        self.worker = PDFMergeWorker(files, output_file, add_bookmarks)
        
        # Connect signals
        self.worker.progress.connect(self.on_progress)
        self.worker.log.connect(self.on_log)
        self.worker.finished.connect(self.on_finished)
        
        # Update UI
        self.btn_execute.setEnabled(False)
        self.btn_execute.setText("Merging...")
        self.progress.setVisible(True)
        self.progress.setRange(0, len(files))
        
        # Start worker
        self.worker.start()
        
    def on_progress(self, current: int, total: int):
        """Handle progress update."""
        self.progress.setValue(current)
        
    def on_log(self, message: str):
        """Handle log message."""
        self.log_window.info(message)
        
    def on_finished(self, success: bool, message: str):
        """Handle worker completion."""
        self.btn_execute.setEnabled(True)
        self.btn_execute.setText("Merge PDFs")
        self.progress.setVisible(False)
        
        if success:
            self.log_window.success(message)
            QMessageBox.information(self, "Success", message)
        else:
            self.log_window.error(message)
            QMessageBox.critical(self, "Error", message)
            
        self.worker = None
        
    def stop_worker(self):
        """Stop running worker."""
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait(1000)
