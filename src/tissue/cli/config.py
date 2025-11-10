"""Configuration commands."""

import click
from rich.console import Console

from tissue.storage.config import ConfigStorage

console = Console()


@click.group(name="config")
def config_group() -> None:
    """Manage configuration."""
    pass


@config_group.command(name="get")
@click.argument("key")
def get_config(key: str) -> None:
    """Get a configuration value."""
    config_storage = ConfigStorage()

    try:
        value = config_storage.get(key)
        console.print(f"{key} = {value}")
    except AttributeError:
        console.print(f"[red]Error:[/red] Unknown configuration key '{key}'")
        console.print(
            "\n[dim]Available keys: author, tissue_dir, next_issue_id, next_comment_id[/dim]"
        )
        raise click.Abort() from None


@config_group.command(name="set")
@click.argument("key")
@click.argument("value")
def set_config(key: str, value: str) -> None:
    """Set a configuration value."""
    config_storage = ConfigStorage()

    # Validate key
    valid_keys = ["author", "tissue_dir"]
    if key not in valid_keys:
        console.print(f"[red]Error:[/red] Cannot modify '{key}'")
        console.print(f"\n[dim]Modifiable keys: {', '.join(valid_keys)}[/dim]")
        raise click.Abort()

    try:
        config_storage.set(key, value)
        console.print(f"[green]✓[/green] Set {key} = {value}")
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        raise click.Abort() from e


@config_group.command(name="list")
def list_config() -> None:
    """List all configuration."""
    config_storage = ConfigStorage()
    config = config_storage.load()

    console.print("[bold]Configuration:[/bold]\n")
    console.print(f"  author: {config.author}")
    console.print(f"  tissue_dir: {config.tissue_dir}")
    console.print(f"  next_issue_id: {config.next_issue_id}")
    console.print(f"  next_comment_id: {config.next_comment_id}")
