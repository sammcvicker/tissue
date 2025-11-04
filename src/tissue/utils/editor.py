"""Editor integration utilities."""

import os
import subprocess
import tempfile
from pathlib import Path


def open_editor(initial_content: str = "", extension: str = ".md") -> str | None:
    """Open the user's editor to get multi-line input.

    Args:
        initial_content: Initial content to populate the editor
        extension: File extension for syntax highlighting

    Returns:
        The edited content, or None if cancelled/empty
    """
    editor = os.environ.get("EDITOR", "vi")

    # Create temporary file
    with tempfile.NamedTemporaryFile(mode="w+", suffix=extension, delete=False) as tf:
        tf.write(initial_content)
        tf.flush()
        temp_path = Path(tf.name)

    try:
        # Open editor
        subprocess.run([editor, str(temp_path)], check=True)

        # Read result
        content = temp_path.read_text().strip()
        return content if content else None
    except subprocess.CalledProcessError:
        return None
    finally:
        # Clean up
        temp_path.unlink(missing_ok=True)
