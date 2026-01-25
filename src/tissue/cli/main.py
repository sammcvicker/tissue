"""Main CLI entry point."""

import json
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.text import Text

from tissue.cli.completion import (
    complete_issue_ids,
    complete_labels,
    complete_milestones,
    completion_cmd,
)
from tissue.cli.config import config_group
from tissue.cli.issue import issue_group
from tissue.cli.label import label_group
from tissue.cli.migrate import migrate_to_hash_ids
from tissue.cli.milestone import milestone_group
from tissue.cli.template import complete_template_names, template_group
from tissue.search import SearchResult, get_context_snippet, search_issues
from tissue.storage.config import ConfigStorage
from tissue.storage.issue import IssueStorage

console = Console()


@click.group()
@click.version_option(version="0.1.0", prog_name="tissue")
def cli() -> None:
    """Tissue - Local issue tracking system."""
    pass


@cli.command()
@click.option("--author", prompt="Your name/email", help="Default author for issues")
@click.option("--tissue-dir", default=".tissue", help="Storage directory")
def init(author: str, tissue_dir: str) -> None:
    """Initialize a new tissue repository."""
    tissue_path = Path(tissue_dir)

    if tissue_path.exists():
        console.print(f"[yellow]Warning:[/yellow] {tissue_dir} already exists")
        if not click.confirm("Reinitialize?"):
            return

    # Create directory structure
    tissue_path.mkdir(parents=True, exist_ok=True)
    (tissue_path / "issues").mkdir(exist_ok=True)

    # Initialize config
    config_storage = ConfigStorage(tissue_dir=tissue_path)
    from tissue.models.config import Config

    config = Config(author=author, tissue_dir=tissue_path)
    config_storage.save(config)

    # Initialize empty labels and milestones
    (tissue_path / "labels.json").write_text("[]")
    (tissue_path / "milestones.json").write_text("[]")

    console.print(f"[green]✓[/green] Initialized tissue repository in {tissue_dir}")
    console.print(f"[dim]  Author: {author}[/dim]")


# Register command groups
cli.add_command(issue_group, name="issue")
cli.add_command(label_group, name="label")
cli.add_command(milestone_group, name="milestone")
cli.add_command(template_group, name="template")
cli.add_command(config_group, name="config")
cli.add_command(migrate_to_hash_ids, name="migrate")
cli.add_command(completion_cmd, name="completion")


def _format_search_result(result: SearchResult, context_chars: int = 50) -> None:
    """Format and print a search result with context snippets.

    Args:
        result: Search result to display
        context_chars: Number of context characters around matches
    """
    issue = result.issue
    short_id = issue.id[:8]

    # Print issue header
    status_color = "green" if issue.status == "open" else "red"
    console.print(
        f"[bold blue]#{short_id}[/bold blue] "
        f"[{status_color}][{issue.status}][/{status_color}] "
        f"[bold]{issue.title}[/bold]"
    )

    # Group matches by field
    shown_fields: set[tuple[str, int | None]] = set()

    for match in result.matches:
        field_key = (match.field, match.comment_index)

        # Only show one snippet per field
        if field_key in shown_fields:
            continue
        shown_fields.add(field_key)

        # Get context snippet
        snippet, match_start, match_end = get_context_snippet(
            match.text, match.start, match.end, context_chars
        )

        # Create highlighted text
        text = Text()
        text.append(snippet[:match_start])
        text.append(snippet[match_start:match_end], style="bold yellow")
        text.append(snippet[match_end:])

        # Print field label and snippet
        if match.field == "title":
            field_label = "[dim]title:[/dim]"
        elif match.field == "body":
            field_label = "[dim]body:[/dim]"
        else:
            field_label = f"[dim]comment {match.comment_index}:[/dim]"

        console.print(f"  {field_label} ", end="")
        console.print(text)

    console.print()


@cli.command(name="search")
@click.argument("query", nargs=-1, required=True)
@click.option(
    "--status",
    type=click.Choice(["open", "closed", "all"]),
    default="all",
    help="Filter by status",
)
@click.option("--limit", "-n", type=int, default=20, help="Maximum results to show")
@click.option("--context", "-c", type=int, default=50, help="Context chars around matches")
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON")
def search_cmd(
    query: tuple[str, ...],
    status: str,
    limit: int,
    context: int,
    output_json: bool,
) -> None:
    """Search issues and comments.

    Searches through issue titles, bodies, and comments for matching text.

    Examples:

        tissue search bug fix

        tissue search "exact phrase"

        tissue search error OR warning

        tissue search authentication --status open
    """
    try:
        storage = IssueStorage()
    except FileNotFoundError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise SystemExit(1) from e

    # Join query parts
    query_str = " ".join(query)

    # Get issues (filter by status if not "all")
    issues = storage.list_all() if status == "all" else storage.filter_issues(status=status)

    # Search
    results = search_issues(issues, query_str)

    # Apply limit
    results = results[:limit]

    if output_json:
        # JSON output
        output = []
        for result in results:
            output.append(
                {
                    "issue_id": result.issue.id,
                    "short_id": result.issue.id[:8],
                    "title": result.issue.title,
                    "status": result.issue.status,
                    "score": result.score,
                    "matches": [
                        {
                            "field": m.field,
                            "start": m.start,
                            "end": m.end,
                            "comment_index": m.comment_index,
                        }
                        for m in result.matches
                    ],
                }
            )
        console.print(json.dumps(output, indent=2))
        return

    if not results:
        console.print(f"[yellow]No results found for:[/yellow] {query_str}")
        return

    console.print(f"[dim]Found {len(results)} result(s) for:[/dim] [bold]{query_str}[/bold]\n")

    for result in results:
        _format_search_result(result, context)


