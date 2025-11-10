"""Integration tests for CLI commands."""

import json
import os
from contextlib import contextmanager
from pathlib import Path

import pytest

from tissue.cli.main import cli


@contextmanager
def in_temp_tissue_repo(cli_runner):
    """Context manager that creates a temp tissue repo and changes to it."""
    import tempfile

    with tempfile.TemporaryDirectory() as tmpdir:
        old_cwd = os.getcwd()
        try:
            os.chdir(tmpdir)
            # Initialize tissue
            result = cli_runner.invoke(
                cli,
                ["init", "--author", "test@example.com", "--tissue-dir", ".tissue"],
            )
            assert result.exit_code == 0, f"Init failed: {result.output}"
            yield Path(tmpdir)
        finally:
            os.chdir(old_cwd)


class TestInitCommand:
    """Test the init command."""

    def test_init_creates_tissue_directory(self, cli_runner):
        """Test that init creates .tissue directory structure."""
        import tempfile

        with tempfile.TemporaryDirectory() as tmpdir:
            tissue_path = Path(tmpdir) / ".tissue"
            old_cwd = os.getcwd()
            try:
                os.chdir(tmpdir)
                result = cli_runner.invoke(
                    cli,
                    ["init", "--author", "test@example.com", "--tissue-dir", ".tissue"],
                )

                assert result.exit_code == 0, f"Init failed: {result.output}"
                assert tissue_path.exists()
                assert (tissue_path / "issues").exists()
                assert (tissue_path / "config.json").exists()
                assert (tissue_path / "labels.json").exists()
                assert (tissue_path / "milestones.json").exists()
            finally:
                os.chdir(old_cwd)

    def test_init_with_existing_directory_prompts(self, cli_runner):
        """Test that init prompts when directory exists."""
        with in_temp_tissue_repo(cli_runner) as root:
            result = cli_runner.invoke(
                cli,
                ["init", "--author", "test@example.com", "--tissue-dir", ".tissue"],
                input="n\n",  # Don't reinitialize
            )

            assert result.exit_code == 0
            assert "already exists" in result.output


class TestIssueLifecycle:
    """Test complete issue lifecycle operations."""

    def test_create_issue(self, cli_runner):
        """Test creating a new issue."""
        with in_temp_tissue_repo(cli_runner) as root:
            result = cli_runner.invoke(
                cli,
                ["create", "--title", "Test Issue", "--body", "This is a test issue"],
            )

            assert result.exit_code == 0, f"Create failed: {result.output}"
            assert "Created issue #1" in result.output

            # Verify issue file exists
            issue_file = root / ".tissue" / "issues" / "1.json"
            assert issue_file.exists()

            # Verify issue contents
            issue_data = json.loads(issue_file.read_text())
            assert issue_data["title"] == "Test Issue"
            assert issue_data["body"] == "This is a test issue"
            assert issue_data["status"] == "open"

    def test_list_issues(self, cli_runner):
        """Test listing issues."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create a few issues
            cli_runner.invoke(cli, ["create", "--title", "Issue 1"])
            cli_runner.invoke(cli, ["create", "--title", "Issue 2"])

            # List issues
            result = cli_runner.invoke(cli, ["list"])

            assert result.exit_code == 0, f"List failed: {result.output}"
            assert "Issue 1" in result.output
            assert "Issue 2" in result.output

    def test_view_issue(self, cli_runner):
        """Test viewing issue details."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create an issue
            cli_runner.invoke(
                cli,
                ["create", "--title", "Test Issue", "--body", "Detailed description"],
            )

            # View the issue
            result = cli_runner.invoke(cli, ["view", "1"])

            assert result.exit_code == 0, f"View failed: {result.output}"
            assert "Test Issue" in result.output
            assert "Detailed description" in result.output

    def test_edit_issue(self, cli_runner):
        """Test editing issue title and body."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create an issue
            cli_runner.invoke(cli, ["create", "--title", "Old Title"])

            # Edit the title
            result = cli_runner.invoke(cli, ["edit", "1", "--title", "New Title"])

            assert result.exit_code == 0, f"Edit failed: {result.output}"
            assert "Updated issue #1" in result.output

            # Verify the change
            issue_file = root / ".tissue" / "issues" / "1.json"
            issue_data = json.loads(issue_file.read_text())
            assert issue_data["title"] == "New Title"

            # Edit the body
            result = cli_runner.invoke(cli, ["edit", "1", "--body", "New body content"])

            assert result.exit_code == 0, f"Edit failed: {result.output}"

            # Verify the change
            issue_data = json.loads(issue_file.read_text())
            assert issue_data["body"] == "New body content"

    def test_close_and_reopen_issue(self, cli_runner):
        """Test closing and reopening an issue."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create an issue
            cli_runner.invoke(cli, ["create", "--title", "Test Issue"])

            # Close the issue
            result = cli_runner.invoke(cli, ["close", "1"])

            assert result.exit_code == 0, f"Close failed: {result.output}"
            assert "Closed issue #1" in result.output

            # Verify status
            issue_file = root / ".tissue" / "issues" / "1.json"
            issue_data = json.loads(issue_file.read_text())
            assert issue_data["status"] == "closed"

            # Reopen the issue
            result = cli_runner.invoke(cli, ["reopen", "1"])

            assert result.exit_code == 0, f"Reopen failed: {result.output}"
            assert "Reopened issue #1" in result.output

            # Verify status
            issue_data = json.loads(issue_file.read_text())
            assert issue_data["status"] == "open"

    def test_comment_on_issue(self, cli_runner):
        """Test adding a comment to an issue."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create an issue
            cli_runner.invoke(cli, ["create", "--title", "Test Issue"])

            # Add a comment
            result = cli_runner.invoke(cli, ["comment", "1", "--body", "This is a comment"])

            assert result.exit_code == 0, f"Comment failed: {result.output}"
            assert "Added comment to issue #1" in result.output

            # Verify comment was added
            issue_file = root / ".tissue" / "issues" / "1.json"
            issue_data = json.loads(issue_file.read_text())
            assert len(issue_data["comments"]) == 1
            assert issue_data["comments"][0]["body"] == "This is a comment"


class TestLabelManagement:
    """Test label management operations."""

    def test_create_and_list_labels(self, cli_runner):
        """Test creating and listing labels."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create labels
            result = cli_runner.invoke(
                cli,
                ["label", "create", "bug", "--description", "Bug reports", "--color", "#ff0000"],
            )

            assert result.exit_code == 0, f"Label create failed: {result.output}"
            assert "Created label 'bug'" in result.output

            # List labels
            result = cli_runner.invoke(cli, ["label", "list"])

            assert result.exit_code == 0, f"Label list failed: {result.output}"
            assert "bug" in result.output

    def test_add_label_to_issue(self, cli_runner):
        """Test adding a label to an issue."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create label and issue
            cli_runner.invoke(cli, ["label", "create", "bug"])
            cli_runner.invoke(cli, ["create", "--title", "Test Issue"])

            # Add label to issue
            result = cli_runner.invoke(cli, ["edit", "1", "--add-label", "bug"])

            assert result.exit_code == 0, f"Add label failed: {result.output}"

            # Verify label was added
            issue_file = root / ".tissue" / "issues" / "1.json"
            issue_data = json.loads(issue_file.read_text())
            assert "bug" in issue_data["labels"]

    def test_filter_by_label(self, cli_runner):
        """Test filtering issues by label."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create label and issues
            cli_runner.invoke(cli, ["label", "create", "bug"])
            cli_runner.invoke(cli, ["create", "--title", "Bug Issue", "--label", "bug"])
            cli_runner.invoke(cli, ["create", "--title", "Regular Issue"])

            # Filter for bug issues
            result = cli_runner.invoke(cli, ["list", "--label", "bug"])

            assert result.exit_code == 0, f"Filter failed: {result.output}"
            assert "Bug Issue" in result.output
            assert "Regular Issue" not in result.output


