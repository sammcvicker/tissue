"""Tests for bulk operations."""

import json
import os
import re
import tempfile
from contextlib import contextmanager
from pathlib import Path

import pytest
from click.testing import CliRunner

from tissue.cli.main import cli


@contextmanager
def in_temp_tissue_repo(cli_runner: CliRunner):
    """Create a temporary tissue repository and change to it."""
    with tempfile.TemporaryDirectory() as tmpdir:
        old_cwd = os.getcwd()
        try:
            os.chdir(tmpdir)
            result = cli_runner.invoke(
                cli, ["init", "--author", "test@example.com", "--tissue-dir", ".tissue"]
            )
            assert result.exit_code == 0, f"Init failed: {result.output}"
            yield Path(tmpdir)
        finally:
            os.chdir(old_cwd)


def extract_short_hash(output: str) -> str | None:
    """Extract short hash from CLI output like 'Created issue #a1b2c3d4'."""
    match = re.search(r"#([a-f0-9]{8})", output)
    return match.group(1) if match else None


def find_all_issue_files(tissue_dir: Path) -> list[Path]:
    """Get all issue files in the tissue directory."""
    issues_dir = tissue_dir / "issues"
    return list(issues_dir.glob("*.json"))


class TestBulkClose:
    """Tests for bulk close operations."""

    @pytest.fixture
    def cli_runner(self):
        return CliRunner()

    def test_close_single_issue(self, cli_runner):
        """Test closing a single issue still works."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create issue
            result = cli_runner.invoke(cli, ["create", "--title", "Test Issue", "--body", "desc"])
            assert result.exit_code == 0
            short_hash = extract_short_hash(result.output)
            assert short_hash is not None

            # Close single issue
            result = cli_runner.invoke(cli, ["close", short_hash])
            assert result.exit_code == 0
            assert "Closed issue" in result.output

            # Verify issue is closed
            result = cli_runner.invoke(cli, ["view", short_hash, "--json"])
            issue_data = json.loads(result.output)
            assert issue_data["status"] == "closed"

    def test_close_multiple_issues(self, cli_runner):
        """Test closing multiple issues at once."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create multiple issues
            hashes = []
            for i in range(3):
                result = cli_runner.invoke(
                    cli, ["create", "--title", f"Issue {i}", "--body", "desc"]
                )
                assert result.exit_code == 0
                hashes.append(extract_short_hash(result.output))

            # Close all issues with --yes to skip confirmation
            result = cli_runner.invoke(cli, ["close"] + hashes + ["--yes"])
            assert result.exit_code == 0
            assert "Closed 3 issue(s)" in result.output

            # Verify all are closed
            for hash in hashes:
                result = cli_runner.invoke(cli, ["view", hash, "--json"])
                issue_data = json.loads(result.output)
                assert issue_data["status"] == "closed"

    def test_close_with_comment(self, cli_runner):
        """Test closing issues with a comment."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create issues
            hashes = []
            for i in range(2):
                result = cli_runner.invoke(
                    cli, ["create", "--title", f"Issue {i}", "--body", "desc"]
                )
                hashes.append(extract_short_hash(result.output))

            # Close with comment
            result = cli_runner.invoke(
                cli, ["close"] + hashes + ["--comment", "Fixed in v1.0", "--yes"]
            )
            assert result.exit_code == 0

            # Verify comments were added
            for hash in hashes:
                result = cli_runner.invoke(cli, ["view", hash, "--json"])
                issue_data = json.loads(result.output)
                assert len(issue_data["comments"]) == 1
                assert "Fixed in v1.0" in issue_data["comments"][0]["body"]

    def test_close_filter_based(self, cli_runner):
        """Test closing issues using filter options."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create label
            cli_runner.invoke(cli, ["label", "create", "bug"])

            # Create issues with different labels
            result = cli_runner.invoke(
                cli, ["create", "--title", "Bug 1", "--body", "desc", "--label", "bug"]
            )
            bug1 = extract_short_hash(result.output)

            result = cli_runner.invoke(
                cli, ["create", "--title", "Bug 2", "--body", "desc", "--label", "bug"]
            )
            bug2 = extract_short_hash(result.output)

            result = cli_runner.invoke(
                cli, ["create", "--title", "Feature", "--body", "desc"]
            )
            feature = extract_short_hash(result.output)

            # Close issues with bug label
            result = cli_runner.invoke(cli, ["close", "--label", "bug", "--yes"])
            assert result.exit_code == 0
            assert "Closed 2 issue(s)" in result.output

            # Verify bug issues are closed, feature is open
            result = cli_runner.invoke(cli, ["view", bug1, "--json"])
            assert json.loads(result.output)["status"] == "closed"

            result = cli_runner.invoke(cli, ["view", bug2, "--json"])
            assert json.loads(result.output)["status"] == "closed"

            result = cli_runner.invoke(cli, ["view", feature, "--json"])
            assert json.loads(result.output)["status"] == "open"

    def test_close_requires_force_over_threshold(self, cli_runner):
        """Test that closing >5 issues requires --force."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create 6 issues
            hashes = []
            for i in range(6):
                result = cli_runner.invoke(
                    cli, ["create", "--title", f"Issue {i}", "--body", "desc"]
                )
                hashes.append(extract_short_hash(result.output))

            # Try to close without --force
            result = cli_runner.invoke(cli, ["close"] + hashes + ["--yes"])
            assert result.exit_code != 0
            assert "Use --force" in result.output

            # Close with --force
            result = cli_runner.invoke(cli, ["close"] + hashes + ["--yes", "--force"])
            assert result.exit_code == 0
            assert "Closed 6 issue(s)" in result.output

    def test_close_already_closed_skipped(self, cli_runner):
        """Test that already closed issues are skipped."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create and close one issue
            result = cli_runner.invoke(cli, ["create", "--title", "Issue 1", "--body", "desc"])
            hash1 = extract_short_hash(result.output)
            cli_runner.invoke(cli, ["close", hash1])

            # Create open issue
            result = cli_runner.invoke(cli, ["create", "--title", "Issue 2", "--body", "desc"])
            hash2 = extract_short_hash(result.output)

            # Try to close both
            result = cli_runner.invoke(cli, ["close", hash1, hash2, "--yes"])
            assert result.exit_code == 0
            assert "Closed 1 issue(s)" in result.output
            assert "Skipped 1 issue(s)" in result.output

    def test_close_error_on_id_and_filter(self, cli_runner):
        """Test that providing both IDs and filters causes error."""
        with in_temp_tissue_repo(cli_runner) as root:
            cli_runner.invoke(cli, ["label", "create", "bug"])
            result = cli_runner.invoke(
                cli, ["create", "--title", "Issue", "--body", "desc", "--label", "bug"]
            )
            hash = extract_short_hash(result.output)

            # Try to use both ID and filter
            result = cli_runner.invoke(cli, ["close", hash, "--label", "bug", "--yes"])
            assert result.exit_code != 0
            assert "Cannot use both" in result.output