# Convenience aliases for common issue commands
@cli.command(name="list")
@click.option(
    "--status",
    type=click.Choice(["open", "closed", "all"]),
    default="open",
    help="Filter by status",
)
@click.option("--label", multiple=True, shell_complete=complete_labels, help="Filter by label")
@click.option("--milestone", shell_complete=complete_milestones, help="Filter by milestone")
@click.option("--assignee", help="Filter by assignee")
@click.option("--blocked", is_flag=True, help="Show only blocked issues")
@click.option("--unblocked", is_flag=True, help="Show only unblocked issues")
@click.option(
    "--sort", type=click.Choice(["id", "created", "updated"]), default="id", help="Sort order"
)
@click.option("--reverse", is_flag=True, help="Reverse sort order")
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON")
def list_issues(
    status: str,
    label: tuple[str],
    milestone: str | None,
    assignee: str | None,
    blocked: bool,
    unblocked: bool,
    sort: str,
    reverse: bool,
    output_json: bool,
) -> None:
    """List issues (alias for 'tissue issue list')."""
    from tissue.cli.issue import list_cmd

    ctx = click.get_current_context()
    ctx.invoke(
        list_cmd,
        status=status,
        label=label,
        milestone=milestone,
        assignee=assignee,
        blocked=blocked,
        unblocked=unblocked,
        sort=sort,
        reverse=reverse,
        output_json=output_json,
    )


@cli.command(name="create")
@click.option("--title", help="Issue title")
@click.option("--body", help="Issue body")
@click.option("--label", multiple=True, shell_complete=complete_labels, help="Add label")
@click.option("--milestone", shell_complete=complete_milestones, help="Set milestone")
@click.option("--assignee", multiple=True, help="Add assignee")
@click.option("--template", "-t", shell_complete=complete_template_names, help="Use template")
def create_issue(
    title: str | None,
    body: str | None,
    label: tuple[str],
    milestone: str | None,
    assignee: tuple[str],
    template: str | None,
) -> None:
    """Create a new issue (alias for 'tissue issue create')."""
    from tissue.cli.issue import create

    ctx = click.get_current_context()
    ctx.invoke(
        create,
        title=title,
        body=body,
        label=label,
        milestone=milestone,
        assignee=assignee,
        template=template,
    )


@cli.command(name="view")
@click.argument("issue_id", type=str, shell_complete=complete_issue_ids)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON")
def view_issue(issue_id: str, output_json: bool) -> None:
    """View an issue (alias for 'tissue issue view')."""
    from tissue.cli.issue import view

    ctx = click.get_current_context()
    ctx.invoke(view, issue_id=issue_id, output_json=output_json)


@cli.command(name="show", hidden=True)
@click.argument("issue_id", type=str, shell_complete=complete_issue_ids)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON")
def show_issue(issue_id: str, output_json: bool) -> None:
    """Alias for 'view' command."""
    from tissue.cli.issue import view

    ctx = click.get_current_context()
    ctx.invoke(view, issue_id=issue_id, output_json=output_json)


