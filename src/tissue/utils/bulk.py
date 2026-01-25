"""Bulk operation utilities for tissue issue tracker."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tissue.models.issue import Issue
from tissue.utils.hash import short_hash

if TYPE_CHECKING:
    from tissue.storage.issue import IssueStorage


def resolve_multiple_ids(
    issue_ids: tuple[str, ...],
    storage: IssueStorage,
) -> tuple[list[Issue], list[str]]:
    """Resolve multiple issue IDs to Issue objects.

    Args:
        issue_ids: Tuple of issue IDs (short or full hashes)
        storage: IssueStorage instance for loading issues

    Returns:
        Tuple of (resolved_issues, not_found_ids)
    """
    resolved: list[Issue] = []
    not_found: list[str] = []

    for issue_id in issue_ids:
        issue = storage.load(issue_id)
        if issue:
            resolved.append(issue)
        else:
            not_found.append(issue_id)

    return resolved, not_found


def validate_bulk_threshold(
    count: int,
    force: bool,
    operation: str,
    threshold: int = 5,
) -> tuple[bool, str | None]:
    """Validate that bulk operation threshold requirements are met.

    Args:
        count: Number of issues to operate on
        force: Whether --force flag was provided
        operation: Operation name (e.g., "close", "delete")
        threshold: Number of issues requiring --force

    Returns:
        Tuple of (is_valid, error_message)
    """
    if count > threshold and not force:
        return (
            False,
            f"This will affect {count} issues. Use --force for bulk {operation} "
            f"on more than {threshold} issues.",
        )
    return True, None


def format_issue_list(issues: list[Issue], max_display: int = 10) -> list[str]:
    """Format a list of issues for display.

    Args:
        issues: List of issues to format
        max_display: Maximum number of issues to show before truncating

    Returns:
        List of formatted issue strings
    """
    lines = []
    for _i, issue in enumerate(issues[:max_display]):
        status_indicator = "[open]" if issue.status == "open" else "[closed]"
        lines.append(f"  #{short_hash(issue.id)} {status_indicator} {issue.title}")

    if len(issues) > max_display:
        remaining = len(issues) - max_display
        lines.append(f"  ... and {remaining} more")

    return lines
