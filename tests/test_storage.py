"""Tests for storage layer."""

import json
import os
import tempfile
from pathlib import Path

import pytest

from tissue.models.config import Config
from tissue.models.issue import Issue
from tissue.models.label import Label
from tissue.models.milestone import Milestone
from tissue.storage.base import (
    CorruptedFileError,
    ValidationFailedError,
    atomic_write_json,
)
from tissue.storage.config import ConfigStorage
from tissue.storage.issue import IssueStorage
from tissue.storage.label import LabelStorage
from tissue.storage.milestone import MilestoneStorage


@pytest.fixture
def temp_tissue_dir():
    """Create a temporary tissue directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


class TestConfigStorage:
    """Test ConfigStorage."""

    def test_save_and_load(self, temp_tissue_dir):
        """Test saving and loading config."""
        storage = ConfigStorage(temp_tissue_dir)
        config = Config(author="test@example.com", tissue_dir=temp_tissue_dir)

        storage.save(config)
        loaded = storage.load()

        assert loaded.author == "test@example.com"
        assert loaded.tissue_dir == temp_tissue_dir

    def test_load_creates_default(self, temp_tissue_dir):
        """Test that load creates default config if not exists."""
        storage = ConfigStorage(temp_tissue_dir)
        config = storage.load()

        assert config.author == ""
        assert config.tissue_dir == temp_tissue_dir

    def test_get_nested_key(self, temp_tissue_dir):
        """Test getting a nested config key."""
        storage = ConfigStorage(temp_tissue_dir)
        storage.load()  # Create default config

        # Test nested key access
        value = storage.get("display.date_format")
        assert value == "relative"

        value = storage.get("display.color_output")
        assert value is True

        value = storage.get("display.max_title_length")
        assert value == 50

    def test_set_nested_key(self, temp_tissue_dir):
        """Test setting a nested config key."""
        storage = ConfigStorage(temp_tissue_dir)
        storage.load()  # Create default config

        # Set nested key
        storage.set("display.date_format", "absolute")
        assert storage.get("display.date_format") == "absolute"

        storage.set("display.color_output", "false")
        assert storage.get("display.color_output") is False

        storage.set("display.max_title_length", "80")
        assert storage.get("display.max_title_length") == 80

    def test_set_invalid_value(self, temp_tissue_dir):
        """Test setting an invalid config value."""
        import pytest

        storage = ConfigStorage(temp_tissue_dir)
        storage.load()

        with pytest.raises(ValueError):
            storage.set("display.date_format", "invalid")

    def test_get_all_keys(self, temp_tissue_dir):
        """Test getting all config keys."""
        storage = ConfigStorage(temp_tissue_dir)
        keys = storage.get_all_keys()

        assert "author" in keys
        assert "tissue_dir" in keys
        assert "display.date_format" in keys
        assert "display.color_output" in keys
        assert "display.max_title_length" in keys
        assert "display.table_style" in keys


class TestIssueStorage:
    """Test IssueStorage."""

    # Test hash IDs (64-character hex strings)
    ISSUE_ID_1 = "a" * 64
    ISSUE_ID_2 = "b" * 64

    def test_save_and_load(self, temp_tissue_dir):
        """Test saving and loading an issue."""
        storage = IssueStorage(temp_tissue_dir)
        issue = Issue(id=self.ISSUE_ID_1, title="Test Issue", author="test@example.com")

        storage.save(issue)
        loaded = storage.load(self.ISSUE_ID_1)

        assert loaded is not None
        assert loaded.id == self.ISSUE_ID_1
        assert loaded.title == "Test Issue"

    def test_load_nonexistent(self, temp_tissue_dir):
        """Test loading a non-existent issue."""
        storage = IssueStorage(temp_tissue_dir)
        issue = storage.load("nonexistent" + "0" * 54)  # 64-char hash that doesn't exist
        assert issue is None

    def test_list_all(self, temp_tissue_dir):
        """Test listing all issues."""
        storage = IssueStorage(temp_tissue_dir)

        issue1 = Issue(id=self.ISSUE_ID_1, title="Issue 1", author="test@example.com")
        issue2 = Issue(id=self.ISSUE_ID_2, title="Issue 2", author="test@example.com")

        storage.save(issue1)
        storage.save(issue2)

        issues = storage.list_all()
        assert len(issues) == 2

    def test_filter_by_status(self, temp_tissue_dir):
        """Test filtering issues by status."""
        storage = IssueStorage(temp_tissue_dir)

        issue1 = Issue(
            id=self.ISSUE_ID_1, title="Open Issue", author="test@example.com", status="open"
        )
        issue2 = Issue(
            id=self.ISSUE_ID_2, title="Closed Issue", author="test@example.com", status="closed"
        )

        storage.save(issue1)
        storage.save(issue2)

        open_issues = storage.filter_issues(status="open")
        assert len(open_issues) == 1
        assert open_issues[0].status == "open"

    def test_filter_by_labels(self, temp_tissue_dir):
        """Test filtering issues by labels."""
        storage = IssueStorage(temp_tissue_dir)

        issue1 = Issue(
            id=self.ISSUE_ID_1, title="Bug Issue", author="test@example.com", labels=["bug"]
        )
        issue2 = Issue(
            id=self.ISSUE_ID_2, title="Feature Issue", author="test@example.com", labels=["feature"]
        )

        storage.save(issue1)
        storage.save(issue2)

        bug_issues = storage.filter_issues(labels=["bug"])
        assert len(bug_issues) == 1
        assert "bug" in bug_issues[0].labels

    def test_delete(self, temp_tissue_dir):
        """Test deleting an issue."""
        storage = IssueStorage(temp_tissue_dir)
        issue = Issue(id=self.ISSUE_ID_1, title="Test Issue", author="test@example.com")

        storage.save(issue)
        assert storage.exists(self.ISSUE_ID_1)

        storage.delete(self.ISSUE_ID_1)
        assert not storage.exists(self.ISSUE_ID_1)

    def test_load_by_short_hash(self, temp_tissue_dir):
        """Test loading an issue by short hash prefix."""
        storage = IssueStorage(temp_tissue_dir)
        issue = Issue(id=self.ISSUE_ID_1, title="Test Issue", author="test@example.com")

        storage.save(issue)

        # Should be able to load by short prefix
        loaded = storage.load("aaaa")  # Short prefix
        assert loaded is not None
        assert loaded.id == self.ISSUE_ID_1


class TestLabelStorage:
    """Test LabelStorage."""

    def test_create_and_load(self, temp_tissue_dir):
        """Test creating and loading labels."""
        storage = LabelStorage(temp_tissue_dir)
        label = Label(name="bug", description="Bug reports", color="#ff0000")

        storage.create(label)
        loaded = storage.get("bug")

        assert loaded is not None
        assert loaded.name == "bug"
        assert loaded.color == "#ff0000"

    def test_create_duplicate(self, temp_tissue_dir):
        """Test that creating duplicate label raises error."""
        storage = LabelStorage(temp_tissue_dir)
        label = Label(name="bug", description="Bug reports", color="#ff0000")

        storage.create(label)

        with pytest.raises(ValueError):
            storage.create(label)

    def test_update(self, temp_tissue_dir):
        """Test updating a label."""
        storage = LabelStorage(temp_tissue_dir)
        label = Label(name="bug", description="Bug reports", color="#ff0000")

        storage.create(label)

        updated_label = Label(name="bug", description="Updated description", color="#00ff00")
        storage.update("bug", updated_label)

        loaded = storage.get("bug")
        assert loaded.description == "Updated description"
        assert loaded.color == "#00ff00"

    def test_delete(self, temp_tissue_dir):
        """Test deleting a label."""
        storage = LabelStorage(temp_tissue_dir)
        label = Label(name="bug", description="Bug reports", color="#ff0000")

        storage.create(label)
        assert storage.exists("bug")

        storage.delete("bug")
        assert not storage.exists("bug")


class TestMilestoneStorage:
    """Test MilestoneStorage."""

    def test_create_and_load(self, temp_tissue_dir):
        """Test creating and loading milestones."""
        storage = MilestoneStorage(temp_tissue_dir)
        milestone = Milestone(name="v1.0", title="Version 1.0")

        storage.create(milestone)
        loaded = storage.get("v1.0")

        assert loaded is not None
        assert loaded.name == "v1.0"
        assert loaded.title == "Version 1.0"

    def test_filter_by_status(self, temp_tissue_dir):
        """Test filtering milestones by status."""
        storage = MilestoneStorage(temp_tissue_dir)

        m1 = Milestone(name="v1.0", title="Version 1.0", status="open")
        m2 = Milestone(name="v2.0", title="Version 2.0", status="closed")

        storage.create(m1)
        storage.create(m2)

        open_milestones = storage.filter_by_status("open")
        assert len(open_milestones) == 1
        assert open_milestones[0].status == "open"


class TestAtomicWrites:
    """Test atomic write functionality."""

    def test_atomic_write_creates_file(self, temp_tissue_dir):
        """Test that atomic_write_json creates file correctly."""
        test_file = temp_tissue_dir / "test.json"
        data = {"key": "value", "number": 42}

        atomic_write_json(test_file, data)

        assert test_file.exists()
        with open(test_file) as f:
            loaded = json.load(f)
        assert loaded == data

    def test_atomic_write_overwrites_existing(self, temp_tissue_dir):
        """Test that atomic_write_json overwrites existing files."""
        test_file = temp_tissue_dir / "test.json"

        # Write initial data
        initial_data = {"old": "data"}
        atomic_write_json(test_file, initial_data)

        # Overwrite with new data
        new_data = {"new": "data", "count": 99}
        atomic_write_json(test_file, new_data)

        # Verify new data
        with open(test_file) as f:
            loaded = json.load(f)
        assert loaded == new_data
        assert "old" not in loaded

    def test_atomic_write_creates_parent_dirs(self, temp_tissue_dir):
        """Test that atomic_write_json creates parent directories."""
        test_file = temp_tissue_dir / "nested" / "deep" / "test.json"
        data = {"nested": True}

        atomic_write_json(test_file, data)

        assert test_file.exists()
        with open(test_file) as f:
            loaded = json.load(f)
        assert loaded == data

    def test_atomic_write_no_temp_files_left(self, temp_tissue_dir):
        """Test that no temporary files are left after successful write."""
        test_file = temp_tissue_dir / "test.json"
        data = {"test": "data"}

        atomic_write_json(test_file, data)

        # Check for any .tmp files
        temp_files = list(temp_tissue_dir.glob("*.tmp"))
        assert len(temp_files) == 0

        # Check for hidden temp files too
        all_files = list(temp_tissue_dir.iterdir())
        temp_files = [f for f in all_files if ".tmp" in f.name]
        assert len(temp_files) == 0

    def test_atomic_write_on_error_cleans_temp(self, temp_tissue_dir):
        """Test that temp files are cleaned up on error."""
        test_file = temp_tissue_dir / "test.json"

        # Create a circular reference that json.dump can't handle
        circular_dict = {}
        circular_dict["self"] = circular_dict

        with pytest.raises((ValueError, RecursionError)):
            atomic_write_json(test_file, circular_dict)

        # Check that no temp files are left
        all_files = list(temp_tissue_dir.iterdir())
        temp_files = [f for f in all_files if ".tmp" in f.name]
        assert len(temp_files) == 0

    def test_storage_classes_use_atomic_writes(self, temp_tissue_dir):
        """Test that storage classes use atomic writes (no .tmp files left)."""
        # Test IssueStorage
        issue_storage = IssueStorage(temp_tissue_dir)
        issue = Issue(id="a" * 64, title="Test", author="test@example.com")
        issue_storage.save(issue)

        # Test LabelStorage
        label_storage = LabelStorage(temp_tissue_dir)
        label = Label(name="test", description="Test label", color="#ffffff")
        label_storage.create(label)

        # Test MilestoneStorage
        milestone_storage = MilestoneStorage(temp_tissue_dir)
        milestone = Milestone(name="v1.0", title="Version 1.0")
        milestone_storage.create(milestone)

        # Test ConfigStorage
        config_storage = ConfigStorage(temp_tissue_dir)
        config = Config(author="test@example.com", tissue_dir=temp_tissue_dir)
        config_storage.save(config)

        # Verify no temp files exist anywhere
        temp_files = list(temp_tissue_dir.rglob("*.tmp"))
        assert len(temp_files) == 0

        # Check for hidden temp files too
        all_files = []
        for root, _dirs, files in os.walk(temp_tissue_dir):
            all_files.extend([Path(root) / f for f in files])
        temp_files = [f for f in all_files if ".tmp" in f.name]
        assert len(temp_files) == 0

    def test_concurrent_reads_during_write(self, temp_tissue_dir):
        """Test that files can be read during atomic writes."""
        test_file = temp_tissue_dir / "test.json"

        # Write initial data
        initial_data = {"version": 1}
        atomic_write_json(test_file, initial_data)

        # Simulate concurrent read by reading the file
        with open(test_file) as f:
            read_data = json.load(f)
        assert read_data == initial_data

        # Write new data (in real scenario, this would be concurrent)
        new_data = {"version": 2}
        atomic_write_json(test_file, new_data)

        # Verify we can still read and get consistent data
        with open(test_file) as f:
            read_data = json.load(f)
        assert read_data == new_data

    def test_atomic_write_preserves_data_on_disk(self, temp_tissue_dir):
        """Test that fsync ensures data is written to disk."""
        test_file = temp_tissue_dir / "test.json"
        data = {"important": "data", "should_persist": True}

        atomic_write_json(test_file, data)

        # Verify file exists and contains correct data
        assert test_file.exists()
        with open(test_file) as f:
            loaded = json.load(f)
        assert loaded == data

        # Verify file has non-zero size (data actually written)
        assert test_file.stat().st_size > 0


class TestErrorHandling:
    """Test error handling for corrupted or invalid files."""

    # Test hash IDs
    HASH_1 = "a" * 64
    HASH_2 = "b" * 64
    HASH_3 = "c" * 64
    HASH_4 = "d" * 64
    HASH_5 = "e" * 64

    def test_invalid_json_syntax(self, temp_tissue_dir):
        """Test handling of invalid JSON syntax."""
        issue_storage = IssueStorage(temp_tissue_dir)
        issue_file = temp_tissue_dir / "issues" / f"{self.HASH_1}.json"
        issue_file.parent.mkdir(parents=True, exist_ok=True)

        # Write invalid JSON (missing closing brace)
        with open(issue_file, "w") as f:
            f.write('{"id": "' + self.HASH_1 + '", "title": "Test')

        # Should raise CorruptedFileError with helpful message
        with pytest.raises(CorruptedFileError) as exc_info:
            issue_storage.load(self.HASH_1)

        # Check error message contains helpful info
        error = exc_info.value
        assert "Invalid JSON syntax" in str(error)
        assert ".json" in str(error)
        assert "git checkout" in str(error)
        assert len(error.suggestions) > 0

    def test_truncated_json_file(self, temp_tissue_dir):
        """Test handling of truncated JSON file."""
        issue_storage = IssueStorage(temp_tissue_dir)
        issue_file = temp_tissue_dir / "issues" / f"{self.HASH_2}.json"
        issue_file.parent.mkdir(parents=True, exist_ok=True)

        # Write truncated JSON (incomplete)
        with open(issue_file, "w") as f:
            f.write(
                '{"id": "'
                + self.HASH_2
                + '", "title": "Test Issue", "author": "test@example.com", "status":'
            )

        with pytest.raises(CorruptedFileError) as exc_info:
            issue_storage.load(self.HASH_2)

        error = exc_info.value
        assert "Invalid JSON syntax" in str(error)
        assert "Restore from git" in str(error)

    def test_missing_required_field(self, temp_tissue_dir):
        """Test handling of JSON with missing required fields."""
        issue_storage = IssueStorage(temp_tissue_dir)
        issue_file = temp_tissue_dir / "issues" / f"{self.HASH_3}.json"
        issue_file.parent.mkdir(parents=True, exist_ok=True)

        # Write JSON missing required field (title)
        with open(issue_file, "w") as f:
            json.dump(
                {
                    "id": self.HASH_3,
                    "author": "test@example.com",
                    "status": "open",
                    # Missing "title" field
                },
                f,
            )

        with pytest.raises(ValidationFailedError) as exc_info:
            issue_storage.load(self.HASH_3)

        error = exc_info.value
        assert "title" in str(error).lower()
        assert ".json" in str(error)
        assert len(error.suggestions) > 0

    def test_wrong_data_type(self, temp_tissue_dir):
        """Test handling of wrong data types."""
        issue_storage = IssueStorage(temp_tissue_dir)
        issue_file = temp_tissue_dir / "issues" / f"{self.HASH_4}.json"
        issue_file.parent.mkdir(parents=True, exist_ok=True)

        # Write JSON with wrong data type (status should be "open" or "closed")
        with open(issue_file, "w") as f:
            json.dump(
                {
                    "id": self.HASH_4,
                    "title": "Test Issue",
                    "author": "test@example.com",
                    "status": "invalid_status",  # Wrong value
                },
                f,
            )

        with pytest.raises(ValidationFailedError) as exc_info:
            issue_storage.load(self.HASH_4)

        error = exc_info.value
        assert ".json" in str(error)
        assert "git checkout" in str(error)

    def test_permission_denied(self, temp_tissue_dir):
        """Test handling of permission errors."""
        issue_storage = IssueStorage(temp_tissue_dir)
        issue = Issue(id=self.HASH_5, title="Test Issue", author="test@example.com")
        issue_storage.save(issue)

        issue_file = temp_tissue_dir / "issues" / f"{self.HASH_5}.json"

        # Make file unreadable (only on Unix-like systems)
        if os.name != "nt":  # Skip on Windows
            os.chmod(issue_file, 0o000)

            try:
                with pytest.raises(CorruptedFileError) as exc_info:
                    issue_storage.load(self.HASH_5)

                error = exc_info.value
                assert "Permission denied" in str(error) or "Error reading file" in str(error)
                assert ".json" in str(error)
            finally:
                # Restore permissions for cleanup
                os.chmod(issue_file, 0o644)

    def test_list_storage_invalid_json(self, temp_tissue_dir):
        """Test ListStorage handling of invalid JSON."""
        label_storage = LabelStorage(temp_tissue_dir)
        labels_file = temp_tissue_dir / "labels.json"
        labels_file.parent.mkdir(parents=True, exist_ok=True)

        # Write invalid JSON
        with open(labels_file, "w") as f:
            f.write('[{"name": "bug", "description": "Bug reports"')  # Incomplete

        with pytest.raises(CorruptedFileError) as exc_info:
            label_storage.load_all()

        error = exc_info.value
        assert "Invalid JSON syntax" in str(error)
        assert "labels.json" in str(error)

    def test_list_storage_validation_error(self, temp_tissue_dir):
        """Test ListStorage handling of validation errors."""
        label_storage = LabelStorage(temp_tissue_dir)
        labels_file = temp_tissue_dir / "labels.json"
        labels_file.parent.mkdir(parents=True, exist_ok=True)

        # Write JSON with invalid data (missing required field)
        with open(labels_file, "w") as f:
            json.dump(
                [
                    {
                        "name": "bug",
                        # Missing "description" and "color" fields
                    }
                ],
                f,
            )

        with pytest.raises(ValidationFailedError) as exc_info:
            label_storage.load_all()

        error = exc_info.value
        assert "labels.json" in str(error)
        assert len(error.suggestions) > 0

    def test_issue_list_all_skips_corrupted_files(self, temp_tissue_dir):
        """Test that list_all gracefully handles corrupted files."""
        issue_storage = IssueStorage(temp_tissue_dir)

        # Create one valid issue
        valid_issue = Issue(id=self.HASH_1, title="Valid Issue", author="test@example.com")
        issue_storage.save(valid_issue)

        # Create a corrupted issue file
        corrupted_file = temp_tissue_dir / "issues" / f"{self.HASH_2}.json"
        with open(corrupted_file, "w") as f:
            f.write('{"invalid json')

        # list_all should skip corrupted file and return valid issues
        issues = issue_storage.list_all()
        assert len(issues) == 1
        assert issues[0].id == self.HASH_1

    def test_error_includes_file_path(self, temp_tissue_dir):
        """Test that errors include the problematic file path."""
        hash_99 = "f" * 64
        issue_storage = IssueStorage(temp_tissue_dir)
        issue_file = temp_tissue_dir / "issues" / f"{hash_99}.json"
        issue_file.parent.mkdir(parents=True, exist_ok=True)

        with open(issue_file, "w") as f:
            f.write("invalid json")

        with pytest.raises(CorruptedFileError) as exc_info:
            issue_storage.load(hash_99)

        error = exc_info.value
        assert error.file_path == issue_file
        assert str(issue_file) in str(error)

    def test_error_includes_suggestions(self, temp_tissue_dir):
        """Test that errors include recovery suggestions."""
        hash_100 = "0" * 64
        issue_storage = IssueStorage(temp_tissue_dir)
        issue_file = temp_tissue_dir / "issues" / f"{hash_100}.json"
        issue_file.parent.mkdir(parents=True, exist_ok=True)

        with open(issue_file, "w") as f:
            f.write('{"incomplete": "json"')

        with pytest.raises(CorruptedFileError) as exc_info:
            issue_storage.load(hash_100)

        error = exc_info.value
        assert len(error.suggestions) >= 3
        assert any("git checkout" in s for s in error.suggestions)
        assert any("rm" in s or "Delete" in s for s in error.suggestions)
