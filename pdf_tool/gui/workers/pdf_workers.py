"""
PDF Worker threads for background processing.

These workers run PDF operations in separate threads
to keep the GUI responsive and provide real-time updates.
"""

import math
from pathlib import Path
from PyQt6.QtCore import QThread, pyqtSignal
from pypdf import PdfReader, PdfWriter
import pikepdf
from PIL import Image
import io


class PDFSplitWorker(QThread):
    """
    Worker thread for splitting PDFs.
    
    Signals:
        progress: Emitted with (current, total) progress
        log: Emitted with log message string
        finished: Emitted with (success: bool, message: str)
    """
    
    progress = pyqtSignal(int, int)
    log = pyqtSignal(str)
    finished = pyqtSignal(bool, str)
    
    def __init__(self, input_file: str, page_range: int, output_dir: str, prefix: str = None):
        super().__init__()
        self.input_file = input_file
        self.page_range = page_range
        self.output_dir = output_dir
        self.prefix = prefix
        self._is_running = True
        
    def run(self):
        """Execute the split operation."""
        try:
            input_path = Path(self.input_file)
            output_path = Path(self.output_dir)
            
            # Validate
            if not input_path.exists():
                self.finished.emit(False, f"File not found: {self.input_file}")
                return
                
            # Read PDF
            self.log.emit(f"Reading PDF: {input_path.name}")
            reader = PdfReader(str(input_path))
            total_pages = len(reader.pages)
            
            base_name = self.prefix if self.prefix else input_path.stem
            num_parts = math.ceil(total_pages / self.page_range)
            padding = max(3, len(str(num_parts)))
            
            self.log.emit(f"Total pages: {total_pages}, Parts: {num_parts}")
            
            # Create output directory
            output_path.mkdir(parents=True, exist_ok=True)
            
            # Split
            for i in range(num_parts):
                if not self._is_running:
                    self.finished.emit(False, "Operation cancelled")
                    return
                    
                writer = PdfWriter()
                start_idx = i * self.page_range
                end_idx = min((i + 1) * self.page_range, total_pages)
                
                for page_num in range(start_idx, end_idx):
                    writer.add_page(reader.pages[page_num])
                
                # Generate filename
                part_num = i + 1
                filename = f"{base_name}_part_{part_num:0{padding}d}.pdf"
                output_file = output_path / filename
                
                # Write
                with open(output_file, 'wb') as f:
                    writer.write(f)
                
                self.log.emit(f"Created: {filename} (pages {start_idx + 1}-{end_idx})")
                self.progress.emit(i + 1, num_parts)
            
            self.finished.emit(True, f"Successfully split into {num_parts} files")
            
        except Exception as e:
            self.finished.emit(False, f"Error: {str(e)}")
            
    def stop(self):
        """Request worker to stop."""
        self._is_running = False


class PDFMergeWorker(QThread):
    """
    Worker thread for merging PDFs.
    
    Signals:
        progress: Emitted with (current, total) progress
        log: Emitted with log message string
        finished: Emitted with (success: bool, message: str)
    """
    
    progress = pyqtSignal(int, int)
    log = pyqtSignal(str)
    finished = pyqtSignal(bool, str)
    
    def __init__(self, input_files: list, output_file: str, add_bookmarks: bool = False):
        super().__init__()
        self.input_files = input_files
        self.output_file = output_file
        self.add_bookmarks = add_bookmarks
        self._is_running = True
        
    def run(self):
        """Execute the merge operation."""
        try:
            if not self.input_files:
                self.finished.emit(False, "No input files provided")
                return
                
            self.log.emit(f"Merging {len(self.input_files)} PDFs...")
            
            writer = PdfWriter()
            bookmarks = []
            current_page = 0
            
            for i, file_path in enumerate(self.input_files):
                if not self._is_running:
                    self.finished.emit(False, "Operation cancelled")
                    return
                    
                file_path = Path(file_path)
                self.log.emit(f"Processing: {file_path.name}")
                
                reader = PdfReader(str(file_path))
                num_pages = len(reader.pages)
                
                if self.add_bookmarks:
                    bookmarks.append((str(file_path.stem), current_page))
                
                writer.append(reader)
                current_page += num_pages
                
                self.progress.emit(i + 1, len(self.input_files))
            
            # Add bookmarks
            if self.add_bookmarks and bookmarks:
                for title, page in bookmarks:
                    writer.add_outline_item(title, page)
            
            # Write output
            self.log.emit(f"Writing output: {Path(self.output_file).name}")
            with open(self.output_file, 'wb') as f:
                writer.write(f)
            
            total_pages = len(writer.pages)
            self.finished.emit(True, f"Merged {len(self.input_files)} files, {total_pages} pages total")
            
        except Exception as e:
            self.finished.emit(False, f"Error: {str(e)}")
            
    def stop(self):
        """Request worker to stop."""
        self._is_running = False


