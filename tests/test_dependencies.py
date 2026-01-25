"""Tests for issue dependency functionality."""

import tempfile
from pathlib import Path

import pytest
from click.testing import CliRunner

from tissue.cli.main import cli
from tissue.models.issue import Issue
from tissue.storage.issue import IssueStorage


@pytest.fixture
def temp_tissue_dir():
    """Create a temporary tissue directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tissue_path = Path(tmpdir) / ".tissue"
        tissue_path.mkdir()
        (tissue_path / "issues").mkdir()
        (tissue_path / "labels.json").write_text("[]")
        (tissue_path / "milestones.json").write_text("[]")
        # Create config
        config_data = '{"author": "test@example.com", "tissue_dir": "' + str(tissue_path) + '"}'
        (tissue_path / "config.json").write_text(config_data)
        yield tissue_path


@pytest.fixture
def issue_storage(temp_tissue_dir):
    """Create issue storage with temp directory."""
    return IssueStorage(temp_tissue_dir)


@pytest.fixture
def sample_issues(issue_storage):
    """Create sample issues for testing."""
    issue1 = Issue(
        id=Issue.generate_id("Issue 1", "test@example.com"),
        title="Issue 1",
        body="First issue",
        author="test@example.com",
    )
    issue2 = Issue(
        id=Issue.generate_id("Issue 2", "test@example.com"),
        title="Issue 2",
        body="Second issue",
        author="test@example.com",
    )
    issue3 = Issue(
        id=Issue.generate_id("Issue 3", "test@example.com"),
        title="Issue 3",
        body="Third issue",
        author="test@example.com",
    )

    issue_storage.save(issue1)
    issue_storage.save(issue2)
    issue_storage.save(issue3)

    return issue1, issue2, issue3


class TestIssueDependencyModel:
    """Test Issue model dependency methods."""

    def test_add_blocked_by(self):
        """Test adding a blocking dependency."""
        issue = Issue(id="abc123", title="Test", author="test@example.com")
        issue.add_blocked_by("def456")

        assert "def456" in issue.blocked_by
        assert issue.is_blocked

    def test_add_blocked_by_idempotent(self):
        """Test adding same blocker twice doesn't duplicate."""
        issue = Issue(id="abc123", title="Test", author="test@example.com")
        issue.add_blocked_by("def456")
        issue.add_blocked_by("def456")

        assert issue.blocked_by.count("def456") == 1

    def test_remove_blocked_by(self):
        """Test removing a blocking dependency."""
        issue = Issue(id="abc123", title="Test", author="test@example.com")
        issue.add_blocked_by("def456")
        issue.remove_blocked_by("def456")

        assert "def456" not in issue.blocked_by
        assert not issue.is_blocked

    def test_add_blocks(self):
        """Test adding an issue that this blocks."""
        issue = Issue(id="abc123", title="Test", author="test@example.com")
        issue.add_blocks("def456")

        assert "def456" in issue.blocks

    def test_remove_blocks(self):
        """Test removing a blocked issue."""
        issue = Issue(id="abc123", title="Test", author="test@example.com")
        issue.add_blocks("def456")
        issue.remove_blocks("def456")

        assert "def456" not in issue.blocks

    def test_is_blocked_property(self):
        """Test the is_blocked property."""
        issue = Issue(id="abc123", title="Test", author="test@example.com")

        assert not issue.is_blocked

        issue.add_blocked_by("def456")
        assert issue.is_blocked

        issue.remove_blocked_by("def456")
        assert not issue.is_blocked


