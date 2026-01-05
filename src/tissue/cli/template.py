"""Template management commands."""

import json

import click
from rich.console import Console
from rich.table import Table

from tissue.models.template import Template
from tissue.storage.template import TemplateStorage
from tissue.utils.editor import open_editor

console = Console()


def complete_template_names(
    ctx: click.Context, param: click.Parameter, incomplete: str
) -> list[click.shell_completion.CompletionItem]:
    """Shell completion for template names."""
    try:
        storage = TemplateStorage()
        names = storage.list_names()
        return [
            click.shell_completion.CompletionItem(name)
            for name in names
            if name.startswith(incomplete)
        ]
    except FileNotFoundError:
        return []


def _create_templates_table(templates: list[Template]) -> Table:
    """Create a rich table for displaying templates.

    Args:
        templates: List of templates to display

    Returns:
        Rich Table object
    """
    table = Table(title="Templates")
    table.add_column("Name", style="cyan")
    table.add_column("Labels", style="yellow")
    table.add_column("Milestone", style="blue")
    table.add_column("Title Prefix", style="dim")

    for template in templates:
        labels_str = ", ".join(template.labels) if template.labels else "-"
        milestone_str = template.milestone or "-"
        prefix_str = template.title_prefix or "-"

        table.add_row(template.name, labels_str, milestone_str, prefix_str)

    return table


@click.group(name="template")
def template_group() -> None:
    """Manage issue templates."""
    pass


@template_group.command(name="list")
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON")
def list_templates(output_json: bool) -> None:
    """List all templates."""
    template_storage = TemplateStorage()

    templates = template_storage.list_all()

    if not templates:
        if output_json:
            print("[]")
        else:
            console.print("[dim]No templates found[/dim]")
            console.print("[dim]Create one with 'tissue template create <name>'[/dim]")
        return

    if output_json:
        templates_data = [
            {
                "name": t.name,
                "labels": t.labels,
                "assignees": t.assignees,
                "milestone": t.milestone,
                "title_prefix": t.title_prefix,
                "body": t.body,
            }
            for t in templates
        ]
        print(json.dumps(templates_data, indent=2))
    else:
        table = _create_templates_table(templates)
        console.print(table)
        console.print(f"\n[dim]Total: {len(templates)} template(s)[/dim]")


@template_group.command(name="create")
@click.argument("name")
@click.option("--label", multiple=True, help="Default label")
@click.option("--assignee", multiple=True, help="Default assignee")
@click.option("--milestone", help="Default milestone")
@click.option("--title-prefix", help="Prefix for issue titles")
@click.option("--body", help="Template body (opens editor if not provided)")
def create_template(
    name: str,
    label: tuple[str, ...],
    assignee: tuple[str, ...],
    milestone: str | None,
    title_prefix: str | None,
    body: str | None,
) -> None:
    """Create a new template."""
    template_storage = TemplateStorage()

    # Check if template already exists
    if template_storage.exists(name):
        console.print(f"[red]Error:[/red] Template '{name}' already exists")
        console.print("[dim]Use 'tissue template edit' to modify it[/dim]")
        raise click.Abort()

    # Get body from editor if not provided
    if body is None:
        initial_content = """## Description

[Describe the issue here]

## Additional Information

"""
        body = open_editor(initial_content=initial_content, extension=".md")
        if body is None:
            body = ""

    template = Template(
        name=name,
        labels=list(label),
        assignees=list(assignee),
        milestone=milestone,
        title_prefix=title_prefix or "",
        body=body,
    )

    template_storage.save(template)
    console.print(f"[green]✓[/green] Created template '{name}'")


