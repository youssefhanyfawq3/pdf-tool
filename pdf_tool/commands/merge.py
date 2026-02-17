"""
Merge command implementation.
Merges multiple PDFs into a single file with order preservation.
"""

import glob
from pathlib import Path
from typing import List, Optional

import click
from rich.console import Console
from tqdm import tqdm
from pypdf import PdfReader, PdfWriter

from pdf_tool.core.pdf_utils import validate_pdf, format_file_size
from pdf_tool.utils.validators import validate_input_files

console = Console()


@click.command(name='merge')
@click.argument('input_files', nargs=-1, required=True)
@click.option(
    '--output', '-o',
    type=click.Path(dir_okay=False, writable=True),
    required=True,
    help='Output file path for merged PDF'
)
@click.option(
    '--from-file', '-f',
    type=click.Path(exists=True, dir_okay=False, readable=True),
    help='Read input files from a text file (one path per line)'
)
@click.option(
    '--keep-metadata',
    is_flag=True,
    default=True,
    help='Preserve metadata from first PDF (default: True)'
)
@click.option(
    '--bookmark', '-b',
    is_flag=True,
    help='Add bookmarks for each source file'
)
@click.option(
    '--verbose', '-v',
    is_flag=True,
    help='Show detailed information'
)
@click.pass_context
def merge_command(
    ctx: click.Context,
    input_files: tuple,
    output: str,
    from_file: Optional[str],
    keep_metadata: bool,
    bookmark: bool,
    verbose: bool
) -> None:
    """
    Merge multiple PDFs into a single file.
    
    INPUT_FILES are the paths to PDF files to merge, in order.
    Supports glob patterns (e.g., *.pdf) and shell expansion.
    
    Files are merged in the order specified on the command line.
    
    Examples:
        pdf-tool merge file1.pdf file2.pdf file3.pdf -o merged.pdf
        pdf-tool merge *.pdf -o combined.pdf
        pdf-tool merge -f file_list.txt -o output.pdf
        pdf-tool merge doc1.pdf doc2.pdf -o out.pdf --bookmark
    """
    output_path = Path(output)
    
    # Collect all input files
    all_files: List[Path] = []
    
    # Process command line arguments
    for pattern in input_files:
        # Check if it's a glob pattern
        if '*' in pattern or '?' in pattern:
            matched = glob.glob(pattern)
            all_files.extend(Path(f) for f in matched if validate_pdf(f))
        else:
            file_path = Path(pattern)
            if file_path.exists() and validate_pdf(file_path):
                all_files.append(file_path)
            elif not file_path.exists():
                console.print(f"[yellow]Warning: File not found: {pattern}[/yellow]")
    
    # Process --from-file if provided
    if from_file:
        try:
            with open(from_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        path = Path(line)
                        if path.exists() and validate_pdf(path):
                            all_files.append(path)
                        else:
                            console.print(f"[yellow]Warning: Invalid file in list: {line}[/yellow]")
        except Exception as e:
            console.print(f"[red]Error reading file list: {e}[/red]")
            raise click.Abort()
    
    # Validate we have files to merge
    if not all_files:
        console.print("[bold red]Error: No valid PDF files found to merge[/bold red]")
        raise click.Abort()
    
    # Remove duplicates while preserving order
    seen = set()
    unique_files = []
    for f in all_files:
        if f not in seen:
            seen.add(f)
            unique_files.append(f)
    all_files = unique_files
    
    if verbose:
        console.print(f"[bold blue]Files to merge ({len(all_files)}):[/bold blue]")
        for i, file in enumerate(all_files, 1):
            size = format_file_size(file.stat().st_size)
            console.print(f"  {i}. {file} ({size})")
        console.print()
    
    try:
        # Create PDF writer
        writer = PdfWriter()
        bookmarks = []
        current_page = 0
        
        console.print(f"[bold green]Merging {len(all_files)} PDFs...[/bold green]")
        
        with tqdm(all_files, desc="Merging", unit="file") as pbar:
            for file_path in pbar:
                reader = PdfReader(str(file_path))
                num_pages = len(reader.pages)
                
                # Add bookmark if requested
                if bookmark:
                    bookmarks.append((str(file_path.stem), current_page))
                
                # Append all pages from this file
                writer.append(reader)
                current_page += num_pages
                
                pbar.set_postfix(file=file_path.name)
        
        # Add bookmarks
        if bookmark and bookmarks:
            for title, page in bookmarks:
                writer.add_outline_item(title, page)
        
        # Handle metadata
        if keep_metadata and all_files:
            first_reader = PdfReader(str(all_files[0]))
            if first_reader.metadata:
                writer.add_metadata(first_reader.metadata)
        
        # Write output
        with open(output_path, 'wb') as output_file:
            writer.write(output_file)
        
        output_size = format_file_size(output_path.stat().st_size)
        console.print(f"[bold green]Successfully merged {len(all_files)} files[/bold green]")
        console.print(f"Output: {output_path} ({output_size})")
        console.print(f"Total pages: {len(writer.pages)}")
        
    except Exception as e:
        console.print(f"[bold red]Error merging PDFs:[/bold red] {str(e)}")
        raise click.Abort()