class TestDependencyStorage:
    """Test IssueStorage dependency methods."""

    def test_add_dependency(self, issue_storage, sample_issues):
        """Test adding a dependency between issues."""
        issue1, issue2, _ = sample_issues

        success, msg = issue_storage.add_dependency(issue2.id, issue1.id)

        assert success
        assert "added" in msg.lower()

        # Verify bidirectional relationship
        loaded_issue1 = issue_storage.load(issue1.id)
        loaded_issue2 = issue_storage.load(issue2.id)

        assert issue2.id in loaded_issue1.blocks
        assert issue1.id in loaded_issue2.blocked_by

    def test_add_dependency_with_short_hash(self, issue_storage, sample_issues):
        """Test adding dependency with short hash IDs."""
        issue1, issue2, _ = sample_issues

        success, _ = issue_storage.add_dependency(issue2.id[:8], issue1.id[:8])

        assert success

    def test_add_dependency_nonexistent_issue(self, issue_storage, sample_issues):
        """Test adding dependency with nonexistent issue."""
        issue1, _, _ = sample_issues

        success, msg = issue_storage.add_dependency(issue1.id, "nonexistent123")

        assert not success
        assert "not found" in msg.lower()

    def test_remove_dependency(self, issue_storage, sample_issues):
        """Test removing a dependency."""
        issue1, issue2, _ = sample_issues

        # Add then remove
        issue_storage.add_dependency(issue2.id, issue1.id)
        success, msg = issue_storage.remove_dependency(issue2.id, issue1.id)

        assert success
        assert "removed" in msg.lower()

        # Verify removed from both sides
        loaded_issue1 = issue_storage.load(issue1.id)
        loaded_issue2 = issue_storage.load(issue2.id)

        assert issue2.id not in loaded_issue1.blocks
        assert issue1.id not in loaded_issue2.blocked_by

    def test_get_blocking_issues(self, issue_storage, sample_issues):
        """Test getting blocking issues."""
        issue1, issue2, issue3 = sample_issues

        # issue3 is blocked by issue1 and issue2
        issue_storage.add_dependency(issue3.id, issue1.id)
        issue_storage.add_dependency(issue3.id, issue2.id)

        blockers = issue_storage.get_blocking_issues(issue3.id)

        assert len(blockers) == 2
        blocker_ids = [b.id for b in blockers]
        assert issue1.id in blocker_ids
        assert issue2.id in blocker_ids

    def test_get_blocked_issues(self, issue_storage, sample_issues):
        """Test getting blocked issues."""
        issue1, issue2, issue3 = sample_issues

        # issue1 blocks issue2 and issue3
        issue_storage.add_dependency(issue2.id, issue1.id)
        issue_storage.add_dependency(issue3.id, issue1.id)

        blocked = issue_storage.get_blocked_issues(issue1.id)

        assert len(blocked) == 2
        blocked_ids = [b.id for b in blocked]
        assert issue2.id in blocked_ids
        assert issue3.id in blocked_ids

    def test_get_open_blockers(self, issue_storage, sample_issues):
        """Test getting only open blockers."""
        issue1, issue2, issue3 = sample_issues

        # issue3 is blocked by issue1 (open) and issue2 (closed)
        issue_storage.add_dependency(issue3.id, issue1.id)
        issue_storage.add_dependency(issue3.id, issue2.id)

        # Close issue2
        issue2.close()
        issue_storage.save(issue2)

        open_blockers = issue_storage.get_open_blockers(issue3.id)

        assert len(open_blockers) == 1
        assert open_blockers[0].id == issue1.id

    def test_get_open_blocked(self, issue_storage, sample_issues):
        """Test getting only open blocked issues."""
        issue1, issue2, issue3 = sample_issues

        # issue1 blocks issue2 (open) and issue3 (closed)
        issue_storage.add_dependency(issue2.id, issue1.id)
        issue_storage.add_dependency(issue3.id, issue1.id)

        # Close issue3
        issue3.close()
        issue_storage.save(issue3)

        open_blocked = issue_storage.get_open_blocked(issue1.id)

        assert len(open_blocked) == 1
        assert open_blocked[0].id == issue2.id


