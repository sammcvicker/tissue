"""Tests for data models."""

from datetime import datetime

import pytest
from pydantic import ValidationError

from tissue.models.config import Config
from tissue.models.issue import Comment, Issue
from tissue.models.label import Label
from tissue.models.milestone import Milestone

# Example hash IDs for testing (64-character SHA256 hashes)
TEST_ISSUE_ID = "a" * 64  # Simplified test hash
TEST_COMMENT_ID = "b" * 64  # Simplified test hash


class TestComment:
    """Test Comment model."""

    def test_create_comment(self):
        """Test creating a valid comment."""
        comment = Comment(id=TEST_COMMENT_ID, author="test@example.com", body="Test comment")
        assert comment.id == TEST_COMMENT_ID
        assert comment.author == "test@example.com"
        assert comment.body == "Test comment"
        assert isinstance(comment.created_at, datetime)
        assert isinstance(comment.updated_at, datetime)

    def test_comment_requires_fields(self):
        """Test that required fields are enforced."""
        with pytest.raises(ValidationError):
            Comment(id=TEST_COMMENT_ID, author="test@example.com")  # Missing body

    def test_generate_comment_id(self):
        """Test comment ID generation."""
        comment_id = Comment.generate_id(author="test@example.com", body="Test comment")
        assert isinstance(comment_id, str)
        assert len(comment_id) == 64  # SHA256 hex digest


class TestIssue:
    """Test Issue model."""

    def test_create_issue(self):
        """Test creating a valid issue."""
        issue = Issue(id=TEST_ISSUE_ID, title="Test Issue", author="test@example.com")
        assert issue.id == TEST_ISSUE_ID
        assert issue.title == "Test Issue"
        assert issue.author == "test@example.com"
        assert issue.status == "open"
        assert issue.body == ""
        assert issue.labels == []
        assert issue.assignees == []
        assert issue.milestone is None
        assert issue.closed_at is None

    def test_issue_requires_title(self):
        """Test that title is required."""
        with pytest.raises(ValidationError):
            Issue(id=TEST_ISSUE_ID, author="test@example.com", title="")

    def test_close_issue(self):
        """Test closing an issue."""
        issue = Issue(id=TEST_ISSUE_ID, title="Test", author="test@example.com")
        assert issue.status == "open"
        assert issue.closed_at is None

        issue.close()
        assert issue.status == "closed"
        assert issue.closed_at is not None

    def test_reopen_issue(self):
        """Test reopening a closed issue."""
        issue = Issue(id=TEST_ISSUE_ID, title="Test", author="test@example.com")
        issue.close()
        assert issue.status == "closed"

        issue.reopen()
        assert issue.status == "open"
        assert issue.closed_at is None

    def test_add_label(self):
        """Test adding labels to an issue."""
        issue = Issue(id=TEST_ISSUE_ID, title="Test", author="test@example.com")
        issue.add_label("bug")
        assert "bug" in issue.labels

        # Adding same label again should not duplicate
        issue.add_label("bug")
        assert issue.labels.count("bug") == 1

    def test_remove_label(self):
        """Test removing labels from an issue."""
        issue = Issue(
            id=TEST_ISSUE_ID, title="Test", author="test@example.com", labels=["bug", "feature"]
        )
        issue.remove_label("bug")
        assert "bug" not in issue.labels
        assert "feature" in issue.labels

    def test_add_assignee(self):
        """Test adding assignees to an issue."""
        issue = Issue(id=TEST_ISSUE_ID, title="Test", author="test@example.com")
        issue.add_assignee("dev@example.com")
        assert "dev@example.com" in issue.assignees

    def test_add_comment(self):
        """Test adding comments to an issue."""
        issue = Issue(id=TEST_ISSUE_ID, title="Test", author="test@example.com")
        comment = Comment(id=TEST_COMMENT_ID, author="commenter@example.com", body="Nice work!")
        issue.add_comment(comment)
        assert len(issue.comments) == 1
        assert issue.comments[0].body == "Nice work!"

    def test_generate_issue_id(self):
        """Test issue ID generation."""
        issue_id = Issue.generate_id(
            title="Test Issue", author="test@example.com", body="Description"
        )
        assert isinstance(issue_id, str)
        assert len(issue_id) == 64  # SHA256 hex digest


