"""Configuration storage."""

from pathlib import Path
from typing import Any, cast

from tissue.models.config import Config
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
            config = Config(author="", tissue_dir=self.tissue_dir)
            self.save(config)
        return config

    def save(self, config: Config) -> None:
        """Save configuration."""
        self.storage.save(config)

    def get(self, key: str) -> str | int | Path:
        """Get a configuration value."""
        config = self.load()
        value: Any = getattr(config, key)
        return cast(str | int | Path, value)

    def set(self, key: str, value: str | int | Path) -> None:
        """Set a configuration value."""
        config = self.load()
        setattr(config, key, value)
        self.save(config)
