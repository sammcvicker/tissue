"""Display utilities using Rich."""

import os

from rich.box import MINIMAL, ROUNDED, SIMPLE, SQUARE, Box
from rich.console import Console
from rich.markdown import Markdown
from rich.table import Table

from tissue.models.config import Config, DisplaySettings
from tissue.models.issue import Issue
from tissue.models.label import Label
from tissue.models.milestone import Milestone
from tissue.utils.time import format_time


def _get_display_config() -> DisplaySettings:
    """Get display settings from config, with fallback to defaults.

    Returns:
        DisplaySettings from config or default settings
    """
    try:
        from tissue.storage.config import ConfigStorage

        storage = ConfigStorage()
        return storage.load().display
    except FileNotFoundError:
        return DisplaySettings()


def _get_console() -> Console:
    """Get a console configured with display settings.

    Returns:
        Configured Rich Console
    """
    config = _get_display_config()
    # Respect NO_COLOR environment variable
    no_color = os.environ.get("NO_COLOR") is not None
    force_terminal = None if config.color_output and not no_color else False
    return Console(force_terminal=force_terminal, no_color=no_color or not config.color_output)


def _get_table_box(style: str) -> Box:
    """Get Rich Box style from config string.

    Args:
        style: Table style name

    Returns:
        Rich Box style
    """
    styles: dict[str, Box] = {
        "rounded": ROUNDED,
        "square": SQUARE,
        "minimal": MINIMAL,
        "simple": SIMPLE,
    }
    return styles.get(style, ROUNDED)


def _truncate_title(title: str, max_length: int) -> str:
    """Truncate title to max length with ellipsis.

    Args:
        title: Title to truncate
        max_length: Maximum length

    Returns:
        Truncated title
    """
    if len(title) <= max_length:
        return title
    return title[: max_length - 1] + "…"


console = Console()


def create_issues_table(issues: list[Issue], config: Config | None = None) -> Table:
    """Create a Rich table for displaying issues.

    Args:
        issues: List of issues to display
        config: Optional config (loads from storage if not provided)

    Returns:
        Formatted Rich table
    """
    # Import here to avoid circular import
    from tissue.utils.hash import short_hash

    display = config.display if config else _get_display_config()
    box_style = _get_table_box(display.table_style)

    table = Table(title="Issues", box=box_style)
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
        updated = format_time(issue.updated_at, display.date_format)
        title = _truncate_title(issue.title, display.max_title_length)

        table.add_row(
            short_hash(issue.id),
            title,
            status,
            labels,
            milestone,
            assignees,
            updated,
        )

    return table


def create_labels_table(labels: list[Label], config: Config | None = None) -> Table:
    """Create a Rich table for displaying labels.

    Args:
        labels: List of labels to display
        config: Optional config (loads from storage if not provided)

    Returns:
        Formatted Rich table
    """
    display = config.display if config else _get_display_config()
    box_style = _get_table_box(display.table_style)

    table = Table(title="Labels", box=box_style)
    table.add_column("Name", style="bold")
    table.add_column("Description")
    table.add_column("Color", justify="center")

    for label in labels:
        # Show color as a colored box
        color_display = f"[{label.color}]\u25a0[/{label.color}] {label.color}"
        table.add_row(label.name, label.description or "-", color_display)

    return table


def create_milestones_table(
    milestones: list[Milestone],
    issue_counts: dict[str, int] | None = None,
    config: Config | None = None,
) -> Table:
    """Create a Rich table for displaying milestones.

    Args:
        milestones: List of milestones to display
        issue_counts: Optional dict mapping milestone names to open issue counts
        config: Optional config (loads from storage if not provided)

    Returns:
        Formatted Rich table
    """
    display = config.display if config else _get_display_config()
    box_style = _get_table_box(display.table_style)

    table = Table(title="Milestones", box=box_style)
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


def display_issue_detail(
    issue: Issue,
    config: Config | None = None,
    blocking_issues: list[Issue] | None = None,
    blocked_issues: list[Issue] | None = None,
) -> None:
    """Display detailed view of an issue.

    Args:
        issue: Issue to display
        config: Optional config (loads from storage if not provided)
        blocking_issues: List of issues blocking this one (optional, for display)
        blocked_issues: List of issues blocked by this one (optional, for display)
    """
    # Import here to avoid circular import
    from tissue.utils.hash import short_hash

    display = config.display if config else _get_display_config()

    console.print(f"\n[bold cyan]Issue #{short_hash(issue.id)}[/bold cyan]: {issue.title}")
    console.print(f"[dim]ID: {issue.id}[/dim]")
    console.print(
        f"[dim]Created by {issue.author} {format_time(issue.created_at, display.date_format)}[/dim]\n"
    )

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

    # Dependencies
    if blocking_issues:
        console.print("\n[bold red]Blocked by:[/bold red]")
        for blocker in blocking_issues:
            status_color = "green" if blocker.status == "open" else "dim"
            console.print(
                f"  • [{status_color}]#{short_hash(blocker.id)}[/{status_color}] {blocker.title}"
            )
    elif issue.blocked_by:
        # Show IDs if we don't have the full issue objects
        console.print("\n[bold red]Blocked by:[/bold red]")
        for blocker_id in issue.blocked_by:
            console.print(f"  • #{short_hash(blocker_id)}")

    if blocked_issues:
        console.print("\n[bold yellow]Blocks:[/bold yellow]")
        for blocked in blocked_issues:
            status_color = "green" if blocked.status == "open" else "dim"
            console.print(
                f"  • [{status_color}]#{short_hash(blocked.id)}[/{status_color}] {blocked.title}"
            )
    elif issue.blocks:
        # Show IDs if we don't have the full issue objects
        console.print("\n[bold yellow]Blocks:[/bold yellow]")
        for blocked_id in issue.blocks:
            console.print(f"  • #{short_hash(blocked_id)}")

    # Timestamps
    console.print(f"\nCreated: {format_time(issue.created_at, display.date_format)}")
    console.print(f"Updated: {format_time(issue.updated_at, display.date_format)}")
    if issue.closed_at:
        console.print(f"Closed: {format_time(issue.closed_at, display.date_format)}")

    # Body
    if issue.body:
        console.print("\n[bold]Description:[/bold]")
        console.print(Markdown(issue.body))

    # Comments
    if issue.comments:
        console.print(f"\n[bold]Comments ({len(issue.comments)}):[/bold]\n")
        for comment in issue.comments:
            console.print(
                f"[bold]{comment.author}[/bold] commented "
                f"{format_time(comment.created_at, display.date_format)}:"
            )
            console.print(Markdown(comment.body))
            console.print()
