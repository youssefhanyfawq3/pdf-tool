"""
Split command implementation.
Splits PDFs by specified page ranges or extracts specific page ranges.
"""

import re
import math
from pathlib import Path
from typing import Optional, List, Tuple

import click
from rich.console import Console
from tqdm import tqdm
from pypdf import PdfReader, PdfWriter

from pdf_tool.core.pdf_utils import validate_pdf, ensure_dir
from pdf_tool.utils.naming import generate_split_filename

console = Console()


def parse_page_ranges(range_str: str, total_pages: int) -> List[Tuple[int, int]]:
    """
    Parse a page range string into list of (start, end) tuples.
    
    Supports formats:
        - Single page: "5"
        - Range: "5-10"
        - Multiple: "5-10,15,20-25"
        - All: "all"
    
    Args:
        range_str: String describing page ranges
        total_pages: Total number of pages in PDF
        
    Returns:
        List of (start, end) tuples with 0-based indexing
    """
    if not range_str or range_str.lower() == 'all':
        return [(0, total_pages - 1)]
    
    ranges = []
    parts = [p.strip() for p in range_str.split(',')]
    
    for part in parts:
        if '-' in part:
            # Range like "5-10"
            match = re.match(r'(\d+)\s*-\s*(\d+)', part)
            if match:
                start = int(match.group(1)) - 1  # Convert to 0-based
                end = int(match.group(2)) - 1
                # Validate
                start = max(0, min(start, total_pages - 1))
                end = max(0, min(end, total_pages - 1))
                if start <= end:
                    ranges.append((start, end))
        else:
            # Single page like "5"
            try:
                page = int(part) - 1  # Convert to 0-based
                if 0 <= page < total_pages:
                    ranges.append((page, page))
            except ValueError:
                continue
    
    return ranges


def format_ranges(ranges: List[Tuple[int, int]]) -> str:
    """Format ranges for display."""
    parts = []
    for start, end in ranges:
        if start == end:
            parts.append(f"{start + 1}")
        else:
            parts.append(f"{start + 1}-{end + 1}")
    return ", ".join(parts)


