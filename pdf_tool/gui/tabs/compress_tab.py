"""
Compress tab implementation for PDF Tool GUI.
"""

from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QLineEdit, QFileDialog,
    QGroupBox, QComboBox, QSpinBox, QMessageBox, 
    QProgressBar, QSlider, QFrame
)
from PyQt6.QtCore import Qt

from pdf_tool.gui.widgets.file_list import FileListWidget
from pdf_tool.gui.widgets.log_window import LogWindow
from pdf_tool.gui.workers import PDFCompressWorker
from pdf_tool.core.pdf_utils import validate_pdf


class CompressTab(QWidget):
    """Tab for compressing PDF files."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.worker = None
        self.setup_ui()
        
    def setup_ui(self):
        """Initialize the compress tab UI."""
        layout = QVBoxLayout(self)
        
        # Input section
        input_group = QGroupBox("Input PDF")
        input_layout = QVBoxLayout(input_group)
        
        # File selection
        file_layout = QHBoxLayout()
        self.input_file = QLineEdit()
        self.input_file.setPlaceholderText("Select a PDF file...")
        self.input_file.setReadOnly(True)
        
        self.btn_browse = QPushButton("Browse...")
        self.btn_browse.clicked.connect(self.browse_input)
        
        file_layout.addWidget(self.input_file)
        file_layout.addWidget(self.btn_browse)
        input_layout.addLayout(file_layout)
        
        # Drag hint
        hint = QLabel("Or drag and drop a PDF file here")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setStyleSheet("color: gray; font-style: italic;")
        input_layout.addWidget(hint)
        
        layout.addWidget(input_group)
        
        # Compression options
        options_group = QGroupBox("Compression Options")
        options_layout = QVBoxLayout(options_group)
        
        # Level selection
        level_layout = QHBoxLayout()
        level_layout.addWidget(QLabel("Compression level:"))
        self.compression_level = QComboBox()
        self.compression_level.addItems(["Light", "Medium", "Aggressive"])
        self.compression_level.setCurrentText("Medium")
        self.compression_level.currentTextChanged.connect(self.on_level_changed)
        level_layout.addWidget(self.compression_level)
        level_layout.addStretch()
        options_layout.addLayout(level_layout)
        
        # Description label
        self.level_description = QLabel(
            "Medium: + Optimize fonts, lossless image optimization"
        )
        self.level_description.setStyleSheet("color: gray; font-size: 10px;")
        self.level_description.setWordWrap(True)
        options_layout.addWidget(self.level_description)
        
        # Aggressive options (hidden by default)
        self.aggressive_frame = QFrame()
        aggressive_layout = QVBoxLayout(self.aggressive_frame)
        
        # Quality slider
        quality_layout = QHBoxLayout()
        quality_layout.addWidget(QLabel("JPEG Quality:"))
        self.quality_slider = QSlider(Qt.Orientation.Horizontal)
        self.quality_slider.setRange(1, 100)
        self.quality_slider.setValue(60)
        self.quality_slider.valueChanged.connect(self.on_quality_changed)
        quality_layout.addWidget(self.quality_slider)
        self.quality_label = QLabel("60%")
        quality_layout.addWidget(self.quality_label)
        aggressive_layout.addLayout(quality_layout)
        
        # DPI selection
        dpi_layout = QHBoxLayout()
        dpi_layout.addWidget(QLabel("Target DPI:"))
        self.dpi_spin = QSpinBox()
        self.dpi_spin.setRange(72, 300)
        self.dpi_spin.setValue(150)
        self.dpi_spin.setSuffix(" DPI")
        dpi_layout.addWidget(self.dpi_spin)
        dpi_layout.addStretch()
        aggressive_layout.addLayout(dpi_layout)
        
        options_layout.addWidget(self.aggressive_frame)
        self.aggressive_frame.setVisible(False)
        
        layout.addWidget(options_group)
        
        # Output section
        output_group = QGroupBox("Output")
        output_layout = QVBoxLayout(output_group)
        
        file_layout = QHBoxLayout()
        file_layout.addWidget(QLabel("Output file:"))
        self.output_file = QLineEdit()
        self.output_file.setPlaceholderText("Select output file...")
        self.btn_output = QPushButton("Browse...")
        self.btn_output.clicked.connect(self.browse_output)
        file_layout.addWidget(self.output_file)
        file_layout.addWidget(self.btn_output)
        output_layout.addLayout(file_layout)
        
        layout.addWidget(output_group)
        
        # Progress bar
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        layout.addWidget(self.progress)
        
        # Execute button
        self.btn_execute = QPushButton("Compress PDF")
        self.btn_execute.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                color: white;
                padding: 10px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #F57C00;
            }
            QPushButton:disabled {
                background-color: #BDBDBD;
            }
        """)
        self.btn_execute.clicked.connect(self.execute_compress)
        layout.addWidget(self.btn_execute)
        
        # Stats label
        self.stats_label = QLabel("")
        self.stats_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.stats_label.setStyleSheet("font-weight: bold; color: #4CAF50;")
        layout.addWidget(self.stats_label)
        
        # Log window
        log_group = QGroupBox("Operation Log")
        log_layout = QVBoxLayout(log_group)
        self.log_window = LogWindow()
        log_layout.addWidget(self.log_window)
        
        self.btn_clear_log = QPushButton("Clear Log")
        self.btn_clear_log.clicked.connect(self.log_window.clear_log)
        log_layout.addWidget(self.btn_clear_log)
        
        layout.addWidget(log_group)
        
        # Enable drag-drop
        self.input_file.setAcceptDrops(True)
        self.input_file.dragEnterEvent = self.drag_enter_event
        self.input_file.dropEvent = self.drop_event
        
    def on_level_changed(self, level: str):
        """Handle compression level change."""
        descriptions = {
            "Light": "Light: Remove duplicate objects, optimize structure",
            "Medium": "Medium: + Optimize fonts, lossless image optimization",
            "Aggressive": "Aggressive: + Downsample images, lossy compression"
        }
        self.level_description.setText(descriptions.get(level, ""))
        
        # Show/hide aggressive options
        self.aggressive_frame.setVisible(level == "Aggressive")
        
    def on_quality_changed(self, value: int):
        """Handle quality slider change."""
        self.quality_label.setText(f"{value}%")
        
    def drag_enter_event(self, event):
        """Handle drag enter."""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            
    def drop_event(self, event):
        """Handle file drop."""
        if event.mimeData().hasUrls():
            url = event.mimeData().urls()[0]
            if url.isLocalFile():
                file_path = url.toLocalFile()
                if file_path.lower().endswith('.pdf'):
                    self.set_input_file(file_path)
                    
    def browse_input(self):
        """Browse for input PDF."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select PDF File",
            "",
            "PDF Files (*.pdf);;All Files (*)"
        )
        if file_path:
            self.set_input_file(file_path)
            
    def set_input_file(self, file_path: str):
        """Set the input file path."""
        if validate_pdf(file_path):
            self.input_file.setText(file_path)
            # Auto-set output file
            path = Path(file_path)
            output = path.parent / f"{path.stem}_compressed.pdf"
            self.output_file.setText(str(output))
            self.log_window.info(f"Selected: {file_path}")
            
            # Show file size
            try:
                size = path.stat().st_size
                self.log_window.info(f"File size: {self.format_size(size)}")
            except:
                pass
        else:
            QMessageBox.warning(self, "Invalid File", "The selected file is not a valid PDF.")
            
    def browse_output(self):
        """Browse for output file."""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Compressed PDF",
            self.output_file.text() or "compressed.pdf",
            "PDF Files (*.pdf);;All Files (*)"
        )
        if file_path:
            if not file_path.lower().endswith('.pdf'):
                file_path += '.pdf'
            self.output_file.setText(file_path)
            
    def execute_compress(self):
        """Execute the compress operation."""
        input_file = self.input_file.text()
        if not input_file:
            QMessageBox.warning(self, "Missing Input", "Please select an input PDF file.")
            return
            
        output_file = self.output_file.text()
        if not output_file:
            QMessageBox.warning(self, "Missing Output", "Please select an output file.")
            return
            
        # Get options
        level = self.compression_level.currentText().lower()
        image_quality = self.quality_slider.value()
        dpi = self.dpi_spin.value()
        
        # Clear previous stats
        self.stats_label.setText("")
        self.log_window.clear_log()
        self.log_window.info(f"Starting compression...")
        self.log_window.info(f"Level: {level}")
        
        # Create worker
        self.worker = PDFCompressWorker(input_file, output_file, level, image_quality, dpi)
        
        # Connect signals
        self.worker.progress.connect(self.on_progress)
        self.worker.log.connect(self.on_log)
        self.worker.stats.connect(self.on_stats)
        self.worker.finished.connect(self.on_finished)
        
        # Update UI
        self.btn_execute.setEnabled(False)
        self.btn_execute.setText("Compressing...")
        self.progress.setVisible(True)
        
        if level == 'aggressive':
            self.progress.setRange(0, 0)  # Indeterminate initially
        else:
            self.progress.setRange(0, 100)
            
        # Start worker
        self.worker.start()
        
    def on_progress(self, current: int, total: int):
        """Handle progress update."""
        if self.progress.maximum() == 0:
            self.progress.setRange(0, total)
        self.progress.setValue(current)
        
    def on_log(self, message: str):
        """Handle log message."""
        self.log_window.info(message)
        
    def on_stats(self, stats: dict):
        """Handle compression stats."""
        saved = stats.get('saved_bytes', 0)
        percent = stats.get('saved_percent', 0)
        
        if saved > 0:
            self.stats_label.setText(f"Saved {self.format_size(saved)} ({percent:.1f}%)")
        else:
            self.stats_label.setText(f"Size increased by {self.format_size(abs(saved))}")
            self.stats_label.setStyleSheet("font-weight: bold; color: #FF9800;")
            
    def on_finished(self, success: bool, message: str):
        """Handle worker completion."""
        self.btn_execute.setEnabled(True)
        self.btn_execute.setText("Compress PDF")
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
            
    @staticmethod
    def format_size(size_bytes: int) -> str:
        """Format file size in human-readable format."""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"
