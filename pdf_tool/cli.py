"""
Main CLI entry point for PDF Tool.
Provides commands for split, merge, and compress operations.
"""

import sys
import click
from rich.console import Console
from rich.panel import Panel

from pdf_tool import __version__
from pdf_tool.commands.split import split_command
from pdf_tool.commands.merge import merge_command
from pdf_tool.commands.compress import compress_command

console = Console()


def print_banner():
    """Print the application banner."""
    banner = Panel.fit(
        f"[bold blue]PDF Tool[/bold blue] - Professional PDF Manipulation\n"
        f"[dim]Version {__version__}[/dim]",
        border_style="blue"
    )
    console.print(banner)


@click.group(invoke_without_command=True)
@click.version_option(version=__version__, prog_name="pdf-tool")
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose output')
@click.option('--quiet', '-q', is_flag=True, help='Suppress non-error output')
@click.option('--gui', '-g', is_flag=True, help='Launch GUI mode')
@click.pass_context
def cli(ctx: click.Context, verbose: bool, quiet: bool, gui: bool) -> None:
    """
    PDF Tool - A professional CLI for PDF manipulation.
    
    Commands:
        split       Split PDFs by page ranges
        merge       Merge multiple PDFs into one
        compress    Compress PDFs with multiple levels
    
    Examples:
        pdf-tool split input.pdf -r 10
        pdf-tool merge file1.pdf file2.pdf -o output.pdf
        pdf-tool compress input.pdf -o output.pdf --level aggressive
        pdf-tool --gui              Launch GUI mode
    """
    # Launch GUI if requested
    if gui:
        from pdf_tool.gui import launch_gui
        launch_gui()
        return
    
    # Ensure context object exists
    ctx.ensure_object(dict)
    ctx.obj['verbose'] = verbose
    ctx.obj['quiet'] = quiet
    
    # If no subcommand is invoked, show help
    if ctx.invoked_subcommand is None:
        if not quiet:
            print_banner()
        click.echo(ctx.get_help())


# Register commands
cli.add_command(split_command)
cli.add_command(merge_command)
cli.add_command(compress_command)


def main():
    """Entry point for the CLI."""
    try:
        cli()
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {str(e)}")
        sys.exit(1)


if __name__ == '__main__':
    main()