class TestCircularDependencyDetection:
    """Test circular dependency detection."""

    def test_self_reference_detected(self, issue_storage, sample_issues):
        """Test that self-reference is detected as a cycle."""
        issue1, _, _ = sample_issues

        result = issue_storage.would_create_cycle(issue1.id, issue1.id)

        assert result is True

    def test_direct_cycle_detected(self, issue_storage, sample_issues):
        """Test detection of direct circular dependency."""
        issue1, issue2, _ = sample_issues

        # issue1 blocks issue2
        issue_storage.add_dependency(issue2.id, issue1.id)

        # Now trying to make issue2 block issue1 should create a cycle
        result = issue_storage.would_create_cycle(issue2.id, issue1.id)

        assert result is True

    def test_transitive_cycle_detected(self, issue_storage, sample_issues):
        """Test detection of transitive circular dependency."""
        issue1, issue2, issue3 = sample_issues

        # Chain: issue1 blocks issue2 blocks issue3
        issue_storage.add_dependency(issue2.id, issue1.id)
        issue_storage.add_dependency(issue3.id, issue2.id)

        # Now trying to make issue3 block issue1 should create a cycle
        result = issue_storage.would_create_cycle(issue3.id, issue1.id)

        assert result is True

    def test_add_dependency_prevents_cycle(self, issue_storage, sample_issues):
        """Test that add_dependency prevents circular dependencies."""
        issue1, issue2, _ = sample_issues

        # issue1 blocks issue2
        issue_storage.add_dependency(issue2.id, issue1.id)

        # Try to make issue2 block issue1 - should fail
        success, msg = issue_storage.add_dependency(issue1.id, issue2.id)

        assert not success
        assert "circular" in msg.lower()

    def test_no_false_positive_cycles(self, issue_storage, sample_issues):
        """Test that valid dependencies aren't falsely flagged as cycles."""
        issue1, issue2, issue3 = sample_issues

        # issue1 blocks issue2, issue1 blocks issue3 - no cycle
        issue_storage.add_dependency(issue2.id, issue1.id)

        result = issue_storage.would_create_cycle(issue1.id, issue3.id)

        assert result is False


class TestDependencyFiltering:
    """Test filtering issues by blocked status."""

    def test_filter_blocked_issues(self, issue_storage, sample_issues):
        """Test filtering for blocked issues."""
        issue1, issue2, issue3 = sample_issues

        # issue2 is blocked by issue1
        issue_storage.add_dependency(issue2.id, issue1.id)

        blocked = issue_storage.filter_issues(blocked=True)

        assert len(blocked) == 1
        assert blocked[0].id == issue2.id

    def test_filter_unblocked_issues(self, issue_storage, sample_issues):
        """Test filtering for unblocked issues."""
        issue1, issue2, issue3 = sample_issues

        # issue2 is blocked by issue1
        issue_storage.add_dependency(issue2.id, issue1.id)

        unblocked = issue_storage.filter_issues(blocked=False)

        assert len(unblocked) == 2
        unblocked_ids = [i.id for i in unblocked]
        assert issue1.id in unblocked_ids
        assert issue3.id in unblocked_ids

    def test_filter_blocked_none_returns_all(self, issue_storage, sample_issues):
        """Test that blocked=None returns all issues."""
        issue1, issue2, _ = sample_issues

        issue_storage.add_dependency(issue2.id, issue1.id)

        all_issues = issue_storage.filter_issues(blocked=None)

        assert len(all_issues) == 3


