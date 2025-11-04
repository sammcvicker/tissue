"""Label management commands."""

import random

import click
from rich.console import Console

from tissue.models.label import Label
from tissue.storage.config import ConfigStorage
from tissue.storage.label import LabelStorage
from tissue.utils.display import create_labels_table

console = Console()


def generate_random_color() -> str:
    """Generate a random hex color."""
    return f"#{random.randint(0, 0xFFFFFF):06x}"


@click.group(name="label")
def label_group():
    """Manage labels."""
    pass


@label_group.command(name="list")
def list_labels():
    """List all labels."""
    config_storage = ConfigStorage()
    config = config_storage.load()
    label_storage = LabelStorage(config.tissue_dir)

    labels = label_storage.load_all()

    if not labels:
        console.print("[dim]No labels found[/dim]")
        return

    table = create_labels_table(labels)
    console.print(table)
    console.print(f"\n[dim]Total: {len(labels)} label(s)[/dim]")


@label_group.command(name="create")
@click.argument("name")
@click.option("--description", default="", help="Label description")
@click.option("--color", help="Hex color code (e.g., #ff0000)")
def create_label(name: str, description: str, color: str | None):
    """Create a new label."""
    config_storage = ConfigStorage()
    config = config_storage.load()
    label_storage = LabelStorage(config.tissue_dir)

    # Generate random color if not provided
    if not color:
        color = generate_random_color()

    # Validate color format
    if not color.startswith("#") or len(color) != 7:
        console.print("[red]Error:[/red] Color must be in hex format (e.g., #ff0000)")
        raise click.Abort()

    try:
        label = Label(name=name, description=description, color=color)
        label_storage.create(label)
        console.print(f"[green]✓[/green] Created label '{name}' with color {color}")
    except ValueError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise click.Abort()


@label_group.command(name="edit")
@click.argument("name")
@click.option("--new-name", help="Rename label")
@click.option("--description", help="Update description")
@click.option("--color", help="Update color")
def edit_label(name: str, new_name: str | None, description: str | None, color: str | None):
    """Edit a label."""
    config_storage = ConfigStorage()
    config = config_storage.load()
    label_storage = LabelStorage(config.tissue_dir)

    label = label_storage.get(name)
    if not label:
        console.print(f"[red]Error:[/red] Label '{name}' not found")
        raise click.Abort()

    # Update fields
    if new_name:
        label.name = new_name

    if description is not None:
        label.description = description

    if color:
        if not color.startswith("#") or len(color) != 7:
            console.print("[red]Error:[/red] Color must be in hex format (e.g., #ff0000)")
            raise click.Abort()
        label.color = color

    # Save
    if not label_storage.update(name, label):
        console.print(f"[red]Error:[/red] Failed to update label '{name}'")
        raise click.Abort()

    console.print(f"[green]✓[/green] Updated label '{name}'")


@label_group.command(name="delete")
@click.argument("name")
@click.option("--force", is_flag=True, help="Skip confirmation")
def delete_label(name: str, force: bool):
    """Delete a label."""
    config_storage = ConfigStorage()
    config = config_storage.load()
    label_storage = LabelStorage(config.tissue_dir)

    if not label_storage.exists(name):
        console.print(f"[red]Error:[/red] Label '{name}' not found")
        raise click.Abort()

    if not force and not click.confirm(f"Delete label '{name}'?"):
        return

    if label_storage.delete(name):
        console.print(f"[green]✓[/green] Deleted label '{name}'")
    else:
        console.print(f"[red]Error:[/red] Failed to delete label '{name}'")
        raise click.Abort()
