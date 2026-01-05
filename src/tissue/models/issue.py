"""Issue and Comment data models."""

from datetime import UTC, datetime

from pydantic import BaseModel, Field

from tissue.utils.hash import generate_content_hash


def utc_now() -> datetime:
    """Get current UTC time with timezone info."""
    return datetime.now(UTC)


class Comment(BaseModel):
    """A comment on an issue."""

    id: str = Field(..., description="Unique comment ID (content hash)")
    author: str = Field(..., description="Comment author")
    body: str = Field(..., description="Comment text (markdown)")
    created_at: datetime = Field(default_factory=utc_now, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=utc_now, description="Last update timestamp")

    model_config = {
        "json_schema_extra": {
            "example": {
                "id": "a1b2c3d4e5f6g7h8",
                "author": "user@example.com",
                "body": "This is a comment",
                "created_at": "2025-01-01T00:00:00Z",
                "updated_at": "2025-01-01T00:00:00Z",
            }
        }
    }

    @staticmethod
    def generate_id(author: str, body: str) -> str:
        """Generate a content-based hash ID for a comment.

        Args:
            author: Comment author
            body: Comment body text

        Returns:
            SHA256 hash of the comment content
        """
        # Use author, body, and current timestamp to ensure uniqueness
        data = {"author": author, "body": body, "created_at": utc_now().isoformat()}
        return generate_content_hash(data, exclude_fields={"id"})


class Issue(BaseModel):
    """An issue in the tracking system."""

    id: str = Field(..., description="Unique issue ID (content hash)")
    title: str = Field(..., min_length=1, description="Issue title")
    body: str = Field(default="", description="Issue description (markdown)")
    status: str = Field(default="open", pattern="^(open|closed)$", description="Issue status")
    author: str = Field(..., description="Issue creator")
    assignees: list[str] = Field(default_factory=list, description="Assigned users")
    labels: list[str] = Field(default_factory=list, description="Label names")
    milestone: str | None = Field(default=None, description="Milestone name")
    blocked_by: list[str] = Field(default_factory=list, description="Issues blocking this one")
    blocks: list[str] = Field(default_factory=list, description="Issues blocked by this one")
    created_at: datetime = Field(default_factory=utc_now, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=utc_now, description="Last update timestamp")
    closed_at: datetime | None = Field(default=None, description="Close timestamp")
    comments: list[Comment] = Field(default_factory=list, description="Issue comments")

    model_config = {
        "json_schema_extra": {
            "example": {
                "id": "a1b2c3d4e5f6g7h8",
                "title": "Fix authentication bug",
                "body": "Users are unable to log in when...",
                "status": "open",
                "author": "user@example.com",
                "assignees": ["dev@example.com"],
                "labels": ["bug", "priority:high"],
                "milestone": "v1.0",
                "blocked_by": [],
                "blocks": [],
                "created_at": "2025-01-01T00:00:00Z",
                "updated_at": "2025-01-01T00:00:00Z",
                "closed_at": None,
                "comments": [],
            }
        }
    }

    def close(self) -> None:
        """Mark the issue as closed."""
        self.status = "closed"
        self.closed_at = utc_now()
        self.updated_at = utc_now()

    def reopen(self) -> None:
        """Reopen a closed issue."""
        self.status = "open"
        self.closed_at = None
        self.updated_at = utc_now()

    def add_comment(self, comment: Comment) -> None:
        """Add a comment to the issue."""
        self.comments.append(comment)
        self.updated_at = utc_now()

    def add_label(self, label: str) -> None:
        """Add a label to the issue."""
        if label not in self.labels:
            self.labels.append(label)
            self.updated_at = utc_now()

    def remove_label(self, label: str) -> None:
        """Remove a label from the issue."""
        if label in self.labels:
            self.labels.remove(label)
            self.updated_at = utc_now()

    def add_assignee(self, assignee: str) -> None:
        """Add an assignee to the issue."""
        if assignee not in self.assignees:
            self.assignees.append(assignee)
            self.updated_at = utc_now()

    def remove_assignee(self, assignee: str) -> None:
        """Remove an assignee from the issue."""
        if assignee in self.assignees:
            self.assignees.remove(assignee)
            self.updated_at = utc_now()

    def add_blocked_by(self, issue_id: str) -> None:
        """Add a blocking dependency (this issue is blocked by issue_id)."""
        if issue_id not in self.blocked_by:
            self.blocked_by.append(issue_id)
            self.updated_at = utc_now()

    def remove_blocked_by(self, issue_id: str) -> None:
        """Remove a blocking dependency."""
        if issue_id in self.blocked_by:
            self.blocked_by.remove(issue_id)
            self.updated_at = utc_now()

    def add_blocks(self, issue_id: str) -> None:
        """Add an issue that this one blocks."""
        if issue_id not in self.blocks:
            self.blocks.append(issue_id)
            self.updated_at = utc_now()

    def remove_blocks(self, issue_id: str) -> None:
        """Remove an issue that this one blocks."""
        if issue_id in self.blocks:
            self.blocks.remove(issue_id)
            self.updated_at = utc_now()

    @property
    def is_blocked(self) -> bool:
        """Check if this issue has any open blockers."""
        return len(self.blocked_by) > 0

    @staticmethod
    def generate_id(title: str, author: str, body: str = "") -> str:
        """Generate a content-based hash ID for an issue.

        Args:
            title: Issue title
            author: Issue author
            body: Issue body text

        Returns:
            SHA256 hash of the issue content
        """
        # Use title, author, body, and current timestamp to ensure uniqueness
        data = {
            "title": title,
            "author": author,
            "body": body,
            "created_at": utc_now().isoformat(),
        }
        return generate_content_hash(data, exclude_fields={"id"})