class PDFCompressWorker(QThread):
    """
    Worker thread for compressing PDFs.
    
    Signals:
        progress: Emitted with (current, total) progress
        log: Emitted with log message string
        stats: Emitted with compression statistics dict
        finished: Emitted with (success: bool, message: str)
    """
    
    progress = pyqtSignal(int, int)
    log = pyqtSignal(str)
    stats = pyqtSignal(dict)
    finished = pyqtSignal(bool, str)
    
    def __init__(self, input_file: str, output_file: str, level: str = 'medium',
                 image_quality: int = 60, dpi: int = 150):
        super().__init__()
        self.input_file = input_file
        self.output_file = output_file
        self.level = level
        self.image_quality = image_quality
        self.dpi = dpi
        self._is_running = True
        
    def run(self):
        """Execute the compress operation."""
        try:
            input_path = Path(self.input_file)
            output_path = Path(self.output_file)
            
            if not input_path.exists():
                self.finished.emit(False, f"File not found: {self.input_file}")
                return
            
            input_size = input_path.stat().st_size
            self.log.emit(f"Input size: {self.format_size(input_size)}")
            self.log.emit(f"Compression level: {self.level}")
            
            # Open PDF
            pdf = pikepdf.open(str(input_path))
            
            if self.level == 'light':
                self.log.emit("Applying light compression...")
            elif self.level == 'medium':
                self.log.emit("Applying medium compression...")
                self.compress_medium(pdf)
            elif self.level == 'aggressive':
                self.log.emit("Applying aggressive compression...")
                self.log.emit(f"  Image quality: {self.image_quality}%")
                self.log.emit(f"  Target DPI: {self.dpi}")
                self.compress_aggressive(pdf)
            
            # Save
            self.log.emit("Saving compressed PDF...")
            pdf.save(
                str(output_path),
                linearize=True,
                object_stream_mode=pikepdf.ObjectStreamMode.generate
            )
            pdf.close()
            
            # Calculate stats
            output_size = output_path.stat().st_size
            saved_bytes = input_size - output_size
            saved_percent = (saved_bytes / input_size) * 100 if input_size > 0 else 0
            
            stats = {
                'original_size': input_size,
                'compressed_size': output_size,
                'saved_bytes': saved_bytes,
                'saved_percent': saved_percent
            }
            self.stats.emit(stats)
            
            message = f"Saved {self.format_size(saved_bytes)} ({saved_percent:.1f}%)"
            self.finished.emit(True, message)
            
        except Exception as e:
            self.finished.emit(False, f"Error: {str(e)}")
            
    def compress_medium(self, pdf):
        """Apply medium compression optimizations."""
        pass  # Basic optimization handled by pikepdf on save
        
    def compress_aggressive(self, pdf):
        """Apply aggressive compression with image optimization."""
        image_count = 0
        optimized_count = 0
        
        for page_num, page in enumerate(pdf.pages):
            if not self._is_running:
                return
                
            if "/Resources" not in page:
                continue
                
            resources = page.Resources
            if "/XObject" not in resources:
                continue
                
            xobjects = resources.XObject
            
            for name in list(xobjects.keys()):
                try:
                    xobj = xobjects[name]
                    
                    if xobj.get("/Subtype") != "/Image":
                        continue
                    
                    image_count += 1
                    
                    # Get image properties
                    width = int(xobj.get("/Width", 0))
                    height = int(xobj.get("/Height", 0))
                    
                    if width == 0 or height == 0:
                        continue
                    
                    # Process image
                    try:
                        pdf_image = pikepdf.PdfImage(xobj)
                        pil_image = pdf_image.as_pil_image()
                        
                        # Downsample if needed
                        current_dpi = max(width, height) / 8.5
                        if current_dpi > self.dpi * 1.5:
                            scale = self.dpi / current_dpi
                            new_width = max(1, int(width * scale))
                            new_height = max(1, int(height * scale))
                            pil_image = pil_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
                        
                        # Convert and compress
                        if pil_image.mode in ('RGBA', 'P'):
                            pil_image = pil_image.convert('RGB')
                        
                        img_buffer = io.BytesIO()
                        pil_image.save(img_buffer, format='JPEG', quality=self.image_quality, optimize=True)
                        compressed_data = img_buffer.getvalue()
                        
                        # Replace in PDF
                        xobj.write(compressed_data, filter=pikepdf.Name("/DCTDecode"))
                        
                        optimized_count += 1
                        
                    except Exception as e:
                        self.log.emit(f"Warning: Could not process image: {e}")
                        continue
                    
                except Exception as e:
                    continue
            
            self.progress.emit(page_num + 1, len(pdf.pages))
        
        self.log.emit(f"Images optimized: {optimized_count}/{image_count}")
            
    def stop(self):
        """Request worker to stop."""
        self._is_running = False
        
    @staticmethod
    def format_size(size_bytes: int) -> str:
        """Format file size in human-readable format."""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"


