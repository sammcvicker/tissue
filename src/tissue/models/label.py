"""Label data model."""

from pydantic import BaseModel, Field


class Label(BaseModel):
    """A label for categorizing issues."""

    name: str = Field(..., min_length=1, description="Label identifier (unique)")
    description: str = Field(default="", description="Label description")
    color: str = Field(..., pattern="^#[0-9A-Fa-f]{6}$", description="Hex color code")

    model_config = {
        "json_schema_extra": {
            "example": {"name": "bug", "description": "Something isn't working", "color": "#d73a4a"}
        }
    }