class TestBulkEdit:
    """Tests for bulk edit operations."""

    @pytest.fixture
    def cli_runner(self):
        return CliRunner()

    def test_edit_multiple_add_label(self, cli_runner):
        """Test adding label to multiple issues."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create label
            cli_runner.invoke(cli, ["label", "create", "urgent"])

            # Create issues
            hashes = []
            for i in range(3):
                result = cli_runner.invoke(
                    cli, ["create", "--title", f"Issue {i}", "--body", "desc"]
                )
                hashes.append(extract_short_hash(result.output))

            # Add label to all
            result = cli_runner.invoke(
                cli, ["edit"] + hashes + ["--add-label", "urgent", "--yes"]
            )
            assert result.exit_code == 0
            assert "Edited 3 issue(s)" in result.output

            # Verify label was added
            for hash in hashes:
                result = cli_runner.invoke(cli, ["view", hash, "--json"])
                issue_data = json.loads(result.output)
                assert "urgent" in issue_data["labels"]

    def test_edit_multiple_set_milestone(self, cli_runner):
        """Test setting milestone on multiple issues."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create milestone
            cli_runner.invoke(cli, ["milestone", "create", "v2.0"])

            # Create issues
            hashes = []
            for i in range(2):
                result = cli_runner.invoke(
                    cli, ["create", "--title", f"Issue {i}", "--body", "desc"]
                )
                hashes.append(extract_short_hash(result.output))

            # Set milestone on all
            result = cli_runner.invoke(
                cli, ["edit"] + hashes + ["--milestone", "v2.0", "--yes"]
            )
            assert result.exit_code == 0

            # Verify milestone was set
            for hash in hashes:
                result = cli_runner.invoke(cli, ["view", hash, "--json"])
                issue_data = json.loads(result.output)
                assert issue_data["milestone"] == "v2.0"

    def test_edit_title_single_only(self, cli_runner):
        """Test that --title only works with single issue."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create issues
            hashes = []
            for i in range(2):
                result = cli_runner.invoke(
                    cli, ["create", "--title", f"Issue {i}", "--body", "desc"]
                )
                hashes.append(extract_short_hash(result.output))

            # Try to edit title on multiple issues
            result = cli_runner.invoke(
                cli, ["edit"] + hashes + ["--title", "New Title"]
            )
            assert result.exit_code != 0
            # Output may have line breaks, normalize whitespace
            output_normalized = " ".join(result.output.split())
            assert "single issue" in output_normalized

    def test_edit_filter_based(self, cli_runner):
        """Test editing issues using filter selection."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create labels
            cli_runner.invoke(cli, ["label", "create", "bug"])
            cli_runner.invoke(cli, ["label", "create", "reviewed"])

            # Create issues
            for i in range(2):
                cli_runner.invoke(
                    cli, ["create", "--title", f"Bug {i}", "--body", "desc", "--label", "bug"]
                )
            cli_runner.invoke(
                cli, ["create", "--title", "Feature", "--body", "desc"]
            )

            # Add 'reviewed' label to all bugs
            result = cli_runner.invoke(
                cli, ["edit", "--select-label", "bug", "--add-label", "reviewed", "--yes"]
            )
            assert result.exit_code == 0
            assert "Edited 2 issue(s)" in result.output


