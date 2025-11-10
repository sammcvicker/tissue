"""Configuration data model."""

from pathlib import Path

from pydantic import BaseModel, Field


class Config(BaseModel):
    """Tissue configuration."""

    author: str = Field(..., description="Default author for issues/comments")
    tissue_dir: Path = Field(default=Path(".tissue"), description="Storage directory")

    model_config = {
        "json_schema_extra": {
            "example": {
                "author": "user@example.com",
                "tissue_dir": ".tissue",
            }
        }
    }
