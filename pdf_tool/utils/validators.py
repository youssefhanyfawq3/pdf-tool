"""
Input validation utilities.
"""

from pathlib import Path
from typing import List, Union, Optional


def validate_page_range(range_value: int) -> bool:
    """
    Validate that a page range value is valid.
    
    Args:
        range_value: Number of pages per split
        
    Returns:
        True if valid, False otherwise
    """
    return isinstance(range_value, int) and range_value >= 1


def validate_input_files(file_paths: List[Union[str, Path]]) -> List[Path]:
    """
    Validate a list of input file paths.
    
    Args:
        file_paths: List of file paths to validate
        
    Returns:
        List of validated Path objects
        
    Raises:
        ValueError: If any file is invalid
    """
    validated = []
    errors = []
    
    for file_path in file_paths:
        path = Path(file_path)
        
        if not path.exists():
            errors.append(f"File not found: {file_path}")
        elif not path.is_file():
            errors.append(f"Not a file: {file_path}")
        elif path.suffix.lower() != '.pdf':
            errors.append(f"Not a PDF file: {file_path}")
        else:
            validated.append(path)
    
    if errors:
        raise ValueError("\n".join(errors))
    
    return validated


def validate_compression_level(level: str) -> bool:
    """
    Validate compression level.
    
    Args:
        level: Compression level string
        
    Returns:
        True if valid, False otherwise
    """
    valid_levels = ['light', 'medium', 'aggressive']
    return level.lower() in valid_levels