class TestBulkReopen:
    """Tests for bulk reopen operations."""

    @pytest.fixture
    def cli_runner(self):
        return CliRunner()

    def test_reopen_multiple_issues(self, cli_runner):
        """Test reopening multiple issues."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create and close issues
            hashes = []
            for i in range(3):
                result = cli_runner.invoke(
                    cli, ["create", "--title", f"Issue {i}", "--body", "desc"]
                )
                hash = extract_short_hash(result.output)
                hashes.append(hash)
                cli_runner.invoke(cli, ["close", hash])

            # Reopen all
            result = cli_runner.invoke(cli, ["reopen"] + hashes + ["--yes"])
            assert result.exit_code == 0
            assert "Reopened 3 issue(s)" in result.output

            # Verify all are open
            for hash in hashes:
                result = cli_runner.invoke(cli, ["view", hash, "--json"])
                issue_data = json.loads(result.output)
                assert issue_data["status"] == "open"

    def test_reopen_already_open_skipped(self, cli_runner):
        """Test that already open issues are skipped."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create open issue
            result = cli_runner.invoke(cli, ["create", "--title", "Open Issue", "--body", "desc"])
            open_hash = extract_short_hash(result.output)

            # Create and close issue
            result = cli_runner.invoke(cli, ["create", "--title", "Closed Issue", "--body", "desc"])
            closed_hash = extract_short_hash(result.output)
            cli_runner.invoke(cli, ["close", closed_hash])

            # Reopen both
            result = cli_runner.invoke(cli, ["reopen", open_hash, closed_hash, "--yes"])
            assert result.exit_code == 0
            assert "Reopened 1 issue(s)" in result.output
            assert "Skipped 1 issue(s)" in result.output


