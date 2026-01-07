"""CLI helpers for bulk operations."""

from dataclasses import dataclass, field

import click

from tissue.models.issue import Issue
from tissue.storage.issue import IssueStorage
from tissue.utils.bulk import format_issue_list, resolve_multiple_ids, validate_bulk_threshold
from tissue.utils.display import console
from tissue.utils.hash import short_hash


@dataclass
class BulkOperationResult:
    """Result of a bulk operation."""

    succeeded: list[tuple[str, Issue]] = field(default_factory=list)
    failed: list[tuple[str, str]] = field(default_factory=list)
    skipped: list[tuple[str, str]] = field(default_factory=list)

    @property
    def success_count(self) -> int:
        """Number of successful operations."""
        return len(self.succeeded)

    @property
    def failure_count(self) -> int:
        """Number of failed operations."""
        return len(self.failed)

    @property
    def skipped_count(self) -> int:
        """Number of skipped operations."""
        return len(self.skipped)


def resolve_issue_selection(
    issue_ids: tuple[str, ...],
    filter_label: tuple[str, ...] | None,
    filter_milestone: str | None,
    filter_status: str | None,
    storage: IssueStorage,
) -> tuple[list[Issue], list[str]]:
    """Resolve issue selection from IDs or filters.

    Args:
        issue_ids: Explicit issue IDs
        filter_label: Filter by labels
        filter_milestone: Filter by milestone
        filter_status: Filter by status
        storage: IssueStorage instance

    Returns:
        Tuple of (resolved_issues, not_found_ids)

    Raises:
        click.UsageError: If both IDs and filters provided, or neither
    """
    has_ids = len(issue_ids) > 0
    has_filters = bool(filter_label) or filter_milestone is not None

    if has_ids and has_filters:
        raise click.UsageError(
            "Cannot use both issue IDs and filter options. Choose one selection method."
        )

    if has_ids:
        return resolve_multiple_ids(issue_ids, storage)

    if has_filters:
        issues = storage.filter_issues(
            status=filter_status,
            labels=list(filter_label) if filter_label else None,
            milestone=filter_milestone,
        )
        return issues, []

    raise click.UsageError("Provide issue IDs or use filter options (--label, --milestone).")


def display_bulk_preview(
    issues: list[Issue],
    operation: str,
    changes: dict | None = None,
) -> None:
    """Display preview of bulk operation.

    Args:
        issues: Issues to be affected
        operation: Operation name (e.g., "close", "edit", "delete")
        changes: Optional dict of changes to display (for edit operations)
    """
    count = len(issues)
    # Properly conjugate the verb
    present_participle = {
        "close": "Closing",
        "edit": "Editing",
        "reopen": "Reopening",
        "delete": "Deleting",
    }.get(operation, f"{operation.capitalize()}ing")
    console.print(f"\n[bold]{present_participle} {count} issue(s):[/bold]")

    for line in format_issue_list(issues):
        console.print(line)

    if changes:
        console.print("\n[bold]Changes:[/bold]")
        for key, value in changes.items():
            console.print(f"  {key}: {value}")

    console.print()


def display_bulk_result(result: BulkOperationResult, operation: str) -> None:
    """Display result summary of bulk operation.

    Args:
        result: Operation result
        operation: Operation name for messaging
    """
    past_tense = {
        "close": "Closed",
        "reopen": "Reopened",
        "edit": "Edited",
        "delete": "Deleted",
    }.get(operation, f"{operation.capitalize()}ed")

    if result.success_count > 0:
        console.print(
            f"[green]✓[/green] {past_tense} {result.success_count} issue(s)"
        )

    if result.skipped_count > 0:
        console.print(
            f"[yellow]⚠[/yellow] Skipped {result.skipped_count} issue(s):"
        )
        for short_id, reason in result.skipped:
            console.print(f"  #{short_id}: {reason}")

    if result.failure_count > 0:
        console.print(
            f"[red]✗[/red] Failed {result.failure_count} issue(s):"
        )
        for short_id, error in result.failed:
            console.print(f"  #{short_id}: {error}")


def confirm_bulk_operation(
    issues: list[Issue],
    operation: str,
    force: bool,
    yes: bool,
    threshold: int = 5,
) -> bool:
    """Confirm bulk operation with user.

    Args:
        issues: Issues to operate on
        operation: Operation name
        force: --force flag value
        yes: --yes flag value (skip confirmation)
        threshold: Number of issues requiring --force for destructive ops

    Returns:
        True if operation should proceed

    Raises:
        click.Abort: If --force required but not provided
    """
    count = len(issues)

    # Require --force for many issues on destructive operations
    destructive_ops = ("close", "delete")
    if count > threshold and operation in destructive_ops:
        is_valid, error_msg = validate_bulk_threshold(count, force, operation, threshold)
        if not is_valid:
            console.print(f"[red]Error:[/red] {error_msg}")
            raise click.Abort()

    # Always require --force for delete
    if operation == "delete" and not force:
        console.print("[red]Error:[/red] Delete requires --force flag.")
        raise click.Abort()

    # Display preview
    display_bulk_preview(issues, operation)

    # Skip confirmation if --yes
    if yes:
        return True

    # Prompt for confirmation
    return click.confirm(f"Proceed with {operation} on {count} issue(s)?", default=False)


def check_no_issues_found(
    issues: list[Issue],
    not_found: list[str],
) -> None:
    """Check if any issues were found and display appropriate errors.

    Args:
        issues: List of resolved issues
        not_found: List of IDs that weren't found

    Raises:
        click.Abort: If no issues found or some IDs not found
    """
    if not_found:
        console.print("[red]Error:[/red] Issues not found:")
        for issue_id in not_found:
            console.print(f"  #{issue_id}")
        console.print("\n[dim]No changes were made.[/dim]")
        raise click.Abort()

    if not issues:
        console.print("[yellow]No issues found matching criteria.[/yellow]")
        raise click.Abort()
