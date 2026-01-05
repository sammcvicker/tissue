"""Configuration storage."""

from pathlib import Path
from typing import Any

from tissue.models.config import Config, DateFormat, DisplaySettings
from tissue.storage.base import JSONStorage
from tissue.utils.path import find_tissue_dir


class ConfigStorage:
    """Storage manager for configuration."""

    def __init__(self, tissue_dir: Path | None = None):
        """Initialize config storage.

        Args:
            tissue_dir: Root tissue directory (if None, searches upwards from cwd)
        """
        if tissue_dir is None:
            tissue_dir = find_tissue_dir()
            if tissue_dir is None:
                raise FileNotFoundError(
                    "No .tissue directory found. Run 'tissue init' to initialize a repository."
                )
        self.tissue_dir = tissue_dir
        self.config_file = tissue_dir / "config.json"
        self.storage = JSONStorage(self.config_file, Config)

    def exists(self) -> bool:
        """Check if config exists."""
        return self.storage.exists()

    def load(self) -> Config:
        """Load configuration, creating default if not exists."""
        config = self.storage.load()
        if config is None:
            # Create default config
            config = Config(tissue_dir=self.tissue_dir)
            self.save(config)
        return config

    def save(self, config: Config) -> None:
        """Save configuration."""
        self.storage.save(config)

    def get(self, key: str) -> Any:
        """Get a configuration value.

        Supports nested keys with dot notation (e.g., 'display.date_format').

        Args:
            key: Configuration key, optionally with dot notation

        Returns:
            The configuration value

        Raises:
            AttributeError: If key doesn't exist
        """
        config = self.load()
        parts = key.split(".")

        value: Any = config
        for part in parts:
            value = getattr(value, part)

        # Convert enums to their string value for display
        if hasattr(value, "value"):
            return value.value
        return value

    def set(self, key: str, value: str) -> None:
        """Set a configuration value.

        Supports nested keys with dot notation (e.g., 'display.date_format').

        Args:
            key: Configuration key, optionally with dot notation
            value: Value to set (as string, will be converted appropriately)

        Raises:
            AttributeError: If key doesn't exist
            ValueError: If value is invalid for the field type
        """
        config = self.load()
        parts = key.split(".")

        if len(parts) == 1:
            # Top-level key
            self._set_field(config, key, value)
        else:
            # Nested key (e.g., display.date_format)
            obj: Any = config
            for part in parts[:-1]:
                obj = getattr(obj, part)
            self._set_field(obj, parts[-1], value)

        self.save(config)

    def _set_field(self, obj: Any, field: str, value: str) -> None:
        """Set a field on an object, converting value to appropriate type.

        Args:
            obj: Object to set field on
            field: Field name
            value: String value to convert and set
        """
        # Get the current value to determine type
        current = getattr(obj, field)

        # Convert value based on current type
        if isinstance(current, bool):
            converted: Any = value.lower() in ("true", "1", "yes", "on")
        elif isinstance(current, int):
            converted = int(value)
        elif isinstance(current, DateFormat):
            converted = DateFormat(value)
        elif isinstance(current, Path):
            converted = Path(value)
        else:
            converted = value

        setattr(obj, field, converted)

    def get_all_keys(self) -> list[str]:
        """Get list of all configurable keys.

        Returns:
            List of all configuration keys including nested ones
        """
        keys = ["author", "tissue_dir"]
        # Add display settings keys
        for field in DisplaySettings.model_fields:
            keys.append(f"display.{field}")
        return keys
