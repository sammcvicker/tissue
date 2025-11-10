"""Hash generation utilities for content-based IDs."""

import hashlib
import json
from typing import Any


def generate_content_hash(data: dict[str, Any], exclude_fields: set[str] | None = None) -> str:
    """Generate a SHA256 hash from structured data.

    Args:
        data: Dictionary containing the data to hash
        exclude_fields: Set of field names to exclude from hashing

    Returns:
        Full SHA256 hash as hex string (64 characters)
    """
    if exclude_fields is None:
        exclude_fields = set()

    # Create a copy and remove excluded fields
    data_to_hash = {k: v for k, v in data.items() if k not in exclude_fields}

    # Convert to stable JSON representation
    # Sort keys for deterministic output
    json_str = json.dumps(data_to_hash, sort_keys=True, default=str)

    # Generate SHA256 hash
    return hashlib.sha256(json_str.encode("utf-8")).hexdigest()


def short_hash(full_hash: str, length: int = 8) -> str:
    """Get short version of a hash.

    Args:
        full_hash: Full hash string
        length: Number of characters to include (default: 8)

    Returns:
        Shortened hash
    """
    return full_hash[:length]


def find_by_short_hash(short: str, available_hashes: list[str]) -> str | None:
    """Find a full hash by its short version.

    Args:
        short: Short hash to search for
        available_hashes: List of full hashes to search

    Returns:
        Full hash if found, None if not found or ambiguous
    """
    matches = [h for h in available_hashes if h.startswith(short)]

    if len(matches) == 0:
        return None
    if len(matches) == 1:
        return matches[0]

    # Multiple matches - ambiguous
    return None