@cli.command(name="edit")
@click.argument("issue_ids", nargs=-1, type=str, shell_complete=complete_issue_ids)
@click.option("--title", help="Update title (single issue only)")
@click.option("--body", help="Update body (single issue only)")
@click.option("--add-label", multiple=True, shell_complete=complete_labels, help="Add label")
@click.option("--remove-label", multiple=True, shell_complete=complete_labels, help="Remove label")
@click.option(
    "--milestone",
    shell_complete=complete_milestones,
    help="Set milestone (use empty string to clear)",
)
@click.option("--add-assignee", multiple=True, help="Add assignee")
@click.option("--remove-assignee", multiple=True, help="Remove assignee")
@click.option(
    "--blocked-by",
    multiple=True,
    shell_complete=complete_issue_ids,
    help="Add blocking issue (single issue only)",
)
@click.option(
    "--blocks",
    multiple=True,
    shell_complete=complete_issue_ids,
    help="Add issue that this blocks (single issue only)",
)
@click.option(
    "--remove-blocked-by",
    multiple=True,
    shell_complete=complete_issue_ids,
    help="Remove blocking issue (single issue only)",
)
@click.option(
    "--remove-blocks",
    multiple=True,
    shell_complete=complete_issue_ids,
    help="Remove blocked issue (single issue only)",
)
@click.option("--yes", "-y", is_flag=True, help="Skip confirmation prompt")
@click.option("--force", "-f", is_flag=True, help="Required for bulk ops on >5 issues")
@click.option(
    "--select-label",
    "filter_label",
    multiple=True,
    shell_complete=complete_labels,
    help="Select issues by label (for filter-based bulk edit)",
)
@click.option(
    "--select-milestone",
    "filter_milestone",
    shell_complete=complete_milestones,
    help="Select issues by milestone (for filter-based bulk edit)",
)
def edit_issue(
    issue_ids: tuple[str, ...],
    title: str | None,
    body: str | None,
    add_label: tuple[str],
    remove_label: tuple[str],
    milestone: str | None,
    add_assignee: tuple[str],
    remove_assignee: tuple[str],
    blocked_by: tuple[str, ...],
    blocks: tuple[str, ...],
    remove_blocked_by: tuple[str, ...],
    remove_blocks: tuple[str, ...],
    yes: bool,
    force: bool,
    filter_label: tuple[str, ...],
    filter_milestone: str | None,
) -> None:
    """Edit one or more issues (alias for 'tissue issue edit')."""
    from tissue.cli.issue import edit

    ctx = click.get_current_context()
    ctx.invoke(
        edit,
        issue_ids=issue_ids,
        title=title,
        body=body,
        add_label=add_label,
        remove_label=remove_label,
        milestone=milestone,
        add_assignee=add_assignee,
        remove_assignee=remove_assignee,
        blocked_by=blocked_by,
        blocks=blocks,
        remove_blocked_by=remove_blocked_by,
        remove_blocks=remove_blocks,
        yes=yes,
        force=force,
        filter_label=filter_label,
        filter_milestone=filter_milestone,
    )


@cli.command(name="close")
@click.argument("issue_ids", nargs=-1, type=str, shell_complete=complete_issue_ids)
@click.option("--comment", help="Add closing comment")
@click.option(
    "--force",
    "-f",
    is_flag=True,
    help="Close even if issues block others or for bulk ops on >5 issues",
)
@click.option("--yes", "-y", is_flag=True, help="Skip confirmation prompt")
@click.option(
    "--label",
    "filter_label",
    multiple=True,
    shell_complete=complete_labels,
    help="Select issues by label (for filter-based bulk close)",
)
@click.option(
    "--milestone",
    "filter_milestone",
    shell_complete=complete_milestones,
    help="Select issues by milestone (for filter-based bulk close)",
)
def close_issue(
    issue_ids: tuple[str, ...],
    comment: str | None,
    force: bool,
    yes: bool,
    filter_label: tuple[str, ...],
    filter_milestone: str | None,
) -> None:
    """Close one or more issues (alias for 'tissue issue close')."""
    from tissue.cli.issue import close

    ctx = click.get_current_context()
    ctx.invoke(
        close,
        issue_ids=issue_ids,
        comment=comment,
        force=force,
        yes=yes,
        filter_label=filter_label,
        filter_milestone=filter_milestone,
    )


@cli.command(name="reopen")
@click.argument("issue_ids", nargs=-1, type=str, shell_complete=complete_issue_ids)
@click.option("--yes", "-y", is_flag=True, help="Skip confirmation prompt")
@click.option("--force", "-f", is_flag=True, help="Required for bulk ops on >5 issues")
def reopen_issue(issue_ids: tuple[str, ...], yes: bool, force: bool) -> None:
    """Reopen one or more closed issues (alias for 'tissue issue reopen')."""
    from tissue.cli.issue import reopen

    ctx = click.get_current_context()
    ctx.invoke(reopen, issue_ids=issue_ids, yes=yes, force=force)


@cli.command(name="delete")
@click.argument("issue_ids", nargs=-1, type=str, shell_complete=complete_issue_ids)
@click.option("--force", "-f", is_flag=True, help="Required for delete operations")
@click.option("--yes", "-y", is_flag=True, help="Skip confirmation prompt")
@click.option(
    "--select-label",
    "filter_label",
    multiple=True,
    shell_complete=complete_labels,
    help="Select issues by label (for filter-based bulk delete)",
)
@click.option(
    "--select-milestone",
    "filter_milestone",
    shell_complete=complete_milestones,
    help="Select issues by milestone (for filter-based bulk delete)",
)
def delete_issue(
    issue_ids: tuple[str, ...],
    force: bool,
    yes: bool,
    filter_label: tuple[str, ...],
    filter_milestone: str | None,
) -> None:
    """Delete one or more issues permanently (alias for 'tissue issue delete')."""
    from tissue.cli.issue import delete

    ctx = click.get_current_context()
    ctx.invoke(
        delete,
        issue_ids=issue_ids,
        force=force,
        yes=yes,
        filter_label=filter_label,
        filter_milestone=filter_milestone,
    )


@cli.command(name="comment")
@click.argument("issue_id", type=str, shell_complete=complete_issue_ids)
@click.option("--body", help="Comment text")
def comment_issue(issue_id: str, body: str | None) -> None:
    """Add a comment to an issue (alias for 'tissue issue comment')."""
    from tissue.cli.issue import add_comment

    ctx = click.get_current_context()
    ctx.invoke(add_comment, issue_id=issue_id, body=body)


def main() -> None:
    """Entry point for the CLI."""
    try:
        cli()
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
