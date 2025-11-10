"""Display utilities using Rich."""

from rich.console import Console
from rich.markdown import Markdown
from rich.table import Table

from tissue.models.issue import Issue
from tissue.models.label import Label
from tissue.models.milestone import Milestone
from tissue.utils.time import relative_time

console = Console()


def create_issues_table(issues: list[Issue]) -> Table:
    """Create a Rich table for displaying issues.

    Args:
        issues: List of issues to display

    Returns:
        Formatted Rich table
    """
    # Import here to avoid circular import
    from tissue.utils.hash import short_hash

    table = Table(title="Issues")
    table.add_column("ID", justify="right", style="cyan")
    table.add_column("Title", style="white")
    table.add_column("Status", justify="center")
    table.add_column("Labels", style="magenta")
    table.add_column("Milestone", style="yellow")
    table.add_column("Assignees", style="blue")
    table.add_column("Updated", style="dim")

    for issue in issues:
        status_style = "green" if issue.status == "open" else "red"
        status = f"[{status_style}]{issue.status}[/{status_style}]"

        labels = ", ".join(issue.labels) if issue.labels else "-"
        milestone = issue.milestone or "-"
        assignees = ", ".join(issue.assignees) if issue.assignees else "-"
        updated = relative_time(issue.updated_at)

        table.add_row(
            short_hash(issue.id),
            issue.title,
            status,
            labels,
            milestone,
            assignees,
            updated,
        )

    return table


def create_labels_table(labels: list[Label]) -> Table:
    """Create a Rich table for displaying labels.

    Args:
        labels: List of labels to display

    Returns:
        Formatted Rich table
    """
    table = Table(title="Labels")
    table.add_column("Name", style="bold")
    table.add_column("Description")
    table.add_column("Color", justify="center")

    for label in labels:
        # Show color as a colored box
        color_display = f"[{label.color}]\u25a0[/{label.color}] {label.color}"
        table.add_row(label.name, label.description or "-", color_display)

    return table


def create_milestones_table(
    milestones: list[Milestone], issue_counts: dict[str, int] | None = None
) -> Table:
    """Create a Rich table for displaying milestones.

    Args:
        milestones: List of milestones to display
        issue_counts: Optional dict mapping milestone names to open issue counts

    Returns:
        Formatted Rich table
    """
    table = Table(title="Milestones")
    table.add_column("Name", style="bold")
    table.add_column("Title")
    table.add_column("Due Date", style="yellow")
    table.add_column("Status", justify="center")

    if issue_counts is not None:
        table.add_column("Open Issues", justify="right", style="cyan")

    for milestone in milestones:
        status_style = "green" if milestone.status == "open" else "red"
        status = f"[{status_style}]{milestone.status}[/{status_style}]"

        due_date = milestone.due_date.strftime("%Y-%m-%d") if milestone.due_date else "-"

        row = [milestone.name, milestone.title, due_date, status]

        if issue_counts is not None:
            count = issue_counts.get(milestone.name, 0)
            row.append(str(count))

        table.add_row(*row)

    return table


def display_issue_detail(issue: Issue) -> None:
    """Display detailed view of an issue.

    Args:
        issue: Issue to display
    """
    # Import here to avoid circular import
    from tissue.utils.hash import short_hash

    console.print(f"\n[bold cyan]Issue #{short_hash(issue.id)}[/bold cyan]: {issue.title}")
    console.print(f"[dim]ID: {issue.id}[/dim]")
    console.print(f"[dim]Created by {issue.author} {relative_time(issue.created_at)}[/dim]\n")

    # Status
    status_style = "green" if issue.status == "open" else "red"
    console.print(f"Status: [{status_style}]{issue.status}[/{status_style}]")

    # Labels
    if issue.labels:
        labels_str = ", ".join(f"[magenta]{label}[/magenta]" for label in issue.labels)
        console.print(f"Labels: {labels_str}")
    else:
        console.print("Labels: [dim]-[/dim]")

    # Milestone
    if issue.milestone:
        console.print(f"Milestone: [yellow]{issue.milestone}[/yellow]")

    # Assignees
    if issue.assignees:
        assignees_str = ", ".join(issue.assignees)
        console.print(f"Assignees: {assignees_str}")

    # Timestamps
    console.print(f"\nCreated: {relative_time(issue.created_at)}")
    console.print(f"Updated: {relative_time(issue.updated_at)}")
    if issue.closed_at:
        console.print(f"Closed: {relative_time(issue.closed_at)}")

    # Body
    if issue.body:
        console.print("\n[bold]Description:[/bold]")
        console.print(Markdown(issue.body))

    # Comments
    if issue.comments:
        console.print(f"\n[bold]Comments ({len(issue.comments)}):[/bold]\n")
        for comment in issue.comments:
            console.print(
                f"[bold]{comment.author}[/bold] commented {relative_time(comment.created_at)}:"
            )
            console.print(Markdown(comment.body))
            console.print()
