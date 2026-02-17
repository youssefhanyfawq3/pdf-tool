"""
Core PDF utilities shared across commands.
"""

import os
from pathlib import Path
from typing import Union
from pypdf import PdfReader


def validate_pdf(file_path: Union[str, Path]) -> bool:
    """
    Validate that a file is a valid PDF.
    
    Args:
        file_path: Path to the PDF file
        
    Returns:
        True if valid PDF, False otherwise
    """
    try:
        path = Path(file_path)
        
        # Check if file exists
        if not path.exists():
            return False
        
        # Check if it's a file
        if not path.is_file():
            return False
        
        # Check extension
        if path.suffix.lower() != '.pdf':
            return False
        
        # Try to read it as PDF
        reader = PdfReader(str(path))
        # Access pages to ensure it's readable
        _ = len(reader.pages)
        
        return True
    except Exception:
        return False


def get_pdf_info(file_path: Union[str, Path]) -> dict:
    """
    Get information about a PDF file.
    
    Args:
        file_path: Path to the PDF file
        
    Returns:
        Dictionary with PDF information
    """
    try:
        reader = PdfReader(str(file_path))
        info = reader.metadata or {}
        
        return {
            'pages': len(reader.pages),
            'author': info.get('/Author', 'Unknown'),
            'creator': info.get('/Creator', 'Unknown'),
            'producer': info.get('/Producer', 'Unknown'),
            'title': info.get('/Title', 'Unknown'),
            'subject': info.get('/Subject', 'Unknown'),
            'creation_date': info.get('/CreationDate', 'Unknown'),
        }
    except Exception as e:
        return {'error': str(e)}


def ensure_dir(dir_path: Union[str, Path]) -> Path:
    """
    Ensure a directory exists, creating it if necessary.
    
    Args:
        dir_path: Path to the directory
        
    Returns:
        Path object for the directory
    """
    path = Path(dir_path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human-readable format.
    
    Args:
        size_bytes: Size in bytes
        
    Returns:
        Human-readable string (e.g., "1.5 MB")
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} PB"
