# PDF Tool

A professional CLI tool for PDF manipulation - split, merge, and compress PDFs with ease.

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

## Features

### CLI Features
- **Split**: Divide PDFs into multiple files by page ranges
- **Merge**: Combine multiple PDFs into one with order preservation
- **Compress**: Three compression levels (light, medium, aggressive)
- **Progress Bars**: Visual feedback for all operations
- **Dry Run**: Preview changes before executing
- **Professional Output**: Rich terminal formatting with detailed reports

### GUI Features
- **Modern Interface**: Clean PyQt6-based graphical interface
- **Drag & Drop**: Drag files directly into the application
- **Real-time Logs**: Live operation log with color-coded messages
- **Visual Progress**: Progress bars for all operations
- **Tabbed Interface**: Easy switching between operations
- **File Reordering**: Drag to reorder files in merge mode
- **Settings Persistence**: Remembers window size and last used directories

## Installation

### From PyPI (Recommended)

```bash
pip install pdf-tool
```

### From Source

```bash
git clone https://github.com/yourname/pdf-tool.git
cd pdf-tool
pip install -e .
```

## Quick Start

```bash
# Split a PDF every 10 pages
pdf-tool split document.pdf -r 10

# Merge multiple PDFs
pdf-tool merge file1.pdf file2.pdf file3.pdf -o combined.pdf

# Compress a PDF
pdf-tool compress large.pdf -o compressed.pdf --level medium
```

## GUI Mode

PDF Tool also includes a graphical user interface built with PyQt6.

### Launch GUI

```bash
# Launch GUI from CLI
pdf-tool --gui

# Or use the dedicated command
pdf-tool-gui
```

### GUI Features

- **Split Tab**: Two modes - Equal Split or Extract Ranges. Select PDF, specify pages, extract specific ranges like "5-10,15,20-25"
- **Merge Tab**: Add multiple PDFs, drag to reorder, select output file
- **Compress Tab**: Choose compression level (Light/Medium/Aggressive), adjust quality settings

All operations show real-time logs and progress bars. Use drag-and-drop or the Browse buttons to select files.

## Commands

### Split

Split a PDF into multiple files using two modes:

1. **Equal Split**: Divide PDF into equal parts
2. **Extract Ranges**: Extract specific page ranges

```bash
pdf-tool split INPUT_FILE --range PAGES_PER_FILE [OPTIONS]
pdf-tool split INPUT_FILE --extract "PAGE_RANGES" [OPTIONS]
```

**Options:**
- `-r, --range`: Number of pages per split file (equal split mode)
- `-e, --extract`: Extract specific page ranges (e.g., "5-10,15,20-25" or "all")
- `-o, --output-dir`: Output directory (default: current directory)
- `--prefix`: Custom filename prefix
- `-n, --dry-run`: Preview without creating files
- `-v, --verbose`: Show detailed information

**Examples:**

```bash
# Equal Split - Split every 5 pages
pdf-tool split report.pdf -r 5

# Extract Ranges - Extract specific pages
pdf-tool split document.pdf -e "5-10,15,20-25"

# Extract single pages
pdf-tool split document.pdf -e "5,10,15"

# Extract all pages (each page as separate file)
pdf-tool split document.pdf -e "all"

# Split with custom output directory and prefix
pdf-tool split document.pdf -r 10 -o ./parts/ --prefix chapter

# Preview what would be created
pdf-tool split book.pdf -r 20 --dry-run --verbose
pdf-tool split book.pdf -e "1-5,10-15" --dry-run
```

**Range Format:**
- Single page: `5`
- Range: `5-10`
- Multiple: `5-10,15,20-25`
- All pages: `all`

**Output Naming:**
Files are automatically named with zero-padding: `filename_part_001.pdf`, `filename_part_002.pdf`, etc.

### Merge

Combine multiple PDFs into a single file.

```bash
pdf-tool merge INPUT_FILES... -o OUTPUT_FILE [OPTIONS]
```

**Options:**
- `-o, --output`: Output file path (required)
- `-f, --from-file`: Read input files from a text file
- `--keep-metadata`: Preserve metadata from first PDF (default: True)
- `-b, --bookmark`: Add bookmarks for each source file
- `-v, --verbose`: Show detailed information

**Examples:**

