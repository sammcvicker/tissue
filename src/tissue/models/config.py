"""Configuration data model."""

from enum import Enum
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


class DateFormat(str, Enum):
    """Date format options for display."""

    RELATIVE = "relative"  # "2 days ago"
    ABSOLUTE = "absolute"  # "2025-01-02 14:30"
    ISO = "iso"  # "2025-01-02T14:30:00Z"


class DisplaySettings(BaseModel):
    """Display preferences for tissue output."""

    date_format: DateFormat = Field(
        default=DateFormat.RELATIVE,
        description="Date format: relative, absolute, or iso",
    )
    color_output: bool = Field(
        default=True,
        description="Enable colored output (respects NO_COLOR env var)",
    )
    max_title_length: int = Field(
        default=50,
        ge=20,
        le=200,
        description="Maximum title length in list views",
    )
    table_style: Literal["rounded", "square", "minimal", "simple"] = Field(
        default="rounded",
        description="Table border style",
    )


class Config(BaseModel):
    """Tissue configuration."""

    author: str = Field(default="", description="Default author for issues/comments")
    tissue_dir: Path = Field(default=Path(".tissue"), description="Storage directory")
    display: DisplaySettings = Field(
        default_factory=DisplaySettings,
        description="Display preferences",
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "author": "user@example.com",
                "tissue_dir": ".tissue",
                "display": {
                    "date_format": "relative",
                    "color_output": True,
                    "max_title_length": 50,
                    "table_style": "rounded",
                },
            }
        }
    }
