"""Main CLI entry point."""

import sys
from pathlib import Path

import click
from rich.console import Console

from tissue.cli.config import config_group
from tissue.cli.issue import issue_group
from tissue.cli.label import label_group
from tissue.cli.milestone import milestone_group
from tissue.storage.config import ConfigStorage

console = Console()


@click.group()
@click.version_option(version="0.1.0", prog_name="tissue")
def cli():
    """Tissue - Local issue tracking system."""
    pass


@cli.command()
@click.option("--author", prompt="Your name/email", help="Default author for issues")
@click.option("--tissue-dir", default=".tissue", help="Storage directory")
def init(author: str, tissue_dir: str):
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
    config_storage = ConfigStorage(tissue_path)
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

# Convenience aliases for common commands
@cli.command(name="list")
@click.option("--status", type=click.Choice(["open", "closed", "all"]), default="open", help="Filter by status")
@click.option("--label", multiple=True, help="Filter by label")
@click.option("--milestone", help="Filter by milestone")
@click.option("--assignee", help="Filter by assignee")
@click.option("--sort", type=click.Choice(["id", "created", "updated"]), default="id", help="Sort order")
@click.option("--reverse", is_flag=True, help="Reverse sort order")
def list_issues(status: str, label: tuple[str], milestone: str | None, assignee: str | None, sort: str, reverse: bool):
    """List issues (alias for 'tissue issue list')."""
    from tissue.cli.issue import list_cmd

    ctx = click.get_current_context()
    ctx.invoke(list_cmd, status=status, label=label, milestone=milestone, assignee=assignee, sort=sort, reverse=reverse)


@cli.command(name="new")
@click.option("--title", prompt=True, help="Issue title")
@click.option("--body", help="Issue body")
@click.option("--label", multiple=True, help="Add label")
@click.option("--milestone", help="Set milestone")
@click.option("--assignee", multiple=True, help="Add assignee")
def new_issue(title: str, body: str | None, label: tuple[str], milestone: str | None, assignee: tuple[str]):
    """Create a new issue (alias for 'tissue issue new')."""
    from tissue.cli.issue import new

    ctx = click.get_current_context()
    ctx.invoke(new, title=title, body=body, label=label, milestone=milestone, assignee=assignee)


@cli.command(name="view")
@click.argument("issue_id", type=int)
@click.option("--json", "output_json", is_flag=True, help="Output raw JSON")
def view_issue(issue_id: int, output_json: bool):
    """View an issue (alias for 'tissue issue view')."""
    from tissue.cli.issue import view

    ctx = click.get_current_context()
    ctx.invoke(view, issue_id=issue_id, output_json=output_json)


def main():
    """Entry point for the CLI."""
    try:
        cli()
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
