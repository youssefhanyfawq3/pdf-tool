"""
Filename generation utilities.
"""

from pathlib import Path
from typing import Optional


def generate_split_filename(base_name: str, part_number: int, padding: int = 3) -> str:
    """
    Generate filename for split PDF parts.
    
    Args:
        base_name: Base name for the file
        part_number: Part number (1-based)
        padding: Number of digits to pad with zeros
        
    Returns:
        Formatted filename (e.g., "document_part_001.pdf")
    """
    return f"{base_name}_part_{part_number:0{padding}d}.pdf"


def generate_timestamped_filename(base_name: str, suffix: str = "") -> str:
    """
    Generate filename with timestamp.
    
    Args:
        base_name: Base name for the file
        suffix: Optional suffix to add before extension
        
    Returns:
        Filename with timestamp
    """
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    if suffix:
        return f"{base_name}_{suffix}_{timestamp}.pdf"
    return f"{base_name}_{timestamp}.pdf"
