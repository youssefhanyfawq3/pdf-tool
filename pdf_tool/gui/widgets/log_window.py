"""
Real-time log window widget for PDF Tool GUI.
"""

from PyQt6.QtWidgets import QTextEdit
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QTextCharFormat, QColor, QTextCursor


class LogWindow(QTextEdit):
    """
    Real-time log output widget with color-coded messages.
    
    Signals:
        log_message: Emitted when a new message is added
    """
    
    log_message = pyqtSignal(str, str)  # message, level
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()
        
    def setup_ui(self):
        """Initialize the log window UI."""
        self.setReadOnly(True)
        self.setPlaceholderText("Operation logs will appear here...")
        
        # Set font
        font = self.font()
        font.setFamily("Consolas")
        font.setPointSize(9)
        self.setFont(font)
        
        # Configure colors for different log levels
        self.colors = {
            'info': QColor("#2196F3"),      # Blue
            'warning': QColor("#FF9800"),   # Orange
            'error': QColor("#F44336"),     # Red
            'success': QColor("#4CAF50"),   # Green
            'default': QColor("#333333")    # Dark gray
        }
        
    def log(self, message: str, level: str = 'info'):
        """
        Add a log message with specified level.
        
        Args:
            message: The message to log
            level: Log level ('info', 'warning', 'error', 'success')
        """
        # Create format with color
        format = QTextCharFormat()
        format.setForeground(self.colors.get(level, self.colors['default']))
        
        # Insert text
        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        
        # Add timestamp
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        # Format: [HH:MM:SS] [LEVEL] Message
        prefix = f"[{timestamp}] [{level.upper()}] "
        
        cursor.insertText(prefix, format)
        cursor.insertText(message + "\n", format)
        
        # Auto-scroll to bottom
        self.setTextCursor(cursor)
        self.ensureCursorVisible()
        
        # Emit signal
        self.log_message.emit(message, level)
        
    def clear_log(self):
        """Clear all log messages."""
        self.clear()
        
    def info(self, message: str):
        """Log an info message."""
        self.log(message, 'info')
        
    def warning(self, message: str):
        """Log a warning message."""
        self.log(message, 'warning')
        
    def error(self, message: str):
        """Log an error message."""
        self.log(message, 'error')
        
    def success(self, message: str):
        """Log a success message."""
        self.log(message, 'success')
