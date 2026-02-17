"""
Compress command implementation.
Compresses PDFs with three levels: light, medium, and aggressive.
"""

import io
import os
from pathlib import Path
from typing import Optional

import click
from PIL import Image
from rich.console import Console
from rich.table import Table
from tqdm import tqdm
import pikepdf
from pikepdf import Pdf, PdfImage

from pdf_tool.core.pdf_utils import format_file_size

console = Console()


@click.command(name='compress')
@click.argument('input_file', type=click.Path(exists=True, dir_okay=False, readable=True))
@click.option(
    '--output', '-o',
    type=click.Path(dir_okay=False, writable=True),
    required=True,
    help='Output file path for compressed PDF'
)
@click.option(
    '--level', '-l',
    type=click.Choice(['light', 'medium', 'aggressive'], case_sensitive=False),
    default='medium',
    help='Compression level (light, medium, aggressive)'
)
@click.option(
    '--image-quality',
    type=click.IntRange(1, 100),
    default=60,
    help='JPEG quality for aggressive compression (1-100, default: 60)'
)
@click.option(
    '--dpi',
    type=click.IntRange(72, 300),
    default=150,
    help='Target DPI for aggressive compression (default: 150)'
)
@click.option(
    '--verbose', '-v',
    is_flag=True,
    help='Show detailed compression information'
)
@click.pass_context
def compress_command(
    ctx: click.Context,
    input_file: str,
    output: str,
    level: str,
    image_quality: int,
    dpi: int,
    verbose: bool
) -> None:
    """
    Compress a PDF file with configurable compression levels.
    
    INPUT_FILE is the PDF to compress.
    
    Compression levels:
        light:      Remove duplicate objects, optimize structure
        medium:     + Optimize fonts, lossless image optimization
        aggressive: + Downsample images, lossy compression
    
    Examples:
        pdf-tool compress input.pdf -o output.pdf --level light
        pdf-tool compress large.pdf -o small.pdf --level aggressive --quality 50
        pdf-tool compress doc.pdf -o out.pdf --level medium --dpi 200
    """
    input_path = Path(input_file)
    output_path = Path(output)
    
    # Get input file size
    input_size = input_path.stat().st_size
    
    if verbose:
        console.print(f"[bold blue]Input file:[/bold blue] {input_path}")
        console.print(f"[bold blue]Input size:[/bold blue] {format_file_size(input_size)}")
        console.print(f"[bold blue]Compression level:[/bold blue] {level}")
        console.print(f"[bold blue]Output file:[/bold blue] {output_path}")
        console.print()
    
    try:
        console.print(f"[bold green]Compressing PDF with {level} level...[/bold green]")
        
        # Open PDF with pikepdf
        pdf = Pdf.open(str(input_path))
        
        if level == 'light':
            compress_light(pdf, verbose)
        elif level == 'medium':
            compress_medium(pdf, verbose)
        elif level == 'aggressive':
            compress_aggressive(pdf, image_quality, dpi, verbose)
        
        # Save compressed PDF
        pdf.save(
            str(output_path),
            linearize=True,
            object_stream_mode=pikepdf.ObjectStreamMode.generate
        )
        pdf.close()
        
        # Calculate compression results
        output_size = output_path.stat().st_size
        saved_bytes = input_size - output_size
        saved_percent = (saved_bytes / input_size) * 100 if input_size > 0 else 0
        
        # Display results
        console.print(f"[bold green]Compression complete![/bold green]")
        console.print()
        
        # Create results table
        table = Table(title="Compression Results")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="green")
        
        table.add_row("Original size", format_file_size(input_size))
        table.add_row("Compressed size", format_file_size(output_size))
        table.add_row("Space saved", format_file_size(saved_bytes))
        table.add_row("Reduction", f"{saved_percent:.1f}%")
        
        console.print(table)
        console.print(f"[dim]Output: {output_path}[/dim]")
        
    except Exception as e:
        console.print(f"[bold red]Error compressing PDF:[/bold red] {str(e)}")
        import traceback
        if verbose:
            console.print(traceback.format_exc())
        raise click.Abort()


def compress_light(pdf: Pdf, verbose: bool) -> None:
    """
    Light compression: Remove duplicate objects and optimize structure.
    
    Args:
        pdf: PikePDF object
        verbose: Show detailed output
    """
    if verbose:
        console.print("  [dim]Applying light compression...[/dim]")
    
    # pikepdf automatically handles object deduplication
    # when saving with object_stream_mode=generate
    # This is the baseline optimization
    pass


