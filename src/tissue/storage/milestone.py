"""Milestone storage."""

from pathlib import Path

from tissue.models.milestone import Milestone
from tissue.storage.base import ListStorage
from tissue.utils.path import find_tissue_dir


class MilestoneStorage:
    """Storage manager for milestones."""

    def __init__(self, tissue_dir: Path | None = None):
        """Initialize milestone storage.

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
        self.milestones_file = tissue_dir / "milestones.json"
        self.storage = ListStorage(self.milestones_file, Milestone)

    def load_all(self) -> list[Milestone]:
        """Load all milestones."""
        return self.storage.load()

    def save_all(self, milestones: list[Milestone]) -> None:
        """Save all milestones."""
        self.storage.save(milestones)

    def get(self, name: str) -> Milestone | None:
        """Get a milestone by name."""
        milestones = self.load_all()
        for milestone in milestones:
            if milestone.name == name:
                return milestone
        return None

    def create(self, milestone: Milestone) -> None:
        """Create a new milestone."""
        milestones = self.load_all()
        # Check for duplicate
        if any(m.name == milestone.name for m in milestones):
            raise ValueError(f"Milestone '{milestone.name}' already exists")
        milestones.append(milestone)
        self.save_all(milestones)

    def update(self, name: str, updated_milestone: Milestone) -> bool:
        """Update an existing milestone.

        Returns:
            True if updated, False if not found
        """
        milestones = self.load_all()
        for i, milestone in enumerate(milestones):
            if milestone.name == name:
                milestones[i] = updated_milestone
                self.save_all(milestones)
                return True
        return False

    def delete(self, name: str) -> bool:
        """Delete a milestone.

        Returns:
            True if deleted, False if not found
        """
        milestones = self.load_all()
        original_count = len(milestones)
        milestones = [m for m in milestones if m.name != name]
        if len(milestones) < original_count:
            self.save_all(milestones)
            return True
        return False

    def exists(self, name: str) -> bool:
        """Check if a milestone exists."""
        return self.get(name) is not None

    def filter_by_status(self, status: str | None = None) -> list[Milestone]:
        """Filter milestones by status.

        Args:
            status: Filter by status ('open', 'closed', or None for all)

        Returns:
            Filtered list of milestones
        """
        milestones = self.load_all()
        if status:
            milestones = [m for m in milestones if m.status == status]
        return milestones
