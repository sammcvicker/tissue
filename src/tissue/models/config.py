"""Configuration data model."""

from pathlib import Path

from pydantic import BaseModel, Field


class Config(BaseModel):
    """Tissue configuration."""

    author: str = Field(..., description="Default author for issues/comments")
    tissue_dir: Path = Field(default=Path(".tissue"), description="Storage directory")
    next_issue_id: int = Field(default=1, ge=1, description="Counter for issue IDs")
    next_comment_id: int = Field(default=1, ge=1, description="Counter for comment IDs")

    model_config = {
        "json_schema_extra": {
            "example": {
                "author": "user@example.com",
                "tissue_dir": ".tissue",
                "next_issue_id": 1,
                "next_comment_id": 1,
            }
        }
    }

    def get_next_issue_id(self) -> int:
        """Get and increment the next issue ID."""
        issue_id = self.next_issue_id
        self.next_issue_id += 1
        return issue_id

    def get_next_comment_id(self) -> int:
        """Get and increment the next comment ID."""
        comment_id = self.next_comment_id
        self.next_comment_id += 1
        return comment_id
