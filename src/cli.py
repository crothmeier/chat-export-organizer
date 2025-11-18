"""Command-line interface for Chat Export Organizer."""

import os
import sys
import click
from pathlib import Path
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.table import Table
from rich.panel import Panel

from .organizer import ChatExportOrganizer
from .utils import get_conversation_stats


console = Console()


@click.group()
@click.version_option(version='0.1.0')
def cli():
    """Chat Export Organizer - Organize AI chat exports by topic."""
    pass


@cli.command()
@click.argument('export_file', type=click.Path())
@click.option('--output', '-o', default='./organized_chats',
              help='Output directory for organized conversations')
@click.option('--format', '-f', type=click.Choice(['chatgpt', 'claude'], case_sensitive=False),
              help='Export format (auto-detected if not specified)')
@click.option('--api-key', envvar='ANTHROPIC_API_KEY',
              help='Anthropic API key (or set ANTHROPIC_API_KEY env var)')
def organize(export_file, output, format, api_key):
    """
    Organize chat exports into topic-based folders.

    EXPORT_FILE: Path to the chat export JSON file
    """
    console.print(Panel.fit(
        "[bold blue]Chat Export Organizer[/bold blue]\n"
        "Organizing conversations by topic using AI",
        border_style="blue"
    ))

    # Validate API key
    if not api_key:
        console.print("[red]Error: ANTHROPIC_API_KEY not found.[/red]")
        console.print("Set it as an environment variable or use --api-key option.")
        sys.exit(1)

    try:
        # Initialize organizer
        organizer = ChatExportOrganizer(api_key=api_key)

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console
        ) as progress:

            # Load conversations
            load_task = progress.add_task("[cyan]Loading conversations...", total=1)
            num_loaded = organizer.load_export(export_file, format)
            progress.update(load_task, completed=1)
            console.print(f"[green]✓[/green] Loaded {num_loaded} conversations")

            # Extract topics
            extract_task = progress.add_task(
                "[cyan]Extracting topics using Claude...",
                total=num_loaded
            )

            def extract_progress(current, total):
                progress.update(extract_task, completed=current)

            organizer.extract_topics(progress_callback=extract_progress)
            console.print(f"[green]✓[/green] Extracted topics for {num_loaded} conversations")

            # Organize conversations
            organize_task = progress.add_task(
                "[cyan]Organizing conversations...",
                total=num_loaded
            )

            def organize_progress(current, total):
                progress.update(organize_task, completed=current)

            saved_files = organizer.organize(output, progress_callback=organize_progress)

        # Display summary
        console.print(f"\n[green]✓ Successfully organized {num_loaded} conversations![/green]")
        console.print(f"Output directory: [blue]{output}[/blue]\n")

        # Show topic distribution
        stats = organizer.get_stats()
        if 'topic_distribution' in stats:
            table = Table(title="Topic Distribution")
            table.add_column("Topic", style="cyan", no_wrap=False)
            table.add_column("Conversations", justify="right", style="magenta")

            for topic, count in stats['topic_distribution'].items():
                table.add_row(topic, str(count))

            console.print(table)

    except FileNotFoundError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)
    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]Unexpected error: {e}[/red]")
        if '--verbose' in sys.argv:
            raise
        sys.exit(1)


@cli.command()
@click.argument('export_file', type=click.Path())
@click.option('--format', '-f', type=click.Choice(['chatgpt', 'claude'], case_sensitive=False),
              help='Export format (auto-detected if not specified)')
def stats(export_file, format):
    """
    Display statistics about a chat export file.

    EXPORT_FILE: Path to the chat export JSON file
    """
    console.print(Panel.fit(
        "[bold blue]Chat Export Statistics[/bold blue]",
        border_style="blue"
    ))

    try:
        # Initialize organizer (no API key needed for stats)
        organizer = ChatExportOrganizer()

        with console.status("[cyan]Loading conversations...", spinner="dots"):
            num_loaded = organizer.load_export(export_file, format)

        # Get stats
        stats_data = organizer.get_stats()

        # Display stats
        console.print(f"\n[green]✓ Loaded {num_loaded} conversations[/green]\n")

        table = Table(title="Conversation Statistics")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", justify="right", style="magenta")

        table.add_row("Total Conversations", str(stats_data['total_conversations']))
        table.add_row("Total Messages", str(stats_data['total_messages']))
        table.add_row("Avg Messages/Conversation",
                     f"{stats_data['avg_messages_per_conversation']:.1f}")

        if stats_data['earliest_conversation']:
            table.add_row("Earliest Conversation",
                         stats_data['earliest_conversation'].strftime('%Y-%m-%d %H:%M'))

        if stats_data['latest_conversation']:
            table.add_row("Latest Conversation",
                         stats_data['latest_conversation'].strftime('%Y-%m-%d %H:%M'))

        console.print(table)

    except FileNotFoundError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)
    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]Unexpected error: {e}[/red]")
        sys.exit(1)


def main():
    """Main entry point for CLI."""
    cli()


if __name__ == '__main__':
    main()
