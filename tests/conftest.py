"""Pytest configuration and shared fixtures."""

import os
import tempfile
from contextlib import contextmanager
from pathlib import Path

import pytest
from click.testing import CliRunner

from tissue.cli.main import cli


@pytest.fixture(autouse=True)
def reset_timezone():
    """Reset timezone for consistent test behavior."""
    os.environ["TZ"] = "UTC"


@pytest.fixture
def cli_runner():
    """Create a Click CLI runner for testing."""
    return CliRunner()


@pytest.fixture
def temp_tissue_dir():
    """Create a temporary tissue directory for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@contextmanager
def in_directory(path):
    """Context manager to temporarily change directory."""
    old_cwd = os.getcwd()
    try:
        os.chdir(path)
        yield
    finally:
        os.chdir(old_cwd)


@pytest.fixture
def initialized_tissue_dir(cli_runner):
    """Create and initialize a temporary tissue directory.

    Returns a tuple of (tissue_path, root_path) where commands should be run from root_path.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        root_path = Path(tmpdir)
        tissue_path = root_path / ".tissue"

        with in_directory(root_path):
            # Initialize tissue
            result = cli_runner.invoke(
                cli,
                ["init", "--author", "test@example.com", "--tissue-dir", ".tissue"],
            )
            assert result.exit_code == 0, f"Init failed: {result.output}"

        yield tissue_path, root_path