```bash
# Merge specific files in order
pdf-tool merge cover.pdf intro.pdf chapter1.pdf chapter2.pdf -o book.pdf

# Merge all PDFs in directory
pdf-tool merge *.pdf -o combined.pdf

# Merge from file list
pdf-tool merge -f files.txt -o output.pdf

# Merge with bookmarks
pdf-tool merge part1.pdf part2.pdf -o whole.pdf --bookmark
```

**File List Format:**
Create a text file with one PDF path per line:
```
# files.txt
document1.pdf
document2.pdf
/path/to/document3.pdf
```

### Compress

Compress PDFs with three levels of optimization.

```bash
pdf-tool compress INPUT_FILE -o OUTPUT_FILE [OPTIONS]
```

**Compression Levels:**

| Level | Description | Best For |
|-------|-------------|----------|
| `light` | Remove duplicate objects, optimize structure | Quick optimization |
| `medium` | + Font optimization, lossless image compression | Balanced size/quality |
| `aggressive` | + Image downsampling, lossy JPEG compression | Maximum size reduction |

**Options:**
- `-o, --output`: Output file path (required)
- `-l, --level`: Compression level (light/medium/aggressive, default: medium)
- `--image-quality`: JPEG quality for aggressive mode (1-100, default: 60)
- `--dpi`: Target DPI for aggressive mode (default: 150)
- `-v, --verbose`: Show detailed compression info

**Examples:**

```bash
# Light compression
pdf-tool compress document.pdf -o compressed.pdf --level light

# Medium compression (recommended)
pdf-tool compress large.pdf -o smaller.pdf --level medium

# Aggressive compression for email
pdf-tool compress huge.pdf -o email.pdf --level aggressive

# Aggressive with custom settings
pdf-tool compress image_heavy.pdf -o compact.pdf --level aggressive --quality 50 --dpi 100
```

**Compression Results:**
After compression, a detailed table shows:
- Original size
- Compressed size
- Space saved
- Reduction percentage

## Global Options

All commands support:
- `--verbose, -v`: Detailed output
- `--quiet, -q`: Suppress non-error output
- `--version`: Show version information
- `--help`: Show help message

## Examples

### Workflow Examples

**1. Processing a Report:**
```bash
# Split a 200-page report into 20-page sections
pdf-tool split annual_report.pdf -r 20 -o ./sections/

# Merge specific sections
pdf-tool merge sections/annual_report_part_001.pdf \
              sections/annual_report_part_005.pdf \
              sections/annual_report_part_010.pdf \
              -o summary.pdf

# Compress for email
pdf-tool compress summary.pdf -o summary_email.pdf --level aggressive
```

**2. Batch Processing:**
```bash
# Compress all PDFs in a directory
for pdf in *.pdf; do
    pdf-tool compress "$pdf" -o "compressed_${pdf}" --level medium
done
```

**3. Combining Projects:**
```bash
# Create file list
cat > project_files.txt << EOF
01_intro.pdf
02_methodology.pdf
03_results.pdf
04_conclusion.pdf
EOF

# Merge with bookmarks
pdf-tool merge -f project_files.txt -o final_report.pdf --bookmark
```

## Requirements

- Python 3.8 or higher
- Dependencies automatically installed:
  - `click` - CLI framework
  - `pypdf` - PDF reading/writing
  - `pikepdf` - PDF optimization
  - `Pillow` - Image processing
  - `tqdm` - Progress bars
  - `rich` - Terminal formatting
  - `PyQt6` - GUI framework

## Development

### Setup Development Environment

```bash
git clone https://github.com/yourname/pdf-tool.git
cd pdf-tool
pip install -e ".[dev]"
```

### Running Tests

```bash
pytest
```

### Code Style

```bash
black pdf_tool/
flake8 pdf_tool/
mypy pdf_tool/
```

## License

MIT License - see [LICENSE](LICENSE) file for details.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Support

For issues, questions, or feature requests, please use the [GitHub Issues](https://github.com/yourname/pdf-tool/issues) page.

## Changelog

### v1.1.0
- Added GUI mode with PyQt6
- Drag-and-drop file support
- Real-time operation logs
- Visual progress indicators
- Tabbed interface (Split/Merge/Compress)
- Settings persistence
- Dual interface: CLI and GUI

### v1.0.0
- Initial release
- Split command with range-based splitting
- Merge command with glob and file list support
- Compress command with three levels
- Progress bars and rich output
- Dry-run mode for preview
