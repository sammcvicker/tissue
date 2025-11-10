"""Milestone management commands."""

import json
from datetime import datetime

import click
from rich.console import Console

from tissue.models.milestone import Milestone
from tissue.storage.issue import IssueStorage
from tissue.storage.milestone import MilestoneStorage
from tissue.utils.display import create_milestones_table

console = Console()


def _count_open_issues_by_milestone(
    milestones: list[Milestone], issue_storage: IssueStorage
) -> dict[str, int]:
    """Count open issues for each milestone.

    Args:
        milestones: List of milestones to count issues for
        issue_storage: Issue storage instance

    Returns:
        Dictionary mapping milestone names to open issue counts
    """
    all_issues = issue_storage.filter_issues(status="open")
    issue_counts = {}
    for milestone in milestones:
        issue_counts[milestone.name] = sum(
            1 for issue in all_issues if issue.milestone == milestone.name
        )
    return issue_counts


def _parse_due_date(due_date_str: str) -> datetime:
    """Parse due date string into datetime.

    Args:
        due_date_str: Date string in ISO format (YYYY-MM-DD)

    Returns:
        Parsed datetime

    Raises:
        click.Abort: If date format is invalid
    """
    try:
        return datetime.fromisoformat(due_date_str)
    except ValueError:
        console.print("[red]Error:[/red] Invalid date format. Use YYYY-MM-DD")
        raise click.Abort() from None


def _apply_milestone_updates(
    milestone: Milestone,
    new_name: str | None,
    title: str | None,
    description: str | None,
    due_date: str | None,
) -> None:
    """Apply updates to a milestone.

    Args:
        milestone: Milestone to update
        new_name: New name (if provided)
        title: New title (if provided)
        description: New description (if provided)
        due_date: New due date string (if provided)
    """
    if new_name:
        milestone.name = new_name

    if title:
        milestone.title = title

    if description is not None:
        milestone.description = description

    if due_date:
        milestone.due_date = _parse_due_date(due_date)


@click.group(name="milestone")
def milestone_group() -> None:
    """Manage milestones."""
    pass


@milestone_group.command(name="list")
@click.option(
    "--status",
    type=click.Choice(["open", "closed", "all"]),
    default="open",
    help="Filter by status",
)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON")
def list_milestones(status: str, output_json: bool) -> None:
    """List all milestones."""
    milestone_storage = MilestoneStorage()
    issue_storage = IssueStorage()

    # Filter milestones
    filter_status = None if status == "all" else status
    milestones = milestone_storage.filter_by_status(filter_status)

    if not milestones:
        if output_json:
            print("[]")
        else:
            console.print("[dim]No milestones found[/dim]")
        return

    # Count open issues for each milestone
    issue_counts = _count_open_issues_by_milestone(milestones, issue_storage)

    if output_json:
        # Add issue counts to output
        milestones_data = []
        for milestone in milestones:
            milestone_dict = milestone.model_dump(mode="json")
            milestone_dict["open_issues"] = issue_counts[milestone.name]
            milestones_data.append(milestone_dict)
        print(json.dumps(milestones_data, indent=2, default=str))
    else:
        table = create_milestones_table(milestones, issue_counts)
        console.print(table)
        console.print(f"\n[dim]Total: {len(milestones)} milestone(s)[/dim]")


@milestone_group.command(name="create")
@click.argument("name")
@click.option("--title", help="Milestone title (defaults to name)")
@click.option("--description", default="", help="Milestone description")
@click.option("--due-date", help="Due date (ISO format: YYYY-MM-DD)")
def create_milestone(name: str, title: str | None, description: str, due_date: str | None) -> None:
    """Create a new milestone."""
    milestone_storage = MilestoneStorage()

    # Use name as title if not provided
    if not title:
        title = name

    # Parse due date
    parsed_due_date = None
    if due_date:
        parsed_due_date = _parse_due_date(due_date)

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
        raise click.Abort() from e


@milestone_group.command(name="edit")
@click.argument("name")
@click.option("--new-name", help="Rename milestone")
@click.option("--title", help="Update title")
@click.option("--description", help="Update description")
@click.option("--due-date", help="Update due date (ISO format: YYYY-MM-DD)")
def edit_milestone(
    name: str,
    new_name: str | None,
    title: str | None,
    description: str | None,
    due_date: str | None,
) -> None:
    """Edit a milestone."""
    milestone_storage = MilestoneStorage()

    milestone = milestone_storage.get(name)
    if not milestone:
        console.print(f"[red]Error:[/red] Milestone '{name}' not found")
        raise click.Abort()

    # Apply updates
    _apply_milestone_updates(milestone, new_name, title, description, due_date)

    # Save
    if not milestone_storage.update(name, milestone):
        console.print(f"[red]Error:[/red] Failed to update milestone '{name}'")
        raise click.Abort()

    console.print(f"[green]✓[/green] Updated milestone '{name}'")


@milestone_group.command(name="close")
@click.argument("name")
def close_milestone(name: str) -> None:
    """Close a milestone."""
    milestone_storage = MilestoneStorage()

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
def reopen_milestone(name: str) -> None:
    """Reopen a milestone."""
    milestone_storage = MilestoneStorage()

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
def delete_milestone(name: str, force: bool) -> None:
    """Delete a milestone."""
    milestone_storage = MilestoneStorage()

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
