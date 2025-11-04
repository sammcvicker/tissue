"""Path utilities for finding tissue directories."""

from pathlib import Path


def find_tissue_dir(start_path: Path | None = None) -> Path | None:
    """Find .tissue directory by searching upwards from start_path.

    Args:
        start_path: Directory to start searching from (defaults to current working directory)

    Returns:
        Path to .tissue directory if found, None otherwise
    """
    if start_path is None:
        start_path = Path.cwd()

    current = start_path.resolve()

    # Search upwards through parent directories
    while True:
        tissue_dir = current / ".tissue"
        if tissue_dir.is_dir():
            return tissue_dir

        # Stop at filesystem root
        if current.parent == current:
            return None

        current = current.parent
