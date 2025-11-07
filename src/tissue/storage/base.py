"""Base storage interface."""

import json
import os
import tempfile
from pathlib import Path
from typing import Any, Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


def atomic_write_json(file_path: Path, data: Any) -> None:
    """Write data to JSON file atomically using write-then-rename pattern.

    This prevents corruption if write is interrupted (crash, ctrl+c, disk full).
    Uses a temporary file with fsync to ensure data is written to disk before
    atomic rename.

    Args:
        file_path: Target file path
        data: Data to write (will be JSON serialized)

    Raises:
        OSError: If write or rename fails
    """
    # Ensure parent directory exists
    file_path.parent.mkdir(parents=True, exist_ok=True)

    # Create temp file in same directory for atomic rename
    # (rename across filesystems may not be atomic)
    fd, temp_path = tempfile.mkstemp(
        dir=file_path.parent,
        prefix=f".{file_path.name}.",
        suffix=".tmp"
    )

    try:
        # Write to temp file
        with os.fdopen(fd, 'w') as f:
            json.dump(data, f, indent=2, default=str)
            f.flush()
            # Ensure data is written to disk
            os.fsync(f.fileno())

        # Atomic rename (POSIX guarantees atomicity)
        # On Windows, this may fail if target exists, so we handle that
        temp_path_obj = Path(temp_path)
        try:
            temp_path_obj.replace(file_path)
        except OSError:
            # On some systems, replace may fail - try removing first
            if file_path.exists():
                file_path.unlink()
            temp_path_obj.replace(file_path)

    except Exception:
        # Clean up temp file on error
        try:
            Path(temp_path).unlink()
        except OSError:
            pass
        raise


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
        """Write raw data to JSON file atomically."""
        atomic_write_json(self.file_path, data)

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
        """Save list of objects to file atomically."""
        data = [obj.model_dump(mode="json") for obj in objects]
        atomic_write_json(self.file_path, data)
