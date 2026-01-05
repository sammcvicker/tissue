"""Configuration commands."""

import click
from rich.console import Console
from rich.table import Table

from tissue.storage.config import ConfigStorage

console = Console()


@click.group(name="config")
def config_group() -> None:
    """Manage configuration."""
    pass


@config_group.command(name="get")
@click.argument("key")
def get_config(key: str) -> None:
    """Get a configuration value (supports dot notation, e.g., display.date_format)."""
    config_storage = ConfigStorage()

    try:
        value = config_storage.get(key)
        console.print(f"{key} = {value}")
    except AttributeError:
        console.print(f"[red]Error:[/red] Unknown configuration key '{key}'")
        all_keys = config_storage.get_all_keys()
        console.print(f"\n[dim]Available keys: {', '.join(all_keys)}[/dim]")
        raise click.Abort() from None


@config_group.command(name="set")
@click.argument("key")
@click.argument("value")
def set_config(key: str, value: str) -> None:
    """Set a configuration value (supports dot notation, e.g., display.date_format)."""
    config_storage = ConfigStorage()

    # Validate key exists
    valid_keys = config_storage.get_all_keys()
    if key not in valid_keys:
        console.print(f"[red]Error:[/red] Unknown configuration key '{key}'")
        console.print(f"\n[dim]Available keys: {', '.join(valid_keys)}[/dim]")
        raise click.Abort()

    try:
        config_storage.set(key, value)
        console.print(f"[green]✓[/green] Set {key} = {value}")
    except ValueError as e:
        console.print(f"[red]Error:[/red] Invalid value for '{key}': {e}")
        _show_valid_values(key)
        raise click.Abort() from None
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise click.Abort() from e


def _show_valid_values(key: str) -> None:
    """Show valid values for a configuration key."""
    hints = {
        "display.date_format": "Valid values: relative, absolute, iso",
        "display.color_output": "Valid values: true, false",
        "display.table_style": "Valid values: rounded, square, minimal, simple",
        "display.max_title_length": "Valid range: 20-200",
    }
    if key in hints:
        console.print(f"[dim]{hints[key]}[/dim]")


@config_group.command(name="list")
def list_config() -> None:
    """List all configuration."""
    config_storage = ConfigStorage()
    config = config_storage.load()

    table = Table(title="Configuration", show_header=True)
    table.add_column("Key", style="cyan")
    table.add_column("Value", style="white")
    table.add_column("Description", style="dim")

    # Core settings
    table.add_row("author", config.author or "(not set)", "Default author for issues")
    table.add_row("tissue_dir", str(config.tissue_dir), "Storage directory")

    # Display settings
    table.add_row(
        "display.date_format",
        config.display.date_format.value,
        "Date format: relative, absolute, iso",
    )
    table.add_row(
        "display.color_output",
        str(config.display.color_output).lower(),
        "Enable colored output",
    )
    table.add_row(
        "display.max_title_length",
        str(config.display.max_title_length),
        "Max title length in lists",
    )
    table.add_row(
        "display.table_style",
        config.display.table_style,
        "Table border style",
    )

    console.print(table)
