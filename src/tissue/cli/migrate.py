"""Migration command for upgrading to hash-based IDs."""

import json
import shutil
from pathlib import Path
from typing import Any

import click
from rich.console import Console
from rich.prompt import Confirm

from tissue.models.issue import Issue
from tissue.storage.base import JSONStorage
from tissue.utils.hash import generate_content_hash, short_hash
from tissue.utils.path import find_tissue_dir

console = Console()


def _migrate_comment(comment_data: dict[str, Any]) -> dict[str, Any]:
    """Migrate a comment from int ID to hash ID.

    Args:
        comment_data: Comment data dictionary

    Returns:
        Migrated comment data
    """
    # Generate new hash-based ID
    new_id = generate_content_hash(
        {
            "author": comment_data["author"],
            "body": comment_data["body"],
            "created_at": comment_data["created_at"],
        },
        exclude_fields={"id"},
    )

    return {**comment_data, "id": new_id}


def _migrate_issue(issue_path: Path) -> tuple[dict[str, Any], str]:
    """Migrate an issue from int ID to hash ID.

    Args:
        issue_path: Path to the issue JSON file

    Returns:
        Tuple of (migrated issue data, new hash ID)
    """
    # Load raw JSON
    with open(issue_path) as f:
        issue_data = json.load(f)

    # Generate new hash-based ID
    new_id = generate_content_hash(
        {
            "title": issue_data["title"],
            "author": issue_data["author"],
            "body": issue_data.get("body", ""),
            "created_at": issue_data["created_at"],
        },
        exclude_fields={"id"},
    )

    # Migrate comments
    migrated_comments = [_migrate_comment(c) for c in issue_data.get("comments", [])]

    # Create migrated issue data
    migrated_issue = {**issue_data, "id": new_id, "comments": migrated_comments}

    return migrated_issue, new_id


@click.command(name="migrate")
@click.option(
    "--dry-run",
    is_flag=True,
    help="Show what would be migrated without making changes",
)
def migrate_to_hash_ids(dry_run: bool) -> None:
    """Migrate tissue repository from integer IDs to hash-based IDs.

    This is a breaking change that will:
    - Convert all issue IDs from integers to SHA256 hashes
    - Convert all comment IDs to hash-based IDs
    - Remove next_issue_id and next_comment_id from config
    - Rename all issue files to use hash-based filenames

    IMPORTANT: This operation cannot be undone. A backup will be created.
    """
    tissue_dir = find_tissue_dir()
    if tissue_dir is None:
        console.print("[red]Error:[/red] No .tissue directory found")
        raise click.Abort()

    issues_dir = tissue_dir / "issues"
    if not issues_dir.exists():
        console.print("[yellow]No issues to migrate[/yellow]")
        return

    # Get all issue files
    issue_files = sorted(issues_dir.glob("*.json"))
    if not issue_files:
        console.print("[yellow]No issues to migrate[/yellow]")
        return

    console.print("[bold]Migration Plan:[/bold]")
    console.print(f"Found {len(issue_files)} issue(s) to migrate\n")

    # Analyze migration
    migration_plan = []
    for issue_file in issue_files:
        try:
            # Check if already migrated (hash IDs are 64 chars)
            if len(issue_file.stem) == 64:
                console.print(f"[dim]Skipping {issue_file.name} (already migrated)[/dim]")
                continue

            issue_data, new_id = _migrate_issue(issue_file)
            migration_plan.append((issue_file, issue_data, new_id))

            console.print(f"  {issue_file.name} → {short_hash(new_id)}.json")
            console.print(f"    ID: {issue_file.stem} → {new_id}")
            console.print(f"    Title: {issue_data['title']}")
            console.print(f"    Comments: {len(issue_data['comments'])}\n")

        except Exception as e:
            console.print(f"[red]Error analyzing {issue_file.name}:[/red] {e}")
            raise click.Abort() from e

    if not migration_plan:
        console.print("[green]All issues already migrated![/green]")
        return

    if dry_run:
        console.print("[yellow]Dry run complete. No changes made.[/yellow]")
        return

    # Confirm migration
    console.print("[yellow]⚠️  This is a breaking change that cannot be undone![/yellow]")
    console.print("A backup will be created at .tissue.backup/\n")

    if not Confirm.ask("Proceed with migration?", default=False):
        console.print("[yellow]Migration cancelled[/yellow]")
        return

    # Create backup
    backup_dir = tissue_dir.parent / ".tissue.backup"
    if backup_dir.exists():
        console.print("[yellow]Backup directory exists, removing...[/yellow]")
        shutil.rmtree(backup_dir)

    console.print(f"Creating backup at {backup_dir}...")
    shutil.copytree(tissue_dir, backup_dir)
    console.print("[green]✓[/green] Backup created\n")

    # Perform migration
    console.print("Migrating issues...")
    for issue_file, issue_data, new_id in migration_plan:
        try:
            # Write new file with hash-based name
            new_path = issues_dir / f"{new_id}.json"
            storage = JSONStorage(new_path, Issue)
            issue = Issue(**issue_data)
            storage.save(issue)

            # Remove old file
            issue_file.unlink()

            console.print(f"[green]✓[/green] Migrated {short_hash(new_id)}: {issue.title}")

        except Exception as e:
            console.print(f"[red]Error migrating {issue_file.name}:[/red] {e}")
            console.print(f"[yellow]Restore from backup at {backup_dir}[/yellow]")
            raise click.Abort() from e

    # Update config.json to remove ID counters
    config_path = tissue_dir / "config.json"
    if config_path.exists():
        console.print("\nUpdating config.json...")
        with open(config_path) as f:
            config_data = json.load(f)

        # Remove ID counters if present
        config_data.pop("next_issue_id", None)
        config_data.pop("next_comment_id", None)

        with open(config_path, "w") as f:
            json.dump(config_data, f, indent=2)

        console.print("[green]✓[/green] Updated config.json")

    console.print("\n[green]✓[/green] Migration complete!")
    console.print(f"Migrated {len(migration_plan)} issue(s) to hash-based IDs")
    console.print(f"Backup available at: {backup_dir}")
