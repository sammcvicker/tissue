"""Label storage."""

from pathlib import Path

from tissue.models.label import Label
from tissue.storage.base import ListStorage
from tissue.utils.path import find_tissue_dir


class LabelStorage:
    """Storage manager for labels."""

    def __init__(self, tissue_dir: Path | None = None):
        """Initialize label storage.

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
        self.labels_file = tissue_dir / "labels.json"
        self.storage = ListStorage(self.labels_file, Label)

    def load_all(self) -> list[Label]:
        """Load all labels."""
        return self.storage.load()

    def save_all(self, labels: list[Label]) -> None:
        """Save all labels."""
        self.storage.save(labels)

    def get(self, name: str) -> Label | None:
        """Get a label by name."""
        labels = self.load_all()
        for label in labels:
            if label.name == name:
                return label
        return None

    def create(self, label: Label) -> None:
        """Create a new label."""
        labels = self.load_all()
        # Check for duplicate
        if any(existing.name == label.name for existing in labels):
            raise ValueError(f"Label '{label.name}' already exists")
        labels.append(label)
        self.save_all(labels)

    def update(self, name: str, updated_label: Label) -> bool:
        """Update an existing label.

        Returns:
            True if updated, False if not found
        """
        labels = self.load_all()
        for i, label in enumerate(labels):
            if label.name == name:
                labels[i] = updated_label
                self.save_all(labels)
                return True
        return False

    def delete(self, name: str) -> bool:
        """Delete a label.

        Returns:
            True if deleted, False if not found
        """
        labels = self.load_all()
        original_count = len(labels)
        labels = [lbl for lbl in labels if lbl.name != name]
        if len(labels) < original_count:
            self.save_all(labels)
            return True
        return False

    def exists(self, name: str) -> bool:
        """Check if a label exists."""
        return self.get(name) is not None