class TestMilestoneManagement:
    """Test milestone management operations."""

    def test_create_and_list_milestones(self, cli_runner):
        """Test creating and listing milestones."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create milestone
            result = cli_runner.invoke(
                cli,
                ["milestone", "create", "v1.0.0", "--description", "First release"],
            )

            assert result.exit_code == 0, f"Milestone create failed: {result.output}"
            assert "Created milestone 'v1.0.0'" in result.output

            # List milestones
            result = cli_runner.invoke(cli, ["milestone", "list"])

            assert result.exit_code == 0, f"Milestone list failed: {result.output}"
            assert "v1.0.0" in result.output

    def test_add_milestone_to_issue(self, cli_runner):
        """Test adding a milestone to an issue."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create milestone and issue
            cli_runner.invoke(cli, ["milestone", "create", "v1.0.0"])
            cli_runner.invoke(cli, ["create", "--title", "Test Issue"])

            # Add milestone to issue
            result = cli_runner.invoke(cli, ["edit", "1", "--milestone", "v1.0.0"])

            assert result.exit_code == 0, f"Add milestone failed: {result.output}"

            # Verify milestone was added
            issue_file = root / ".tissue" / "issues" / "1.json"
            issue_data = json.loads(issue_file.read_text())
            assert issue_data["milestone"] == "v1.0.0"


class TestFilteringAndSorting:
    """Test filtering and sorting operations."""

    def test_filter_by_status(self, cli_runner):
        """Test filtering issues by status."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create open and closed issues
            cli_runner.invoke(cli, ["create", "--title", "Open Issue"])
            cli_runner.invoke(cli, ["create", "--title", "Closed Issue"])
            cli_runner.invoke(cli, ["close", "2"])

            # Filter for open issues
            result = cli_runner.invoke(cli, ["list", "--status", "open"])

            assert result.exit_code == 0, f"Filter failed: {result.output}"
            assert "Open Issue" in result.output
            assert "Closed Issue" not in result.output

    def test_json_output(self, cli_runner):
        """Test JSON output format."""
        with in_temp_tissue_repo(cli_runner) as root:
            # Create an issue
            cli_runner.invoke(cli, ["create", "--title", "Test Issue"])

            # Get JSON output
            result = cli_runner.invoke(cli, ["list", "--json"])

            assert result.exit_code == 0, f"JSON output failed: {result.output}"

            # Verify it's valid JSON
            data = json.loads(result.output)
            assert isinstance(data, list)
            assert len(data) == 1
            assert data[0]["title"] == "Test Issue"


class TestErrorHandling:
    """Test error handling and validation."""

    def test_view_nonexistent_issue(self, cli_runner):
        """Test viewing a non-existent issue."""
        with in_temp_tissue_repo(cli_runner) as root:
            result = cli_runner.invoke(cli, ["view", "999"])

            assert result.exit_code != 0
            assert "not found" in result.output.lower()

    def test_command_without_init(self, cli_runner):
        """Test running commands without initializing tissue."""
        import tempfile

        with tempfile.TemporaryDirectory() as tmpdir:
            old_cwd = os.getcwd()
            try:
                os.chdir(tmpdir)
                result = cli_runner.invoke(cli, ["list"])

                # Should handle gracefully (either error or empty list)
                assert result.exit_code in [0, 1, 2]
            finally:
                os.chdir(old_cwd)
