"""Base storage interface."""

import json
import os
import tempfile
from pathlib import Path
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


class StorageError(Exception):
    """Base exception for storage errors."""

    def __init__(self, message: str, file_path: Path, suggestions: list[str] | None = None):
        """Initialize storage error.

        Args:
            message: Error message describing what went wrong
            file_path: Path to the problematic file
            suggestions: Optional list of recovery suggestions
        """
        self.file_path = file_path
        self.suggestions = suggestions or []

        # Build full error message
        full_message = f"{message}: {file_path}"
        if self.suggestions:
            full_message += "\n\nSuggestions:"
            for i, suggestion in enumerate(self.suggestions, 1):
                full_message += f"\n  {i}. {suggestion}"

        super().__init__(full_message)


class CorruptedFileError(StorageError):
    """Exception raised when a JSON file is corrupted or invalid."""
    pass


class ValidationFailedError(StorageError):
    """Exception raised when data validation fails."""
    pass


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
        """Read raw JSON data from file.

        Returns:
            Parsed JSON data or None if file doesn't exist

        Raises:
            CorruptedFileError: If JSON is invalid or file is corrupted
            PermissionError: If file cannot be read due to permissions
        """
        if not self.exists():
            return None

        try:
            with open(self.file_path, "r") as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            raise CorruptedFileError(
                f"Invalid JSON syntax at line {e.lineno}, column {e.colno}",
                self.file_path,
                suggestions=[
                    f"Restore from git: git checkout {self.file_path}",
                    f"Delete corrupted file: rm {self.file_path}",
                    f"Manual repair: edit {self.file_path}",
                ]
            ) from e
        except PermissionError as e:
            raise CorruptedFileError(
                "Permission denied when reading file",
                self.file_path,
                suggestions=[
                    f"Check file permissions: ls -l {self.file_path}",
                    f"Fix permissions: chmod 644 {self.file_path}",
                ]
            ) from e
        except OSError as e:
            raise CorruptedFileError(
                f"Error reading file: {e}",
                self.file_path,
                suggestions=[
                    f"Check if file exists: ls -l {self.file_path}",
                    f"Check disk space: df -h",
                ]
            ) from e

    def write_raw(self, data: Any) -> None:
        """Write raw data to JSON file atomically."""
        atomic_write_json(self.file_path, data)

    def load(self) -> T | None:
        """Load and validate data from file.

        Returns:
            Validated model instance or None if file doesn't exist

        Raises:
            CorruptedFileError: If JSON is invalid or file is corrupted
            ValidationFailedError: If data doesn't match expected schema
        """
        data = self.read_raw()
        if data is None:
            return None

        try:
            return self.model_class.model_validate(data)
        except ValidationError as e:
            # Extract first error for clearer message
            first_error = e.errors()[0]
            field = ".".join(str(x) for x in first_error["loc"])
            error_msg = first_error["msg"]

            raise ValidationFailedError(
                f"Invalid data in field '{field}': {error_msg}",
                self.file_path,
                suggestions=[
                    f"Restore from git: git checkout {self.file_path}",
                    f"View file contents: cat {self.file_path}",
                    f"Delete corrupted file: rm {self.file_path}",
                ]
            ) from e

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
        """Load list of objects from file.

        Returns:
            List of validated model instances (empty list if file doesn't exist)

        Raises:
            CorruptedFileError: If JSON is invalid or file is corrupted
            ValidationFailedError: If data doesn't match expected schema
        """
        if not self.exists():
            return []

        try:
            with open(self.file_path, "r") as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            raise CorruptedFileError(
                f"Invalid JSON syntax at line {e.lineno}, column {e.colno}",
                self.file_path,
                suggestions=[
                    f"Restore from git: git checkout {self.file_path}",
                    f"Delete corrupted file: rm {self.file_path}",
                    f"Manual repair: edit {self.file_path}",
                ]
            ) from e
        except PermissionError as e:
            raise CorruptedFileError(
                "Permission denied when reading file",
                self.file_path,
                suggestions=[
                    f"Check file permissions: ls -l {self.file_path}",
                    f"Fix permissions: chmod 644 {self.file_path}",
                ]
            ) from e
        except OSError as e:
            raise CorruptedFileError(
                f"Error reading file: {e}",
                self.file_path,
                suggestions=[
                    f"Check if file exists: ls -l {self.file_path}",
                    f"Check disk space: df -h",
                ]
            ) from e

        try:
            return [self.model_class.model_validate(item) for item in data]
        except ValidationError as e:
            # Extract first error for clearer message
            first_error = e.errors()[0]
            field = ".".join(str(x) for x in first_error["loc"])
            error_msg = first_error["msg"]

            raise ValidationFailedError(
                f"Invalid data in field '{field}': {error_msg}",
                self.file_path,
                suggestions=[
                    f"Restore from git: git checkout {self.file_path}",
                    f"View file contents: cat {self.file_path}",
                    f"Delete corrupted file: rm {self.file_path}",
                ]
            ) from e

    def save(self, objects: list[T]) -> None:
        """Save list of objects to file atomically."""
        data = [obj.model_dump(mode="json") for obj in objects]
        atomic_write_json(self.file_path, data)