class PDFExtractWorker(QThread):
    """
    Worker thread for extracting specific page ranges from PDFs.
    
    Signals:
        progress: Emitted with (current, total) progress
        log: Emitted with log message string
        finished: Emitted with (success: bool, message: str)
    """
    
    progress = pyqtSignal(int, int)
    log = pyqtSignal(str)
    finished = pyqtSignal(bool, str)
    
    def __init__(self, input_file: str, ranges: list, output_dir: str, prefix: str = None):
        super().__init__()
        self.input_file = input_file
        self.ranges = ranges  # List of (start, end) tuples
        self.output_dir = output_dir
        self.prefix = prefix
        self._is_running = True
        
    def run(self):
        """Execute the extract operation."""
        try:
            input_path = Path(self.input_file)
            output_path = Path(self.output_dir)
            
            # Validate
            if not input_path.exists():
                self.finished.emit(False, f"File not found: {self.input_file}")
                return
            
            # Read PDF
            self.log.emit(f"Reading PDF: {input_path.name}")
            reader = PdfReader(str(input_path))
            
            base_name = self.prefix if self.prefix else input_path.stem
            num_parts = len(self.ranges)
            padding = max(3, len(str(num_parts)))
            
            self.log.emit(f"Extracting {num_parts} range(s)")
            
            # Create output directory
            output_path.mkdir(parents=True, exist_ok=True)
            
            # Extract each range
            for i, (start_idx, end_idx) in enumerate(self.ranges):
                if not self._is_running:
                    self.finished.emit(False, "Operation cancelled")
                    return
                
                writer = PdfWriter()
                
                # Add pages
                for page_num in range(start_idx, end_idx + 1):
                    writer.add_page(reader.pages[page_num])
                
                # Generate filename
                part_num = i + 1
                filename = f"{base_name}_part_{part_num:0{padding}d}.pdf"
                output_file = output_path / filename
                
                # Write
                with open(output_file, 'wb') as f:
                    writer.write(f)
                
                # Log
                if start_idx == end_idx:
                    self.log.emit(f"Created: {filename} (page {start_idx + 1})")
                else:
                    self.log.emit(f"Created: {filename} (pages {start_idx + 1}-{end_idx + 1})")
                
                self.progress.emit(i + 1, num_parts)
            
            self.finished.emit(True, f"Successfully extracted {num_parts} file(s)")
            
        except Exception as e:
            self.finished.emit(False, f"Error: {str(e)}")
            
    def stop(self):
        """Request worker to stop."""
        self._is_running = False
