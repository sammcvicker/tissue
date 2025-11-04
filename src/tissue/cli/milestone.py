"""Milestone management commands."""

from datetime import datetime

import click
from rich.console import Console

from tissue.models.milestone import Milestone
from tissue.storage.config import ConfigStorage
from tissue.storage.issue import IssueStorage
from tissue.storage.milestone import MilestoneStorage
from tissue.utils.display import create_milestones_table

console = Console()


@click.group(name="milestone")
def milestone_group():
    """Manage milestones."""
    pass


@milestone_group.command(name="list")
@click.option("--status", type=click.Choice(["open", "closed", "all"]), default="open", help="Filter by status")
def list_milestones(status: str):
    """List all milestones."""
    config_storage = ConfigStorage()
    config = config_storage.load()
    milestone_storage = MilestoneStorage(config.tissue_dir)
    issue_storage = IssueStorage(config.tissue_dir)

    # Filter milestones
    filter_status = None if status == "all" else status
    milestones = milestone_storage.filter_by_status(filter_status)

    if not milestones:
        console.print("[dim]No milestones found[/dim]")
        return

    # Count open issues for each milestone
    all_issues = issue_storage.filter_issues(status="open")
    issue_counts = {}
    for milestone in milestones:
        issue_counts[milestone.name] = sum(1 for issue in all_issues if issue.milestone == milestone.name)

    table = create_milestones_table(milestones, issue_counts)
    console.print(table)
    console.print(f"\n[dim]Total: {len(milestones)} milestone(s)[/dim]")


@milestone_group.command(name="create")
@click.argument("name")
@click.option("--title", help="Milestone title (defaults to name)")
@click.option("--description", default="", help="Milestone description")
@click.option("--due-date", help="Due date (ISO format: YYYY-MM-DD)")
def create_milestone(name: str, title: str | None, description: str, due_date: str | None):
    """Create a new milestone."""
    config_storage = ConfigStorage()
    config = config_storage.load()
    milestone_storage = MilestoneStorage(config.tissue_dir)

    # Use name as title if not provided
    if not title:
        title = name

    # Parse due date
    parsed_due_date = None
    if due_date:
        try:
            parsed_due_date = datetime.fromisoformat(due_date)
        except ValueError:
            console.print(f"[red]Error:[/red] Invalid date format. Use YYYY-MM-DD")
            raise click.Abort()

    try:
        milestone = Milestone(
            name=name,
            title=title,
            description=description,
            due_date=parsed_due_date,
        )
        milestone_storage.create(milestone)
        console.print(f"[green]✓[/green] Created milestone '{name}'")
    except ValueError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise click.Abort()


@milestone_group.command(name="edit")
@click.argument("name")
@click.option("--new-name", help="Rename milestone")
@click.option("--title", help="Update title")
@click.option("--description", help="Update description")
@click.option("--due-date", help="Update due date (ISO format: YYYY-MM-DD)")
def edit_milestone(name: str, new_name: str | None, title: str | None, description: str | None, due_date: str | None):
    """Edit a milestone."""
    config_storage = ConfigStorage()
    config = config_storage.load()
    milestone_storage = MilestoneStorage(config.tissue_dir)

    milestone = milestone_storage.get(name)
    if not milestone:
        console.print(f"[red]Error:[/red] Milestone '{name}' not found")
        raise click.Abort()

    # Update fields
    if new_name:
        milestone.name = new_name

    if title:
        milestone.title = title

    if description is not None:
        milestone.description = description

    if due_date:
        try:
            milestone.due_date = datetime.fromisoformat(due_date)
        except ValueError:
            console.print(f"[red]Error:[/red] Invalid date format. Use YYYY-MM-DD")
            raise click.Abort()

    # Save
    if not milestone_storage.update(name, milestone):
        console.print(f"[red]Error:[/red] Failed to update milestone '{name}'")
        raise click.Abort()

    console.print(f"[green]✓[/green] Updated milestone '{name}'")


@milestone_group.command(name="close")
@click.argument("name")
def close_milestone(name: str):
    """Close a milestone."""
    config_storage = ConfigStorage()
    config = config_storage.load()
    milestone_storage = MilestoneStorage(config.tissue_dir)

    milestone = milestone_storage.get(name)
    if not milestone:
        console.print(f"[red]Error:[/red] Milestone '{name}' not found")
        raise click.Abort()

    if milestone.status == "closed":
        console.print(f"[yellow]Warning:[/yellow] Milestone '{name}' is already closed")
        return

    milestone.close()
    milestone_storage.update(name, milestone)
    console.print(f"[green]✓[/green] Closed milestone '{name}'")


@milestone_group.command(name="reopen")
@click.argument("name")
def reopen_milestone(name: str):
    """Reopen a milestone."""
    config_storage = ConfigStorage()
    config = config_storage.load()
    milestone_storage = MilestoneStorage(config.tissue_dir)

    milestone = milestone_storage.get(name)
    if not milestone:
        console.print(f"[red]Error:[/red] Milestone '{name}' not found")
        raise click.Abort()

    if milestone.status == "open":
        console.print(f"[yellow]Warning:[/yellow] Milestone '{name}' is already open")
        return

    milestone.reopen()
    milestone_storage.update(name, milestone)
    console.print(f"[green]✓[/green] Reopened milestone '{name}'")


@milestone_group.command(name="delete")
@click.argument("name")
@click.option("--force", is_flag=True, help="Skip confirmation")
def delete_milestone(name: str, force: bool):
    """Delete a milestone."""
    config_storage = ConfigStorage()
    config = config_storage.load()
    milestone_storage = MilestoneStorage(config.tissue_dir)

    if not milestone_storage.exists(name):
        console.print(f"[red]Error:[/red] Milestone '{name}' not found")
        raise click.Abort()

    if not force and not click.confirm(f"Delete milestone '{name}'?"):
        return

    if milestone_storage.delete(name):
        console.print(f"[green]✓[/green] Deleted milestone '{name}'")
    else:
        console.print(f"[red]Error:[/red] Failed to delete milestone '{name}'")
        raise click.Abort()