class TestBulkDelete:
    """Tests for bulk delete operations."""

    @pytest.fixture
    def cli_runner(self):
        return CliRunner()

    def test_delete_requires_force(self, cli_runner):
        """Test that delete requires --force."""
        with in_temp_tissue_repo(cli_runner) as root:
            result = cli_runner.invoke(cli, ["create", "--title", "Issue", "--body", "desc"])
            hash = extract_short_hash(result.output)

            # Try to delete without --force
            result = cli_runner.invoke(cli, ["delete", hash, "--yes"])
            assert result.exit_code != 0
            assert "--force" in result.output

    def test_delete_single_issue(self, cli_runner):
        """Test deleting a single issue."""
        with in_temp_tissue_repo(cli_runner) as root:
            result = cli_runner.invoke(cli, ["create", "--title", "Issue", "--body", "desc"])
            hash = extract_short_hash(result.output)

            # Delete with --force
            result = cli_runner.invoke(cli, ["delete", hash, "--force", "--yes"])
            assert result.exit_code == 0
            assert "Deleted 1 issue(s)" in result.output

            # Verify issue is gone
            result = cli_runner.invoke(cli, ["view", hash])
            assert result.exit_code != 0

    def test_delete_multiple_issues(self, cli_runner):
        """Test deleting multiple issues."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create issues
            hashes = []
            for i in range(3):
                result = cli_runner.invoke(
                    cli, ["create", "--title", f"Issue {i}", "--body", "desc"]
                )
                hashes.append(extract_short_hash(result.output))

            # Delete all
            result = cli_runner.invoke(cli, ["delete"] + hashes + ["--force", "--yes"])
            assert result.exit_code == 0
            assert "Deleted 3 issue(s)" in result.output

            # Verify all are gone
            files = find_all_issue_files(root / ".tissue")
            assert len(files) == 0

    def test_delete_filter_based(self, cli_runner):
        """Test deleting issues using filter selection."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create label
            cli_runner.invoke(cli, ["label", "create", "stale"])

            # Create issues
            for i in range(2):
                cli_runner.invoke(
                    cli, ["create", "--title", f"Stale {i}", "--body", "desc", "--label", "stale"]
                )
            result = cli_runner.invoke(
                cli, ["create", "--title", "Active", "--body", "desc"]
            )
            active_hash = extract_short_hash(result.output)

            # Delete stale issues
            result = cli_runner.invoke(
                cli, ["delete", "--select-label", "stale", "--force", "--yes"]
            )
            assert result.exit_code == 0
            assert "Deleted 2 issue(s)" in result.output

            # Verify active issue still exists
            result = cli_runner.invoke(cli, ["view", active_hash, "--json"])
            assert result.exit_code == 0


class TestBulkErrorHandling:
    """Tests for error handling in bulk operations."""

    @pytest.fixture
    def cli_runner(self):
        return CliRunner()

    def test_not_found_issues_abort(self, cli_runner):
        """Test that not found issues abort the operation."""
        with in_temp_tissue_repo(cli_runner) as root:
            result = cli_runner.invoke(cli, ["create", "--title", "Issue", "--body", "desc"])
            hash = extract_short_hash(result.output)

            # Try to close with invalid ID
            result = cli_runner.invoke(cli, ["close", hash, "invalid123", "--yes"])
            assert result.exit_code != 0
            assert "not found" in result.output.lower()

    def test_no_selection_error(self, cli_runner):
        """Test that no selection shows error."""
        with in_temp_tissue_repo(cli_runner) as root:
            result = cli_runner.invoke(cli, ["close"])
            assert result.exit_code != 0
            assert "Provide issue IDs" in result.output or "filter options" in result.output