class TestDependencyCLI:
    """Test CLI commands for dependencies."""

    @pytest.fixture
    def cli_runner(self, temp_tissue_dir):
        """Create CLI runner with temp directory."""
        runner = CliRunner()
        # Change to parent of .tissue directory
        parent_dir = temp_tissue_dir.parent
        with runner.isolated_filesystem(temp_dir=parent_dir):
            yield runner

    def test_edit_add_blocked_by(self, temp_tissue_dir):
        """Test adding blocked-by via edit command."""
        runner = CliRunner()
        parent_dir = temp_tissue_dir.parent

        with runner.isolated_filesystem(temp_dir=parent_dir):
            # Create two issues
            result1 = runner.invoke(
                cli, ["create", "--title", "Blocker issue"], catch_exceptions=False
            )
            assert result1.exit_code == 0
            # Extract issue ID from output
            blocker_id = result1.output.split("#")[1].split(":")[0].strip()

            result2 = runner.invoke(
                cli, ["create", "--title", "Blocked issue"], catch_exceptions=False
            )
            assert result2.exit_code == 0
            blocked_id = result2.output.split("#")[1].split(":")[0].strip()

            # Add dependency
            result = runner.invoke(
                cli,
                ["edit", blocked_id, "--blocked-by", blocker_id],
                catch_exceptions=False,
            )
            assert result.exit_code == 0
            assert "Added blocker" in result.output

    def test_edit_remove_blocked_by(self, temp_tissue_dir):
        """Test removing blocked-by via edit command."""
        runner = CliRunner()
        parent_dir = temp_tissue_dir.parent

        with runner.isolated_filesystem(temp_dir=parent_dir):
            # Create and link two issues
            result1 = runner.invoke(cli, ["create", "--title", "Blocker"])
            blocker_id = result1.output.split("#")[1].split(":")[0].strip()

            result2 = runner.invoke(cli, ["create", "--title", "Blocked"])
            blocked_id = result2.output.split("#")[1].split(":")[0].strip()

            runner.invoke(cli, ["edit", blocked_id, "--blocked-by", blocker_id])

            # Remove dependency
            result = runner.invoke(cli, ["edit", blocked_id, "--remove-blocked-by", blocker_id])
            assert result.exit_code == 0
            assert "Removed blocker" in result.output

    def test_list_blocked_filter(self, temp_tissue_dir):
        """Test listing blocked issues."""
        runner = CliRunner()
        parent_dir = temp_tissue_dir.parent

        with runner.isolated_filesystem(temp_dir=parent_dir):
            # Create issues
            result1 = runner.invoke(cli, ["create", "--title", "Blocker"])
            blocker_id = result1.output.split("#")[1].split(":")[0].strip()

            runner.invoke(cli, ["create", "--title", "Blocked"])
            blocked_id = (
                runner.invoke(cli, ["create", "--title", "Blocked issue"])
                .output.split("#")[1]
                .split(":")[0]
                .strip()
            )

            runner.invoke(cli, ["edit", blocked_id, "--blocked-by", blocker_id])

            # List blocked issues
            result = runner.invoke(cli, ["list", "--blocked", "--status", "all"])
            assert result.exit_code == 0
            # Should show the blocked issue

    def test_close_warns_about_blocking(self, temp_tissue_dir):
        """Test that close warns when issue blocks others."""
        runner = CliRunner()
        parent_dir = temp_tissue_dir.parent

        with runner.isolated_filesystem(temp_dir=parent_dir):
            # Create and link issues
            result1 = runner.invoke(cli, ["create", "--title", "Blocker"])
            blocker_id = result1.output.split("#")[1].split(":")[0].strip()

            result2 = runner.invoke(cli, ["create", "--title", "Blocked"])
            blocked_id = result2.output.split("#")[1].split(":")[0].strip()

            runner.invoke(cli, ["edit", blocked_id, "--blocked-by", blocker_id])

            # Try to close blocker without force
            result = runner.invoke(cli, ["close", blocker_id])
            assert result.exit_code != 0
            assert "blocks" in result.output.lower()

    def test_close_with_force_succeeds(self, temp_tissue_dir):
        """Test that close --force works for blocking issues."""
        runner = CliRunner()
        parent_dir = temp_tissue_dir.parent

        with runner.isolated_filesystem(temp_dir=parent_dir):
            # Create and link issues
            result1 = runner.invoke(cli, ["create", "--title", "Blocker"])
            blocker_id = result1.output.split("#")[1].split(":")[0].strip()

            result2 = runner.invoke(cli, ["create", "--title", "Blocked"])
            blocked_id = result2.output.split("#")[1].split(":")[0].strip()

            runner.invoke(cli, ["edit", blocked_id, "--blocked-by", blocker_id])

            # Close with force
            result = runner.invoke(cli, ["close", blocker_id, "--force"])
            assert result.exit_code == 0
            assert "Closed" in result.output

    def test_view_shows_dependencies(self, temp_tissue_dir):
        """Test that view shows blocking relationships."""
        runner = CliRunner()
        parent_dir = temp_tissue_dir.parent

        with runner.isolated_filesystem(temp_dir=parent_dir):
            # Create and link issues
            result1 = runner.invoke(cli, ["create", "--title", "Blocker issue"])
            blocker_id = result1.output.split("#")[1].split(":")[0].strip()

            result2 = runner.invoke(cli, ["create", "--title", "Blocked issue"])
            blocked_id = result2.output.split("#")[1].split(":")[0].strip()

            runner.invoke(cli, ["edit", blocked_id, "--blocked-by", blocker_id])

            # View blocked issue
            result = runner.invoke(cli, ["view", blocked_id])
            assert result.exit_code == 0
            assert "Blocked by" in result.output

            # View blocker issue
            result = runner.invoke(cli, ["view", blocker_id])
            assert result.exit_code == 0
            assert "Blocks" in result.output
