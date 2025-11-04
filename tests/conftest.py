"""Pytest configuration and shared fixtures."""

import pytest


@pytest.fixture(autouse=True)
def reset_timezone():
    """Reset timezone for consistent test behavior."""
    import os

    os.environ["TZ"] = "UTC"
