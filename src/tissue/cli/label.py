"""Label management commands."""

import json
import random

import click
from rich.console import Console

from tissue.models.label import Label
from tissue.storage.label import LabelStorage
from tissue.utils.display import create_labels_table

console = Console()


def generate_random_color() -> str:
    """Generate a random hex color."""
    return f"#{random.randint(0, 0xFFFFFF):06x}"


def _validate_color_format(color: str) -> None:
    """Validate hex color format.

    Args:
        color: Color string to validate

    Raises:
        click.Abort: If color format is invalid
    """
    if not color.startswith("#") or len(color) != 7:
        console.print("[red]Error:[/red] Color must be in hex format (e.g., #ff0000)")
        raise click.Abort()


def _apply_label_updates(
    label: Label,
    new_name: str | None,
    description: str | None,
    color: str | None,
) -> None:
    """Apply updates to a label.

    Args:
        label: Label to update
        new_name: New name (if provided)
        description: New description (if provided)
        color: New color (if provided, must be validated first)
    """
    if new_name:
        label.name = new_name

    if description is not None:
        label.description = description

    if color:
        label.color = color


@click.group(name="label")
def label_group() -> None:
    """Manage labels."""
    pass


@label_group.command(name="list")
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON")
def list_labels(output_json: bool) -> None:
    """List all labels."""
    label_storage = LabelStorage()

    labels = label_storage.load_all()

    if not labels:
        if output_json:
            print("[]")
        else:
            console.print("[dim]No labels found[/dim]")
        return

    if output_json:
        # Output as JSON array
        labels_data = [label.model_dump(mode="json") for label in labels]
        print(json.dumps(labels_data, indent=2, default=str))
    else:
        table = create_labels_table(labels)
        console.print(table)
        console.print(f"\n[dim]Total: {len(labels)} label(s)[/dim]")


@label_group.command(name="create")
@click.argument("name")
@click.option("--description", default="", help="Label description")
@click.option("--color", help="Hex color code (e.g., #ff0000)")
def create_label(name: str, description: str, color: str | None) -> None:
    """Create a new label."""
    label_storage = LabelStorage()

    # Generate random color if not provided
    if not color:
        color = generate_random_color()

    # Validate color format
    _validate_color_format(color)

    try:
        label = Label(name=name, description=description, color=color)
        label_storage.create(label)
        console.print(f"[green]✓[/green] Created label '{name}' with color {color}")
    except ValueError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise click.Abort() from e


@label_group.command(name="edit")
@click.argument("name")
@click.option("--new-name", help="Rename label")
@click.option("--description", help="Update description")
@click.option("--color", help="Update color")
def edit_label(name: str, new_name: str | None, description: str | None, color: str | None) -> None:
    """Edit a label."""
    label_storage = LabelStorage()

    label = label_storage.get(name)
    if not label:
        console.print(f"[red]Error:[/red] Label '{name}' not found")
        raise click.Abort()

    # Validate color if provided
    if color:
        _validate_color_format(color)

    # Apply updates
    _apply_label_updates(label, new_name, description, color)

    # Save
    if not label_storage.update(name, label):
        console.print(f"[red]Error:[/red] Failed to update label '{name}'")
        raise click.Abort()

    console.print(f"[green]✓[/green] Updated label '{name}'")


@label_group.command(name="delete")
@click.argument("name")
@click.option("--force", is_flag=True, help="Skip confirmation")
def delete_label(name: str, force: bool) -> None:
    """Delete a label."""
    label_storage = LabelStorage()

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
