"""Issue storage."""

from collections.abc import Callable
from pathlib import Path

from tissue.models.issue import Issue
from tissue.storage.base import JSONStorage
from tissue.utils.path import find_tissue_dir


def _filter_by_status(issues: list[Issue], status: str | None) -> list[Issue]:
    """Filter issues by status.

    Args:
        issues: List of issues to filter
        status: Status to filter by (None for all)

    Returns:
        Filtered list of issues
    """
    if status:
        return [i for i in issues if i.status == status]
    return issues


def _filter_by_labels(issues: list[Issue], labels: list[str] | None) -> list[Issue]:
    """Filter issues by labels (must have all specified labels).

    Args:
        issues: List of issues to filter
        labels: Labels to filter by (None for all)

    Returns:
        Filtered list of issues
    """
    if labels:
        return [i for i in issues if all(label in i.labels for label in labels)]
    return issues


def _filter_by_milestone(issues: list[Issue], milestone: str | None) -> list[Issue]:
    """Filter issues by milestone.

    Args:
        issues: List of issues to filter
        milestone: Milestone to filter by (None for all)

    Returns:
        Filtered list of issues
    """
    if milestone:
        return [i for i in issues if i.milestone == milestone]
    return issues


def _filter_by_assignee(issues: list[Issue], assignee: str | None) -> list[Issue]:
    """Filter issues by assignee.

    Args:
        issues: List of issues to filter
        assignee: Assignee to filter by (None for all)

    Returns:
        Filtered list of issues
    """
    if assignee:
        return [i for i in issues if assignee in i.assignees]
    return issues


class IssueStorage:
    """Storage manager for issues."""

    def __init__(self, tissue_dir: Path | None = None):
        """Initialize issue storage.

        Args:
            tissue_dir: Root tissue directory (if None, searches upwards from cwd)
        """
        if tissue_dir is None:
            tissue_dir = find_tissue_dir()
            if tissue_dir is None:
                raise FileNotFoundError(
                    "No .tissue directory found. Run 'tissue init' to initialize a repository."
                )
        self.tissue_dir = tissue_dir
        self.issues_dir = tissue_dir / "issues"

    def _get_issue_path(self, issue_id: int) -> Path:
        """Get the file path for an issue."""
        return self.issues_dir / f"{issue_id}.json"

    def exists(self, issue_id: int) -> bool:
        """Check if an issue exists."""
        return self._get_issue_path(issue_id).exists()

    def load(self, issue_id: int) -> Issue | None:
        """Load an issue by ID."""
        storage = JSONStorage(self._get_issue_path(issue_id), Issue)
        return storage.load()

    def save(self, issue: Issue) -> None:
        """Save an issue."""
        storage = JSONStorage(self._get_issue_path(issue.id), Issue)
        storage.save(issue)

    def delete(self, issue_id: int) -> bool:
        """Delete an issue.

        Returns:
            True if deleted, False if not found
        """
        issue_path = self._get_issue_path(issue_id)
        if issue_path.exists():
            issue_path.unlink()
            return True
        return False

    def list_all(self) -> list[Issue]:
        """Load all issues."""
        if not self.issues_dir.exists():
            return []

        issues = []
        for issue_file in self.issues_dir.glob("*.json"):
            try:
                issue_id = int(issue_file.stem)
                issue = self.load(issue_id)
                if issue:
                    issues.append(issue)
            except (ValueError, Exception):
                # Skip invalid files
                continue

        return issues

    def filter_issues(
        self,
        status: str | None = None,
        labels: list[str] | None = None,
        milestone: str | None = None,
        assignee: str | None = None,
    ) -> list[Issue]:
        """Filter issues by criteria.

        Args:
            status: Filter by status ('open', 'closed', or None for all)
            labels: Filter by labels (must have all)
            milestone: Filter by milestone
            assignee: Filter by assignee

        Returns:
            Filtered list of issues
        """
        issues = self.list_all()
        issues = _filter_by_status(issues, status)
        issues = _filter_by_labels(issues, labels)
        issues = _filter_by_milestone(issues, milestone)
        issues = _filter_by_assignee(issues, assignee)
        return issues

    def sort_issues(
        self, issues: list[Issue], sort_by: str = "id", reverse: bool = False
    ) -> list[Issue]:
        """Sort issues by a field.

        Args:
            issues: List of issues to sort
            sort_by: Field to sort by ('id', 'created', 'updated')
            reverse: Reverse sort order

        Returns:
            Sorted list of issues
        """
        key_map: dict[str, Callable[[Issue], int | str]] = {
            "id": lambda i: i.id,
            "created": lambda i: i.created_at.isoformat(),
            "updated": lambda i: i.updated_at.isoformat(),
        }

        if sort_by not in key_map:
            sort_by = "id"

        return sorted(issues, key=key_map[sort_by], reverse=reverse)