@template_group.command(name="show")
@click.argument("name", shell_complete=complete_template_names)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON")
def show_template(name: str, output_json: bool) -> None:
    """Show template details."""
    template_storage = TemplateStorage()

    template = template_storage.load(name)
    if not template:
        console.print(f"[red]Error:[/red] Template '{name}' not found")
        raise click.Abort()

    if output_json:
        template_data = {
            "name": template.name,
            "labels": template.labels,
            "assignees": template.assignees,
            "milestone": template.milestone,
            "title_prefix": template.title_prefix,
            "body": template.body,
        }
        print(json.dumps(template_data, indent=2))
    else:
        console.print(f"[bold cyan]Template: {template.name}[/bold cyan]")
        console.print()

        if template.labels:
            console.print(f"[yellow]Labels:[/yellow] {', '.join(template.labels)}")
        if template.assignees:
            console.print(f"[blue]Assignees:[/blue] {', '.join(template.assignees)}")
        if template.milestone:
            console.print(f"[magenta]Milestone:[/magenta] {template.milestone}")
        if template.title_prefix:
            console.print(f"[dim]Title Prefix:[/dim] {template.title_prefix}")

        console.print()
        console.print("[bold]Body:[/bold]")
        console.print(template.body or "[dim]No body[/dim]")


@template_group.command(name="edit")
@click.argument("name", shell_complete=complete_template_names)
@click.option("--new-name", help="Rename template")
@click.option("--add-label", multiple=True, help="Add label")
@click.option("--remove-label", multiple=True, help="Remove label")
@click.option("--add-assignee", multiple=True, help="Add assignee")
@click.option("--remove-assignee", multiple=True, help="Remove assignee")
@click.option("--milestone", help="Set milestone (use empty string to clear)")
@click.option("--title-prefix", help="Set title prefix")
@click.option("--body", is_flag=True, help="Edit body in editor")
def edit_template(
    name: str,
    new_name: str | None,
    add_label: tuple[str, ...],
    remove_label: tuple[str, ...],
    add_assignee: tuple[str, ...],
    remove_assignee: tuple[str, ...],
    milestone: str | None,
    title_prefix: str | None,
    body: bool,
) -> None:
    """Edit a template."""
    template_storage = TemplateStorage()

    template = template_storage.load(name)
    if not template:
        console.print(f"[red]Error:[/red] Template '{name}' not found")
        raise click.Abort()

    # Check if new name conflicts
    if new_name and new_name != name and template_storage.exists(new_name):
        console.print(f"[red]Error:[/red] Template '{new_name}' already exists")
        raise click.Abort()

    # Apply updates
    for label in add_label:
        if label not in template.labels:
            template.labels.append(label)

    for label in remove_label:
        if label in template.labels:
            template.labels.remove(label)

    for assignee in add_assignee:
        if assignee not in template.assignees:
            template.assignees.append(assignee)

    for assignee in remove_assignee:
        if assignee in template.assignees:
            template.assignees.remove(assignee)

    if milestone is not None:
        template.milestone = milestone if milestone else None

    if title_prefix is not None:
        template.title_prefix = title_prefix

    if body:
        new_body = open_editor(initial_content=template.body or "", extension=".md")
        if new_body is not None:
            template.body = new_body

    # Handle rename
    if new_name and new_name != name:
        template_storage.delete(name)
        template.name = new_name

    template_storage.save(template)
    final_name = new_name or name
    console.print(f"[green]✓[/green] Updated template '{final_name}'")


@template_group.command(name="delete")
@click.argument("name", shell_complete=complete_template_names)
@click.option("--force", is_flag=True, help="Skip confirmation")
def delete_template(name: str, force: bool) -> None:
    """Delete a template."""
    template_storage = TemplateStorage()

    if not template_storage.exists(name):
        console.print(f"[red]Error:[/red] Template '{name}' not found")
        raise click.Abort()

    if not force and not click.confirm(f"Delete template '{name}'?"):
        return

    if template_storage.delete(name):
        console.print(f"[green]✓[/green] Deleted template '{name}'")
    else:
        console.print(f"[red]Error:[/red] Failed to delete template '{name}'")
        raise click.Abort()
