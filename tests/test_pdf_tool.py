"""
Tests for PDF Tool.
"""

import os
import tempfile
from pathlib import Path

import pytest
from click.testing import CliRunner
from pypdf import PdfWriter

from pdf_tool.cli import cli
from pdf_tool.core.pdf_utils import validate_pdf, format_file_size
from pdf_tool.utils.naming import generate_split_filename


class TestCLI:
    """Test CLI entry point."""
    
    def test_cli_help(self):
        """Test CLI help command."""
        runner = CliRunner()
        result = runner.invoke(cli, ['--help'])
        assert result.exit_code == 0
        assert 'PDF Tool' in result.output
    
    def test_cli_version(self):
        """Test CLI version command."""
        runner = CliRunner()
        result = runner.invoke(cli, ['--version'])
        assert result.exit_code == 0
        assert 'pdf-tool' in result.output


class TestSplitCommand:
    """Test split command."""
    
    @pytest.fixture
    def sample_pdf(self):
        """Create a sample multi-page PDF for testing."""
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
            writer = PdfWriter()
            # Add 5 blank pages
            for _ in range(5):
                writer.add_blank_page(width=612, height=792)
            writer.write(f)
            return f.name
    
    def test_split_dry_run(self, sample_pdf):
        """Test split command with dry-run."""
        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(cli, [
                'split', sample_pdf,
                '--range', '2',
                '--output-dir', tmpdir,
                '--dry-run',
                '--verbose'
            ])
            assert result.exit_code == 0
            assert 'Dry run mode' in result.output
            assert 'Total pages: 5' in result.output
    
    def test_split_invalid_range(self, sample_pdf):
        """Test split with invalid range."""
        runner = CliRunner()
        result = runner.invoke(cli, [
            'split', sample_pdf,
            '--range', '0'
        ])
        assert result.exit_code != 0
    
    def tearDown(self):
        """Clean up sample PDFs."""
        # Cleanup is handled by tempfile
        pass


class TestMergeCommand:
    """Test merge command."""
    
    @pytest.fixture
    def sample_pdfs(self):
        """Create sample PDFs for merging."""
        pdfs = []
        for i in range(3):
            with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
                writer = PdfWriter()
                writer.add_blank_page(width=612, height=792)
                writer.write(f)
                pdfs.append(f.name)
        return pdfs
    
    def test_merge_help(self):
        """Test merge command help."""
        runner = CliRunner()
        result = runner.invoke(cli, ['merge', '--help'])
        assert result.exit_code == 0
        assert 'Merge multiple PDFs' in result.output


class TestCompressCommand:
    """Test compress command."""
    
    def test_compress_help(self):
        """Test compress command help."""
        runner = CliRunner()
        result = runner.invoke(cli, ['compress', '--help'])
        assert result.exit_code == 0
        assert 'Compress a PDF' in result.output


class TestUtils:
    """Test utility functions."""
    
    def test_validate_pdf_invalid(self):
        """Test PDF validation with non-existent file."""
        assert validate_pdf('/nonexistent/file.pdf') is False
    
    def test_validate_pdf_non_pdf(self, tmp_path):
        """Test PDF validation with non-PDF file."""
        txt_file = tmp_path / "test.txt"
        txt_file.write_text("not a pdf")
        assert validate_pdf(str(txt_file)) is False
    
    def test_format_file_size(self):
        """Test file size formatting."""
        assert 'B' in format_file_size(100)
        assert 'KB' in format_file_size(1024)
        assert 'MB' in format_file_size(1024 * 1024)
    
    def test_generate_split_filename(self):
        """Test split filename generation."""
        filename = generate_split_filename('doc', 1, 3)
        assert filename == 'doc_part_001.pdf'
        
        filename = generate_split_filename('doc', 10, 3)
        assert filename == 'doc_part_010.pdf'
