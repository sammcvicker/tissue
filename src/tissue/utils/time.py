"""Time and date utilities."""

from datetime import UTC, datetime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from tissue.models.config import DateFormat


def relative_time(dt: datetime) -> str:
    """Format a datetime as relative time (e.g., '2 hours ago').

    Args:
        dt: Datetime to format

    Returns:
        Human-readable relative time string
    """
    now = datetime.now(UTC)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)

    diff = now - dt
    seconds = diff.total_seconds()

    if seconds < 60:
        return "just now"
    elif seconds < 3600:
        minutes = int(seconds / 60)
        return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
    elif seconds < 86400:
        hours = int(seconds / 3600)
        return f"{hours} hour{'s' if hours != 1 else ''} ago"
    elif seconds < 604800:
        days = int(seconds / 86400)
        return f"{days} day{'s' if days != 1 else ''} ago"
    elif seconds < 2592000:
        weeks = int(seconds / 604800)
        return f"{weeks} week{'s' if weeks != 1 else ''} ago"
    elif seconds < 31536000:
        months = int(seconds / 2592000)
        return f"{months} month{'s' if months != 1 else ''} ago"
    else:
        years = int(seconds / 31536000)
        return f"{years} year{'s' if years != 1 else ''} ago"


def format_datetime(dt: datetime | None, show_relative: bool = True) -> str:
    """Format a datetime for display.

    Args:
        dt: Datetime to format (or None)
        show_relative: Include relative time

    Returns:
        Formatted datetime string
    """
    if dt is None:
        return "-"

    formatted = dt.strftime("%Y-%m-%d %H:%M:%S")
    if show_relative:
        formatted += f" ({relative_time(dt)})"

    return formatted


def format_time(dt: datetime, date_format: "DateFormat | None" = None) -> str:
    """Format a datetime according to the specified format.

    Args:
        dt: Datetime to format
        date_format: Format to use (relative, absolute, iso). If None, uses relative.

    Returns:
        Formatted datetime string
    """
    from tissue.models.config import DateFormat

    if date_format is None:
        date_format = DateFormat.RELATIVE

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)

    if date_format == DateFormat.RELATIVE:
        return relative_time(dt)
    elif date_format == DateFormat.ABSOLUTE:
        return dt.strftime("%Y-%m-%d %H:%M")
    else:  # DateFormat.ISO
        return dt.isoformat()
