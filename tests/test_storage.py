"""Tests for storage layer."""

import tempfile
from pathlib import Path

import pytest

from tissue.models.config import Config
from tissue.models.issue import Issue
from tissue.models.label import Label
from tissue.models.milestone import Milestone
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


class TestIssueStorage:
    """Test IssueStorage."""

    def test_save_and_load(self, temp_tissue_dir):
        """Test saving and loading an issue."""
        storage = IssueStorage(temp_tissue_dir)
        issue = Issue(id=1, title="Test Issue", author="test@example.com")

        storage.save(issue)
        loaded = storage.load(1)

        assert loaded is not None
        assert loaded.id == 1
        assert loaded.title == "Test Issue"

    def test_load_nonexistent(self, temp_tissue_dir):
        """Test loading a non-existent issue."""
        storage = IssueStorage(temp_tissue_dir)
        issue = storage.load(999)
        assert issue is None

    def test_list_all(self, temp_tissue_dir):
        """Test listing all issues."""
        storage = IssueStorage(temp_tissue_dir)

        issue1 = Issue(id=1, title="Issue 1", author="test@example.com")
        issue2 = Issue(id=2, title="Issue 2", author="test@example.com")

        storage.save(issue1)
        storage.save(issue2)

        issues = storage.list_all()
        assert len(issues) == 2

    def test_filter_by_status(self, temp_tissue_dir):
        """Test filtering issues by status."""
        storage = IssueStorage(temp_tissue_dir)

        issue1 = Issue(id=1, title="Open Issue", author="test@example.com", status="open")
        issue2 = Issue(id=2, title="Closed Issue", author="test@example.com", status="closed")

        storage.save(issue1)
        storage.save(issue2)

        open_issues = storage.filter_issues(status="open")
        assert len(open_issues) == 1
        assert open_issues[0].status == "open"

    def test_filter_by_labels(self, temp_tissue_dir):
        """Test filtering issues by labels."""
        storage = IssueStorage(temp_tissue_dir)

        issue1 = Issue(id=1, title="Bug Issue", author="test@example.com", labels=["bug"])
        issue2 = Issue(id=2, title="Feature Issue", author="test@example.com", labels=["feature"])

        storage.save(issue1)
        storage.save(issue2)

        bug_issues = storage.filter_issues(labels=["bug"])
        assert len(bug_issues) == 1
        assert "bug" in bug_issues[0].labels

    def test_delete(self, temp_tissue_dir):
        """Test deleting an issue."""
        storage = IssueStorage(temp_tissue_dir)
        issue = Issue(id=1, title="Test Issue", author="test@example.com")

        storage.save(issue)
        assert storage.exists(1)

        storage.delete(1)
        assert not storage.exists(1)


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
