"""Issue template data model."""

from pydantic import BaseModel, Field


class Template(BaseModel):
    """An issue template for creating new issues."""

    name: str = Field(..., min_length=1, description="Template name (filename without extension)")
    labels: list[str] = Field(default_factory=list, description="Default labels")
    assignees: list[str] = Field(default_factory=list, description="Default assignees")
    milestone: str | None = Field(default=None, description="Default milestone")
    title_prefix: str = Field(default="", description="Prefix for issue title")
    body: str = Field(default="", description="Template body content (markdown)")

    model_config = {
        "json_schema_extra": {
            "example": {
                "name": "bug-report",
                "labels": ["bug"],
                "assignees": [],
                "milestone": None,
                "title_prefix": "[Bug] ",
                "body": "## Description\n\n## Steps to Reproduce\n\n## Expected Behavior\n",
            }
        }
    }
