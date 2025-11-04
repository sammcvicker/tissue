"""Base storage interface."""

import json
from pathlib import Path
from typing import Any, Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class JSONStorage(Generic[T]):
    """Base class for JSON file storage."""

    def __init__(self, file_path: Path, model_class: type[T]):
        """Initialize storage with file path and model class.

        Args:
            file_path: Path to the JSON file
            model_class: Pydantic model class for validation
        """
        self.file_path = file_path
        self.model_class = model_class

    def exists(self) -> bool:
        """Check if the storage file exists."""
        return self.file_path.exists()

    def ensure_parent(self) -> None:
        """Ensure the parent directory exists."""
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

    def read_raw(self) -> Any:
        """Read raw JSON data from file."""
        if not self.exists():
            return None
        with open(self.file_path, "r") as f:
            return json.load(f)

    def write_raw(self, data: Any) -> None:
        """Write raw data to JSON file."""
        self.ensure_parent()
        with open(self.file_path, "w") as f:
            json.dump(data, f, indent=2, default=str)

    def load(self) -> T | None:
        """Load and validate data from file."""
        data = self.read_raw()
        if data is None:
            return None
        return self.model_class.model_validate(data)

    def save(self, obj: T) -> None:
        """Save validated data to file."""
        self.write_raw(obj.model_dump(mode="json"))


class ListStorage(Generic[T]):
    """Storage for lists of objects."""

    def __init__(self, file_path: Path, model_class: type[T]):
        """Initialize list storage.

        Args:
            file_path: Path to the JSON file
            model_class: Pydantic model class for validation
        """
        self.file_path = file_path
        self.model_class = model_class

    def exists(self) -> bool:
        """Check if the storage file exists."""
        return self.file_path.exists()

    def ensure_parent(self) -> None:
        """Ensure the parent directory exists."""
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> list[T]:
        """Load list of objects from file."""
        if not self.exists():
            return []
        with open(self.file_path, "r") as f:
            data = json.load(f)
        return [self.model_class.model_validate(item) for item in data]

    def save(self, objects: list[T]) -> None:
        """Save list of objects to file."""
        self.ensure_parent()
        with open(self.file_path, "w") as f:
            data = [obj.model_dump(mode="json") for obj in objects]
            json.dump(data, f, indent=2, default=str)
