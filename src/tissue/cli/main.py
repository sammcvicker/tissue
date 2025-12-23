"""Main CLI entry point."""

import sys
from pathlib import Path

import click
from rich.console import Console

from tissue.cli.config import config_group
from tissue.cli.issue import issue_group
from tissue.cli.label import label_group
from tissue.cli.migrate import migrate_to_hash_ids
from tissue.cli.milestone import milestone_group
from tissue.storage.config import ConfigStorage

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
cli.add_command(config_group, name="config")
cli.add_command(migrate_to_hash_ids, name="migrate")


# Convenience aliases for common issue commands
@cli.command(name="list")
@click.option(
    "--status",
    type=click.Choice(["open", "closed", "all"]),
    default="open",
    help="Filter by status",
)
@click.option("--label", multiple=True, help="Filter by label")
@click.option("--milestone", help="Filter by milestone")
@click.option("--assignee", help="Filter by assignee")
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
        sort=sort,
        reverse=reverse,
        output_json=output_json,
    )


@cli.command(name="create")
@click.option("--title", prompt=True, help="Issue title")
@click.option("--body", help="Issue body")
@click.option("--label", multiple=True, help="Add label")
@click.option("--milestone", help="Set milestone")
@click.option("--assignee", multiple=True, help="Add assignee")
def create_issue(
    title: str, body: str | None, label: tuple[str], milestone: str | None, assignee: tuple[str]
) -> None:
    """Create a new issue (alias for 'tissue issue create')."""
    from tissue.cli.issue import create

    ctx = click.get_current_context()
    ctx.invoke(create, title=title, body=body, label=label, milestone=milestone, assignee=assignee)


@cli.command(name="view")
@click.argument("issue_id", type=str)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON")
def view_issue(issue_id: str, output_json: bool) -> None:
    """View an issue (alias for 'tissue issue view')."""
    from tissue.cli.issue import view

    ctx = click.get_current_context()
    ctx.invoke(view, issue_id=issue_id, output_json=output_json)


@cli.command(name="edit")
@click.argument("issue_id", type=str)
@click.option("--title", help="Update title")
@click.option("--body", help="Update body")
@click.option("--add-label", multiple=True, help="Add label")
@click.option("--remove-label", multiple=True, help="Remove label")
@click.option("--milestone", help="Set milestone (use empty string to clear)")
@click.option("--add-assignee", multiple=True, help="Add assignee")
@click.option("--remove-assignee", multiple=True, help="Remove assignee")
def edit_issue(
    issue_id: str,
    title: str | None,
    body: str | None,
    add_label: tuple[str],
    remove_label: tuple[str],
    milestone: str | None,
    add_assignee: tuple[str],
    remove_assignee: tuple[str],
) -> None:
    """Edit an issue (alias for 'tissue issue edit')."""
    from tissue.cli.issue import edit

    ctx = click.get_current_context()
    ctx.invoke(
        edit,
        issue_id=issue_id,
        title=title,
        body=body,
        add_label=add_label,
        remove_label=remove_label,
        milestone=milestone,
        add_assignee=add_assignee,
        remove_assignee=remove_assignee,
    )


@cli.command(name="close")
@click.argument("issue_id", type=str)
@click.option("--comment", help="Add closing comment")
def close_issue(issue_id: str, comment: str | None) -> None:
    """Close an issue (alias for 'tissue issue close')."""
    from tissue.cli.issue import close

    ctx = click.get_current_context()
    ctx.invoke(close, issue_id=issue_id, comment=comment)


@cli.command(name="reopen")
@click.argument("issue_id", type=str)
def reopen_issue(issue_id: str) -> None:
    """Reopen a closed issue (alias for 'tissue issue reopen')."""
    from tissue.cli.issue import reopen

    ctx = click.get_current_context()
    ctx.invoke(reopen, issue_id=issue_id)


@cli.command(name="comment")
@click.argument("issue_id", type=str)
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