class TestLabel:
    """Test Label model."""

    def test_create_label(self):
        """Test creating a valid label."""
        label = Label(name="bug", description="Bug reports", color="#ff0000")
        assert label.name == "bug"
        assert label.description == "Bug reports"
        assert label.color == "#ff0000"

    def test_label_color_validation(self):
        """Test that color must be valid hex."""
        with pytest.raises(ValidationError):
            Label(name="bug", color="red")  # Invalid format

        with pytest.raises(ValidationError):
            Label(name="bug", color="#ff")  # Too short


class TestMilestone:
    """Test Milestone model."""

    def test_create_milestone(self):
        """Test creating a valid milestone."""
        milestone = Milestone(name="v1.0", title="Version 1.0")
        assert milestone.name == "v1.0"
        assert milestone.title == "Version 1.0"
        assert milestone.status == "open"
        assert milestone.due_date is None

    def test_close_milestone(self):
        """Test closing a milestone."""
        milestone = Milestone(name="v1.0", title="Version 1.0")
        milestone.close()
        assert milestone.status == "closed"

    def test_reopen_milestone(self):
        """Test reopening a milestone."""
        milestone = Milestone(name="v1.0", title="Version 1.0")
        milestone.close()
        milestone.reopen()
        assert milestone.status == "open"


class TestConfig:
    """Test Config model."""

    def test_create_config(self):
        """Test creating a valid config."""
        config = Config(author="test@example.com")
        assert config.author == "test@example.com"
        # Config no longer tracks next_issue_id/next_comment_id - IDs are hash-based

    def test_config_with_display_settings(self):
        """Test config with display settings."""
        from tissue.models.config import DateFormat, DisplaySettings

        display = DisplaySettings(
            date_format=DateFormat.ABSOLUTE,
            color_output=False,
            max_title_length=80,
            table_style="square",
        )
        config = Config(author="test@example.com", display=display)
        assert config.display.date_format == DateFormat.ABSOLUTE
        assert config.display.color_output is False
        assert config.display.max_title_length == 80
        assert config.display.table_style == "square"

    def test_config_default_display_settings(self):
        """Test config has default display settings."""
        from tissue.models.config import DateFormat

        config = Config(author="test@example.com")
        assert config.display.date_format == DateFormat.RELATIVE
        assert config.display.color_output is True
        assert config.display.max_title_length == 50
        assert config.display.table_style == "rounded"

    def test_display_settings_validation(self):
        """Test display settings validation."""
        from tissue.models.config import DisplaySettings

        # max_title_length must be between 20 and 200
        with pytest.raises(ValidationError):
            DisplaySettings(max_title_length=10)

        with pytest.raises(ValidationError):
            DisplaySettings(max_title_length=300)

        # table_style must be one of the valid values
        with pytest.raises(ValidationError):
            DisplaySettings(table_style="invalid")


class TestTimeFormatting:
    """Test time formatting utilities."""

    def test_format_time_relative(self):
        """Test relative time format."""
        from datetime import UTC

        from tissue.models.config import DateFormat
        from tissue.utils.time import format_time

        # Create a datetime 5 minutes ago
        now = datetime.now(UTC)
        five_min_ago = now.replace(
            minute=now.minute - 5 if now.minute >= 5 else now.minute + 55,
            hour=now.hour if now.minute >= 5 else now.hour - 1,
        )

        result = format_time(five_min_ago, DateFormat.RELATIVE)
        assert "minute" in result or "just now" in result

    def test_format_time_absolute(self):
        """Test absolute time format."""
        from datetime import UTC

        from tissue.models.config import DateFormat
        from tissue.utils.time import format_time

        dt = datetime(2025, 6, 15, 14, 30, 0, tzinfo=UTC)
        result = format_time(dt, DateFormat.ABSOLUTE)
        assert result == "2025-06-15 14:30"

    def test_format_time_iso(self):
        """Test ISO time format."""
        from datetime import UTC

        from tissue.models.config import DateFormat
        from tissue.utils.time import format_time

        dt = datetime(2025, 6, 15, 14, 30, 0, tzinfo=UTC)
        result = format_time(dt, DateFormat.ISO)
        assert "2025-06-15" in result
        assert "14:30:00" in result

    def test_format_time_default(self):
        """Test default format is relative."""
        from datetime import UTC

        from tissue.utils.time import format_time, relative_time

        dt = datetime(2025, 6, 15, 14, 30, 0, tzinfo=UTC)
        result = format_time(dt)
        expected = relative_time(dt)
        assert result == expected