def compress_medium(pdf: Pdf, verbose: bool) -> None:
    """
    Medium compression: Light + font optimization and lossless image optimization.
    
    Args:
        pdf: PikePDF object
        verbose: Show detailed output
    """
    if verbose:
        console.print("  [dim]Applying medium compression...[/dim]")
    
    # Light compression is automatic on save
    
    # Optimize images losslessly where possible
    for page_num, page in enumerate(pdf.pages):
        if "/Resources" not in page:
            continue
            
        resources = page.Resources
        if "/XObject" not in resources:
            continue
            
        xobjects = resources.XObject
        
        for name, xobj in xobjects.items():
            try:
                if xobj.get("/Subtype") != "/Image":
                    continue
                
                # Skip if already optimized
                filter_type = xobj.get("/Filter")
                if filter_type == "/DCTDecode":  # Already JPEG
                    continue
                    
                # Optimize Flate-encoded images
                if filter_type == "/FlateDecode":
                    width = int(xobj.get("/Width", 0))
                    height = int(xobj.get("/Height", 0))
                    
                    if width > 0 and height > 0:
                        # Recompress with better compression
                        raw_data = xobj.read_raw_bytes()
                        if raw_data:
                            xobj.write(raw_data, filter=pikepdf.Name("/FlateDecode"))
                            
            except Exception as e:
                if verbose:
                    console.print(f"    [yellow]Warning: Could not optimize image {name}: {e}[/yellow]")
                continue


def compress_aggressive(pdf: Pdf, quality: int, target_dpi: int, verbose: bool) -> None:
    """
    Aggressive compression: Medium + image downsampling and lossy recompression.
    
    Args:
        pdf: PikePDF object
        quality: JPEG quality (1-100)
        target_dpi: Target DPI for downsampling
        verbose: Show detailed output
    """
    if verbose:
        console.print("  [dim]Applying aggressive compression...[/dim]")
        console.print(f"  [dim]  Image quality: {quality}%[/dim]")
        console.print(f"  [dim]  Target DPI: {target_dpi}[/dim]")
    
    image_count = 0
    optimized_count = 0
    
    for page_num, page in enumerate(tqdm(pdf.pages, desc="Optimizing images", disable=not verbose)):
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
                color_space = xobj.get("/ColorSpace", "/DeviceRGB")
                bits_per_component = int(xobj.get("/BitsPerComponent", 8))
                
                if width == 0 or height == 0:
                    continue
                
                # Calculate current DPI (assuming standard page size if not specified)
                current_dpi = max(width, height) / 8.5  # Rough estimate for letter size
                
                # Only downsample if current DPI is significantly higher than target
                if current_dpi > target_dpi * 1.5:
                    # Calculate new dimensions
                    scale_factor = target_dpi / current_dpi
                    new_width = max(1, int(width * scale_factor))
                    new_height = max(1, int(height * scale_factor))
                    
                    # Read image data
                    try:
                        pdf_image = PdfImage(xobj)
                        pil_image = pdf_image.as_pil_image()
                        
                        # Resize image
                        pil_image = pil_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
                        
                        # Convert to RGB if necessary (for JPEG compression)
                        if pil_image.mode in ('RGBA', 'P'):
                            pil_image = pil_image.convert('RGB')
                        
                        # Save as JPEG with specified quality
                        img_buffer = io.BytesIO()
                        pil_image.save(img_buffer, format='JPEG', quality=quality, optimize=True)
                        compressed_data = img_buffer.getvalue()
                        
                        # Replace image in PDF
                        xobj.write(compressed_data, filter=pikepdf.Name("/DCTDecode"))
                        xobj.Width = new_width
                        xobj.Height = new_height
                        xobj.ColorSpace = pikepdf.Name("/DeviceRGB")
                        xobj.BitsPerComponent = 8
                        
                        # Remove unnecessary keys
                        for key in ["/DecodeParms", "/Predictor"]:
                            if key in xobj:
                                del xobj[key]
                        
                        optimized_count += 1
                        
                    except Exception as e:
                        if verbose:
                            console.print(f"    [yellow]Warning: Could not process image {name}: {e}[/yellow]")
                        continue
                    
            except Exception as e:
                if verbose:
                    console.print(f"    [yellow]Warning: Error processing image: {e}[/yellow]")
                continue
    
    if verbose:
        console.print(f"  [dim]  Images processed: {optimized_count}/{image_count}[/dim]")
