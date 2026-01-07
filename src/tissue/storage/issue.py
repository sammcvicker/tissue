"""Issue storage."""

from collections.abc import Callable
from pathlib import Path

from tissue.models.issue import Issue
from tissue.storage.base import JSONStorage
from tissue.utils.hash import find_by_short_hash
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


def _filter_by_blocked(issues: list[Issue], blocked: bool | None) -> list[Issue]:
    """Filter issues by blocked status.

    Args:
        issues: List of issues to filter
        blocked: True for blocked issues, False for unblocked, None for all

    Returns:
        Filtered list of issues
    """
    if blocked is None:
        return issues
    if blocked:
        return [i for i in issues if i.is_blocked]
    return [i for i in issues if not i.is_blocked]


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

    def _get_issue_path(self, issue_id: str) -> Path:
        """Get the file path for an issue."""
        return self.issues_dir / f"{issue_id}.json"

    def _resolve_issue_id(self, issue_id: str) -> str | None:
        """Resolve a short or full issue ID to a full ID.

        Args:
            issue_id: Short or full issue ID

        Returns:
            Full issue ID if found, None otherwise
        """
        # If it's already a full hash (64 chars), return it
        if len(issue_id) == 64 and self._get_issue_path(issue_id).exists():
            return issue_id

        # Try to find by short hash
        all_issue_files = list(self.issues_dir.glob("*.json"))
        available_hashes = [f.stem for f in all_issue_files]
        return find_by_short_hash(issue_id, available_hashes)

    def exists(self, issue_id: str) -> bool:
        """Check if an issue exists.

        Args:
            issue_id: Short or full issue ID

        Returns:
            True if issue exists, False otherwise
        """
        resolved_id = self._resolve_issue_id(issue_id)
        if resolved_id is None:
            return False
        return self._get_issue_path(resolved_id).exists()

    def load(self, issue_id: str) -> Issue | None:
        """Load an issue by ID (short or full hash).

        Args:
            issue_id: Short or full issue ID

        Returns:
            Issue object if found, None otherwise
        """
        resolved_id = self._resolve_issue_id(issue_id)
        if resolved_id is None:
            return None
        storage = JSONStorage(self._get_issue_path(resolved_id), Issue)
        return storage.load()

    def save(self, issue: Issue) -> None:
        """Save an issue."""
        storage = JSONStorage(self._get_issue_path(issue.id), Issue)
        storage.save(issue)

    def delete(self, issue_id: str) -> bool:
        """Delete an issue.

        Args:
            issue_id: Short or full issue ID

        Returns:
            True if deleted, False if not found
        """
        resolved_id = self._resolve_issue_id(issue_id)
        if resolved_id is None:
            return False

        issue_path = self._get_issue_path(resolved_id)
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
                issue_id = issue_file.stem
                issue = self.load(issue_id)
                if issue:
                    issues.append(issue)
            except Exception:
                # Skip invalid files
                continue

        return issues

    def filter_issues(
        self,
        status: str | None = None,
        labels: list[str] | None = None,
        milestone: str | None = None,
        assignee: str | None = None,
        blocked: bool | None = None,
    ) -> list[Issue]:
        """Filter issues by criteria.

        Args:
            status: Filter by status ('open', 'closed', or None for all)
            labels: Filter by labels (must have all)
            milestone: Filter by milestone
            assignee: Filter by assignee
            blocked: Filter by blocked status (True/False/None)

        Returns:
            Filtered list of issues
        """
        issues = self.list_all()
        issues = _filter_by_status(issues, status)
        issues = _filter_by_labels(issues, labels)
        issues = _filter_by_milestone(issues, milestone)
        issues = _filter_by_assignee(issues, assignee)
        issues = _filter_by_blocked(issues, blocked)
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

    def would_create_cycle(
        self, from_issue_id: str, to_issue_id: str
    ) -> bool:
        """Check if adding a dependency would create a circular dependency.

        Checks if adding from_issue_id as blocked_by to_issue_id would create a cycle.
        A cycle exists if to_issue_id is already (directly or transitively) blocked by from_issue_id.

        Args:
            from_issue_id: The issue that would become a blocker
            to_issue_id: The issue that would become blocked

        Returns:
            True if adding this dependency would create a cycle
        """
        # Resolve IDs first
        resolved_from = self._resolve_issue_id(from_issue_id)
        resolved_to = self._resolve_issue_id(to_issue_id)

        if not resolved_from or not resolved_to:
            return False

        # Self-reference is a cycle
        if resolved_from == resolved_to:
            return True

        # BFS to find if to_issue_id transitively blocks from_issue_id
        visited: set[str] = set()
        to_visit = [resolved_to]

        while to_visit:
            current_id = to_visit.pop(0)
            if current_id in visited:
                continue
            visited.add(current_id)

            current_issue = self.load(current_id)
            if not current_issue:
                continue

            # Check if current issue blocks the "from" issue (which would create a cycle)
            for blocked_id in current_issue.blocks:
                resolved_blocked = self._resolve_issue_id(blocked_id)
                if resolved_blocked == resolved_from:
                    return True
                if resolved_blocked and resolved_blocked not in visited:
                    to_visit.append(resolved_blocked)

        return False

    def add_dependency(
        self, blocked_issue_id: str, blocker_issue_id: str
    ) -> tuple[bool, str]:
        """Add a dependency relationship between two issues.

        Creates a bidirectional relationship:
        - blocked_issue.blocked_by will include blocker_issue_id
        - blocker_issue.blocks will include blocked_issue_id

        Args:
            blocked_issue_id: Issue that is blocked
            blocker_issue_id: Issue that is doing the blocking

        Returns:
            Tuple of (success, message)
        """
        # Resolve IDs
        resolved_blocked = self._resolve_issue_id(blocked_issue_id)
        resolved_blocker = self._resolve_issue_id(blocker_issue_id)

        if not resolved_blocked:
            return False, f"Issue '{blocked_issue_id}' not found"
        if not resolved_blocker:
            return False, f"Issue '{blocker_issue_id}' not found"

        # Check for cycles
        if self.would_create_cycle(resolved_blocker, resolved_blocked):
            return False, "Cannot add dependency: would create circular dependency"

        # Load both issues
        blocked_issue = self.load(resolved_blocked)
        blocker_issue = self.load(resolved_blocker)

        if not blocked_issue or not blocker_issue:
            return False, "Failed to load issues"

        # Add the dependency relationships
        blocked_issue.add_blocked_by(resolved_blocker)
        blocker_issue.add_blocks(resolved_blocked)

        # Save both issues
        self.save(blocked_issue)
        self.save(blocker_issue)

        return True, "Dependency added"

    def remove_dependency(
        self, blocked_issue_id: str, blocker_issue_id: str
    ) -> tuple[bool, str]:
        """Remove a dependency relationship between two issues.

        Removes the bidirectional relationship:
        - blocked_issue.blocked_by will no longer include blocker_issue_id
        - blocker_issue.blocks will no longer include blocked_issue_id

        Args:
            blocked_issue_id: Issue that was blocked
            blocker_issue_id: Issue that was doing the blocking

        Returns:
            Tuple of (success, message)
        """
        # Resolve IDs
        resolved_blocked = self._resolve_issue_id(blocked_issue_id)
        resolved_blocker = self._resolve_issue_id(blocker_issue_id)

        if not resolved_blocked:
            return False, f"Issue '{blocked_issue_id}' not found"
        if not resolved_blocker:
            return False, f"Issue '{blocker_issue_id}' not found"

        # Load both issues
        blocked_issue = self.load(resolved_blocked)
        blocker_issue = self.load(resolved_blocker)

        if not blocked_issue or not blocker_issue:
            return False, "Failed to load issues"

        # Remove the dependency relationships
        blocked_issue.remove_blocked_by(resolved_blocker)
        blocker_issue.remove_blocks(resolved_blocked)

        # Save both issues
        self.save(blocked_issue)
        self.save(blocker_issue)

        return True, "Dependency removed"

    def get_blocking_issues(self, issue_id: str) -> list[Issue]:
        """Get all issues that are blocking a given issue.

        Args:
            issue_id: Issue to check blockers for

        Returns:
            List of issues that block the given issue
        """
        issue = self.load(issue_id)
        if not issue:
            return []

        blockers = []
        for blocker_id in issue.blocked_by:
            blocker = self.load(blocker_id)
            if blocker:
                blockers.append(blocker)
        return blockers

    def get_blocked_issues(self, issue_id: str) -> list[Issue]:
        """Get all issues that are blocked by a given issue.

        Args:
            issue_id: Issue to check what it blocks

        Returns:
            List of issues blocked by the given issue
        """
        issue = self.load(issue_id)
        if not issue:
            return []

        blocked = []
        for blocked_id in issue.blocks:
            blocked_issue = self.load(blocked_id)
            if blocked_issue:
                blocked.append(blocked_issue)
        return blocked

    def get_open_blockers(self, issue_id: str) -> list[Issue]:
        """Get open issues that are blocking a given issue.

        Args:
            issue_id: Issue to check blockers for

        Returns:
            List of open issues that block the given issue
        """
        return [i for i in self.get_blocking_issues(issue_id) if i.status == "open"]

    def get_open_blocked(self, issue_id: str) -> list[Issue]:
        """Get open issues that are blocked by a given issue.

        Args:
            issue_id: Issue to check what it blocks

        Returns:
            List of open issues blocked by the given issue
        """
        return [i for i in self.get_blocked_issues(issue_id) if i.status == "open"]

    def load_multiple(self, issue_ids: list[str]) -> tuple[list[Issue], list[str]]:
        """Load multiple issues by ID.

        Args:
            issue_ids: List of issue IDs (short or full hashes)

        Returns:
            Tuple of (loaded_issues, not_found_ids)
        """
        loaded: list[Issue] = []
        not_found: list[str] = []

        for issue_id in issue_ids:
            issue = self.load(issue_id)
            if issue:
                loaded.append(issue)
            else:
                not_found.append(issue_id)

        return loaded, not_found

    def save_multiple(self, issues: list[Issue]) -> None:
        """Save multiple issues.

        Args:
            issues: List of issues to save
        """
        for issue in issues:
            self.save(issue)

    def delete_multiple(self, issue_ids: list[str]) -> tuple[list[str], list[str]]:
        """Delete multiple issues.

        Args:
            issue_ids: List of issue IDs to delete

        Returns:
            Tuple of (deleted_ids, not_found_ids)
        """
        deleted: list[str] = []
        not_found: list[str] = []

        for issue_id in issue_ids:
            if self.delete(issue_id):
                deleted.append(issue_id)
            else:
                not_found.append(issue_id)

        return deleted, not_found