@click.command(name='split')
@click.argument('input_file', type=click.Path(exists=True, dir_okay=False, readable=True))
@click.option(
    '--range', '-r', 'page_range',
    type=int,
    default=None,
    help='Number of pages per split (e.g., 10 creates files with 10 pages each)'
)
@click.option(
    '--extract', '-e', 'extract_ranges',
    type=str,
    default=None,
    help='Extract specific page ranges (e.g., "5-10,15,20-25" or "all")'
)
@click.option(
    '--output-dir', '-o',
    type=click.Path(file_okay=False, writable=True),
    default='.',
    help='Output directory for split files (default: current directory)'
)
@click.option(
    '--prefix',
    type=str,
    default=None,
    help='Custom prefix for output filenames (default: input filename base)'
)
@click.option(
    '--dry-run', '-n',
    is_flag=True,
    help='Preview what would be created without actually splitting'
)
@click.option(
    '--verbose', '-v',
    is_flag=True,
    help='Show detailed information'
)
@click.pass_context
def split_command(
    ctx: click.Context,
    input_file: str,
    page_range: Optional[int],
    extract_ranges: Optional[str],
    output_dir: str,
    prefix: Optional[str],
    dry_run: bool,
    verbose: bool
) -> None:
    """
    Split a PDF into multiple files by page ranges or extract specific pages.
    
    INPUT_FILE is the path to the PDF file to split.
    
    Two modes available:
    
    1. Equal splits (--range): Divide into equal parts
       pdf-tool split report.pdf -r 10
    
    2. Extract ranges (--extract): Extract specific pages
       pdf-tool split report.pdf -e "5-10,15,20-25"
       pdf-tool split report.pdf -e "all"
    
    Files are auto-named with zero-padding (e.g., document_part_001.pdf).
    
    Examples:
        pdf-tool split report.pdf -r 10
        pdf-tool split large.pdf -r 5 -o ./parts/ --prefix chapter
        pdf-tool split document.pdf -e "1-5,10,15-20" -o ./extracted/
        pdf-tool split document.pdf -e "all" --prefix full
        pdf-tool split document.pdf -r 20 --dry-run
    """
    # Validate that at least one mode is specified
    if page_range is None and extract_ranges is None:
        raise click.BadParameter('Please specify either --range or --extract')
    
    if page_range is not None and extract_ranges is not None:
        raise click.BadParameter('Cannot use both --range and --extract together')
    
    # Validate inputs
    input_path = Path(input_file)
    output_path = Path(output_dir)
    
    # Validate page range if provided
    if page_range is not None and page_range < 1:
        raise click.BadParameter('Range must be at least 1 page')
    
    # Validate PDF file
    if not validate_pdf(input_file):
        raise click.BadParameter(f'Invalid or corrupted PDF file: {input_file}')
    
    # Ensure output directory exists
    if not dry_run:
        ensure_dir(output_path)
    
    # Generate base name for output files
    base_name = prefix if prefix else input_path.stem
    
    try:
        # Read PDF to get page count
        reader = PdfReader(str(input_path))
        total_pages = len(reader.pages)
        
        # Determine mode and calculate ranges
        if page_range is not None:
            # Equal split mode
            mode = "split"
            num_parts = math.ceil(total_pages / page_range)
            ranges = [(i * page_range, min((i + 1) * page_range - 1, total_pages - 1)) 
                     for i in range(num_parts)]
        else:
            # Extract mode
            mode = "extract"
            ranges = parse_page_ranges(extract_ranges, total_pages)
            num_parts = len(ranges)
        
        if num_parts == 0:
            console.print("[bold yellow]No valid page ranges specified[/bold yellow]")
            return
        
        # Calculate padding based on number of parts
        padding = max(3, len(str(num_parts)))
        
        if verbose or dry_run:
            console.print(f"[bold blue]Input file:[/bold blue] {input_path}")
            console.print(f"[bold blue]Total pages:[/bold blue] {total_pages}")
            console.print(f"[bold blue]Mode:[/bold blue] {mode}")
            if mode == "split":
                console.print(f"[bold blue]Pages per file:[/bold blue] {page_range}")
            else:
                console.print(f"[bold blue]Extract ranges:[/bold blue] {format_ranges(ranges)}")
            console.print(f"[bold blue]Number of parts:[/bold blue] {num_parts}")
            console.print(f"[bold blue]Output directory:[/bold blue] {output_path.absolute()}")
            console.print(f"[bold blue]Base name:[/bold blue] {base_name}")
            console.print()
        
        if dry_run:
            console.print("[bold yellow]Dry run mode - no files will be created[/bold yellow]")
            console.print("Files that would be created:")
            
            for i, (start, end) in enumerate(ranges):
                filename = generate_split_filename(base_name, i + 1, padding)
                if start == end:
                    console.print(f"  {filename} (page {start + 1})")
                else:
                    console.print(f"  {filename} (pages {start + 1}-{end + 1})")
            
            return
        
        # Perform the operation
        if mode == "split":
            console.print(f"[bold green]Splitting PDF into {num_parts} parts...[/bold green]")
        else:
            console.print(f"[bold green]Extracting {num_parts} range(s)...[/bold green]")
        
        with tqdm(total=num_parts, desc="Processing", unit="file") as pbar:
            for i, (start_idx, end_idx) in enumerate(ranges):
                writer = PdfWriter()
                
                # Add pages to writer
                for page_num in range(start_idx, end_idx + 1):
                    writer.add_page(reader.pages[page_num])
                
                # Generate output filename
                output_filename = generate_split_filename(base_name, i + 1, padding)
                output_file_path = output_path / output_filename
                
                # Write the PDF
                with open(output_file_path, 'wb') as output_file:
                    writer.write(output_file)
                
                pbar.update(1)
                
                if verbose:
                    if start_idx == end_idx:
                        console.print(f"  Created: {output_filename} (page {start_idx + 1})")
                    else:
                        console.print(f"  Created: {output_filename} (pages {start_idx + 1}-{end_idx + 1})")
        
        console.print(f"[bold green]Successfully created {num_parts} file(s)[/bold green]")
        console.print(f"Output location: {output_path.absolute()}")
        
    except Exception as e:
        console.print(f"[bold red]Error splitting PDF:[/bold red] {str(e)}")
        raise click.Abort()
