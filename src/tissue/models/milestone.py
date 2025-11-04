"""Milestone data model."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class Milestone(BaseModel):
    """A milestone for grouping issues."""

    name: str = Field(..., min_length=1, description="Milestone identifier (unique)")
    title: str = Field(..., min_length=1, description="Display title")
    description: str = Field(default="", description="Milestone description")
    due_date: Optional[datetime] = Field(default=None, description="Target completion date")
    status: str = Field(default="open", pattern="^(open|closed)$", description="Milestone status")

    model_config = {
        "json_schema_extra": {
            "example": {
                "name": "v1.0",
                "title": "Version 1.0 Release",
                "description": "Initial stable release",
                "due_date": "2025-12-31T23:59:59Z",
                "status": "open",
            }
        }
    }

    def close(self) -> None:
        """Mark the milestone as closed."""
        self.status = "closed"

    def reopen(self) -> None:
        """Reopen a closed milestone."""
        self.status = "open"
