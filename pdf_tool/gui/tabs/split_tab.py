"""
Split tab implementation for PDF Tool GUI.
"""

import re
import math
from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QSpinBox, QLineEdit, QFileDialog,
    QGroupBox, QCheckBox, QMessageBox, QProgressBar,
    QComboBox, QFrame, QTextEdit
)
from PyQt6.QtCore import Qt

from pdf_tool.gui.widgets.log_window import LogWindow
from pdf_tool.gui.workers import PDFSplitWorker, PDFExtractWorker
from pdf_tool.core.pdf_utils import validate_pdf


class SplitTab(QWidget):
    """Tab for splitting or extracting pages from PDF files."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.worker = None
        self.setup_ui()
        
    def setup_ui(self):
        """Initialize the split tab UI."""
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
        
        # Drag drop hint
        hint_label = QLabel("Or drag and drop a PDF file here")
        hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint_label.setStyleSheet("color: gray; font-style: italic;")
        input_layout.addWidget(hint_label)
        
        layout.addWidget(input_group)
        
        # Mode selection
        mode_group = QGroupBox("Operation Mode")
        mode_layout = QVBoxLayout(mode_group)
        
        mode_selector_layout = QHBoxLayout()
        mode_selector_layout.addWidget(QLabel("Mode:"))
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["Equal Split", "Extract Ranges"])
        self.mode_combo.currentTextChanged.connect(self.on_mode_changed)
        mode_selector_layout.addWidget(self.mode_combo)
        mode_selector_layout.addStretch()
        mode_layout.addLayout(mode_selector_layout)
        
        # Equal split options
        self.equal_split_frame = QFrame()
        equal_layout = QVBoxLayout(self.equal_split_frame)
        
        range_layout = QHBoxLayout()
        range_layout.addWidget(QLabel("Pages per file:"))
        self.page_range = QSpinBox()
        self.page_range.setRange(1, 9999)
        self.page_range.setValue(10)
        self.page_range.setSuffix(" pages")
        range_layout.addWidget(self.page_range)
        range_layout.addStretch()
        equal_layout.addLayout(range_layout)
        
        equal_desc = QLabel("Divides the PDF into equal parts based on page count")
        equal_desc.setStyleSheet("color: gray; font-size: 10px;")
        equal_layout.addWidget(equal_desc)
        
        mode_layout.addWidget(self.equal_split_frame)
        
        # Extract ranges options
        self.extract_frame = QFrame()
        extract_layout = QVBoxLayout(self.extract_frame)
        
        ranges_layout = QHBoxLayout()
        ranges_layout.addWidget(QLabel("Page ranges:"))
        self.ranges_input = QLineEdit()
        self.ranges_input.setPlaceholderText("e.g., 5-10,15,20-25 or 'all'")
        ranges_layout.addWidget(self.ranges_input)
        extract_layout.addLayout(ranges_layout)
        
        # Examples
        examples_text = QTextEdit()
        examples_text.setReadOnly(True)
        examples_text.setMaximumHeight(80)
        examples_text.setPlainText(
            "Examples:\n"
            "  5-10      → Extract pages 5 to 10\n"
            "  5,10,15   → Extract pages 5, 10, and 15\n"
            "  1-5,10,20-25 → Extract ranges 1-5, page 10, and 20-25\n"
            "  all       → Extract all pages (same as 1-last)"
        )
        examples_text.setStyleSheet("background-color: #f5f5f5; font-size: 9px;")
        extract_layout.addWidget(examples_text)
        
        self.extract_frame.setVisible(False)
        mode_layout.addWidget(self.extract_frame)
        
        layout.addWidget(mode_group)
        
        # Output options
        output_group = QGroupBox("Output Options")
        output_layout = QVBoxLayout(output_group)
        
        # Output directory
        dir_layout = QHBoxLayout()
        dir_layout.addWidget(QLabel("Output directory:"))
        self.output_dir = QLineEdit()
        self.output_dir.setPlaceholderText("Select output directory...")
        self.btn_output = QPushButton("Browse...")
        self.btn_output.clicked.connect(self.browse_output)
        dir_layout.addWidget(self.output_dir)
        dir_layout.addWidget(self.btn_output)
        output_layout.addLayout(dir_layout)
        
        # Prefix
        prefix_layout = QHBoxLayout()
        prefix_layout.addWidget(QLabel("Filename prefix:"))
        self.prefix = QLineEdit()
        self.prefix.setPlaceholderText("Optional custom prefix")
        prefix_layout.addWidget(self.prefix)
        prefix_layout.addStretch()
        output_layout.addLayout(prefix_layout)
        
        # Dry run checkbox
        self.dry_run = QCheckBox("Dry run (preview only)")
        output_layout.addWidget(self.dry_run)
        
        layout.addWidget(output_group)
        
        # Progress bar
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        layout.addWidget(self.progress)
        
        # Execute button
        self.btn_execute = QPushButton("Execute")
        self.btn_execute.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                padding: 10px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
            QPushButton:disabled {
                background-color: #BDBDBD;
            }
        """)
        self.btn_execute.clicked.connect(self.execute_operation)
        layout.addWidget(self.btn_execute)
        
        # Log window
        log_group = QGroupBox("Operation Log")
        log_layout = QVBoxLayout(log_group)
        self.log_window = LogWindow()
        log_layout.addWidget(self.log_window)
        
        # Clear log button
        self.btn_clear_log = QPushButton("Clear Log")
        self.btn_clear_log.clicked.connect(self.log_window.clear_log)
        log_layout.addWidget(self.btn_clear_log)
        
        layout.addWidget(log_group)
        
        # Enable drag-drop on input line
        self.input_file.setAcceptDrops(True)
        self.input_file.dragEnterEvent = self.drag_enter_event
        self.input_file.dropEvent = self.drop_event
        
    def on_mode_changed(self, mode: str):
        """Handle mode selection change."""
        if mode == "Equal Split":
            self.equal_split_frame.setVisible(True)
            self.extract_frame.setVisible(False)
            self.btn_execute.setText("Split PDF")
        else:
            self.equal_split_frame.setVisible(False)
            self.extract_frame.setVisible(True)
            self.btn_execute.setText("Extract Pages")
        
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
            # Auto-set output directory to same as input
            output_path = Path(file_path).parent
            self.output_dir.setText(str(output_path))
            # Auto-set prefix from filename
            self.prefix.setPlaceholderText(Path(file_path).stem)
            self.log_window.info(f"Selected: {file_path}")
        else:
            QMessageBox.warning(self, "Invalid File", "The selected file is not a valid PDF.")
            
    def browse_output(self):
        """Browse for output directory."""
        dir_path = QFileDialog.getExistingDirectory(
            self,
            "Select Output Directory",
            self.output_dir.text() or ""
        )
        if dir_path:
            self.output_dir.setText(dir_path)
    
    def parse_ranges(self, range_str: str, total_pages: int) -> list:
        """Parse page ranges string into list of (start, end) tuples."""
        if not range_str or range_str.lower() == 'all':
            return [(0, total_pages - 1)]
        
        ranges = []
        parts = [p.strip() for p in range_str.split(',')]
        
        for part in parts:
            if '-' in part:
                # Range like "5-10"
                match = re.match(r'(\d+)\s*-\s*(\d+)', part)
                if match:
                    start = int(match.group(1)) - 1
                    end = int(match.group(2)) - 1
                    start = max(0, min(start, total_pages - 1))
                    end = max(0, min(end, total_pages - 1))
                    if start <= end:
                        ranges.append((start, end))
            else:
                # Single page
                try:
                    page = int(part) - 1
                    if 0 <= page < total_pages:
                        ranges.append((page, page))
                except ValueError:
                    continue
        
        return ranges
    
    def format_ranges(self, ranges: list) -> str:
        """Format ranges for display."""
        parts = []
        for start, end in ranges:
            if start == end:
                parts.append(f"{start + 1}")
            else:
                parts.append(f"{start + 1}-{end + 1}")
        return ", ".join(parts)
            
    def execute_operation(self):
        """Execute the split or extract operation."""
        # Validate inputs
        input_file = self.input_file.text()
        if not input_file:
            QMessageBox.warning(self, "Missing Input", "Please select an input PDF file.")
            return
            
        output_dir = self.output_dir.text()
        if not output_dir:
            QMessageBox.warning(self, "Missing Output", "Please select an output directory.")
            return
        
        mode = self.mode_combo.currentText()
        prefix = self.prefix.text() or None
        
        # Clear log if not dry run
        if not self.dry_run.isChecked():
            self.log_window.clear_log()
        
        self.log_window.info(f"Starting {mode.lower()} operation...")
        self.log_window.info(f"Input: {input_file}")
        self.log_window.info(f"Output directory: {output_dir}")
        
        try:
            from pypdf import PdfReader
            reader = PdfReader(input_file)
            total_pages = len(reader.pages)
            
            if mode == "Equal Split":
                page_range = self.page_range.value()
                num_parts = math.ceil(total_pages / page_range)
                ranges = [(i * page_range, min((i + 1) * page_range - 1, total_pages - 1)) 
                         for i in range(num_parts)]
                self.log_window.info(f"Mode: Equal split ({page_range} pages per file)")
            else:
                range_str = self.ranges_input.text()
                ranges = self.parse_ranges(range_str, total_pages)
                if not ranges:
                    QMessageBox.warning(self, "Invalid Ranges", "No valid page ranges specified.")
                    return
                num_parts = len(ranges)
                self.log_window.info(f"Mode: Extract ranges ({self.format_ranges(ranges)})")
            
            self.log_window.info(f"Total pages in PDF: {total_pages}")
            self.log_window.info(f"Number of output files: {num_parts}")
            
            if self.dry_run.isChecked():
                self.perform_dry_run(ranges, prefix, input_file)
            else:
                self.perform_operation(input_file, ranges, output_dir, prefix, mode)
                
        except Exception as e:
            self.log_window.error(f"Error: {str(e)}")
            QMessageBox.critical(self, "Error", str(e))
            
    def perform_dry_run(self, ranges: list, prefix: str, input_file: str):
        """Perform a dry run to preview results."""
        base_name = prefix if prefix else Path(input_file).stem
        padding = max(3, len(str(len(ranges))))
        
        self.log_window.info("")
        self.log_window.info("DRY RUN - Files that would be created:")
        
        for i, (start, end) in enumerate(ranges):
            from pdf_tool.utils.naming import generate_split_filename
            filename = generate_split_filename(base_name, i + 1, padding)
            if start == end:
                self.log_window.info(f"  {filename} (page {start + 1})")
            else:
                self.log_window.info(f"  {filename} (pages {start + 1}-{end + 1})")
            
    def perform_operation(self, input_file: str, ranges: list, output_dir: str, prefix: str, mode: str):
        """Perform the actual operation."""
        # Create appropriate worker
        if mode == "Equal Split":
            page_range = ranges[0][1] - ranges[0][0] + 1 if ranges else 1
            self.worker = PDFSplitWorker(input_file, page_range, output_dir, prefix)
        else:
            self.worker = PDFExtractWorker(input_file, ranges, output_dir, prefix)
        
        # Connect signals
        self.worker.progress.connect(self.on_progress)
        self.worker.log.connect(self.on_log)
        self.worker.finished.connect(self.on_finished)
        
        # Update UI
        self.btn_execute.setEnabled(False)
        self.btn_execute.setText("Processing...")
        self.progress.setVisible(True)
        self.progress.setRange(0, len(ranges))
        self.progress.setValue(0)
        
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
        mode = self.mode_combo.currentText()
        self.btn_execute.setText("Split PDF" if mode == "Equal Split" else "Extract Pages")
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
