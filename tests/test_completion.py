"""Tests for shell completion functionality."""

import json
import os
import tempfile
from pathlib import Path

import pytest
from click.testing import CliRunner

from tissue.cli.completion import (
    complete_issue_ids,
    complete_labels,
    complete_milestones,
)
from tissue.cli.main import cli


@pytest.fixture
def tissue_repo() -> Path:
    """Create a temporary tissue repository with sample data."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tissue_dir = Path(tmpdir) / ".tissue"
        tissue_dir.mkdir()
        (tissue_dir / "issues").mkdir()

        # Create sample issues
        issue1 = {
            "id": "abcd1234" + "x" * 56,
            "title": "Fix authentication bug",
            "body": "Description",
            "status": "open",
            "author": "test@example.com",
            "labels": ["bug"],
            "milestone": "v1.0",
            "assignees": [],
            "created_at": "2025-01-01T00:00:00Z",
            "updated_at": "2025-01-01T00:00:00Z",
            "closed_at": None,
            "comments": [],
        }
        issue2 = {
            "id": "efgh5678" + "y" * 56,
            "title": "Add search feature",
            "body": "Description",
            "status": "open",
            "author": "test@example.com",
            "labels": ["enhancement"],
            "milestone": "v2.0",
            "assignees": [],
            "created_at": "2025-01-02T00:00:00Z",
            "updated_at": "2025-01-02T00:00:00Z",
            "closed_at": None,
            "comments": [],
        }

        (tissue_dir / "issues" / f"{issue1['id']}.json").write_text(json.dumps(issue1))
        (tissue_dir / "issues" / f"{issue2['id']}.json").write_text(json.dumps(issue2))

        # Create sample labels
        labels = [
            {"name": "bug", "description": "Something broken", "color": "#ff0000"},
            {"name": "enhancement", "description": "New feature", "color": "#00ff00"},
            {"name": "documentation", "description": "Docs update", "color": "#0000ff"},
        ]
        (tissue_dir / "labels.json").write_text(json.dumps(labels))

        # Create sample milestones
        milestones = [
            {"name": "v1.0", "title": "Version 1.0", "status": "open"},
            {"name": "v2.0", "title": "Version 2.0", "status": "open"},
        ]
        (tissue_dir / "milestones.json").write_text(json.dumps(milestones))

        # Create config
        config = {"author": "test@example.com", "tissue_dir": str(tissue_dir)}
        (tissue_dir / "config.json").write_text(json.dumps(config))

        yield tissue_dir


class TestCompletionCommand:
    """Tests for the completion command."""

    def test_completion_bash(self) -> None:
        """Test generating bash completion script."""
        runner = CliRunner()
        result = runner.invoke(cli, ["completion", "bash"])

        assert result.exit_code == 0
        assert "_TISSUE_COMPLETE" in result.output
        assert "complete -o default" in result.output
        assert "bash" in result.output.lower()

    def test_completion_zsh(self) -> None:
        """Test generating zsh completion script."""
        runner = CliRunner()
        result = runner.invoke(cli, ["completion", "zsh"])

        assert result.exit_code == 0
        assert "compdef" in result.output
        assert "_tissue_completion" in result.output

    def test_completion_fish(self) -> None:
        """Test generating fish completion script."""
        runner = CliRunner()
        result = runner.invoke(cli, ["completion", "fish"])

        assert result.exit_code == 0
        assert "complete" in result.output
        assert "tissue" in result.output

    def test_completion_invalid_shell(self) -> None:
        """Test invalid shell argument."""
        runner = CliRunner()
        result = runner.invoke(cli, ["completion", "invalid"])

        assert result.exit_code != 0


class TestCompleteIssueIds:
    """Tests for issue ID completion."""

    def test_complete_issue_ids(self, tissue_repo: Path) -> None:
        """Test completing issue IDs."""
        # Change to repo directory
        old_cwd = os.getcwd()
        try:
            os.chdir(tissue_repo.parent)
            completions = complete_issue_ids(None, None, "")  # type: ignore[arg-type]

            assert len(completions) == 2
            values = [c.value for c in completions]
            assert "abcd1234" in values
            assert "efgh5678" in values
        finally:
            os.chdir(old_cwd)

    def test_complete_issue_ids_with_prefix(self, tissue_repo: Path) -> None:
        """Test completing issue IDs with a prefix."""
        old_cwd = os.getcwd()
        try:
            os.chdir(tissue_repo.parent)
            completions = complete_issue_ids(None, None, "abcd")  # type: ignore[arg-type]

            assert len(completions) == 1
            assert completions[0].value == "abcd1234"
        finally:
            os.chdir(old_cwd)

    def test_complete_issue_ids_no_match(self, tissue_repo: Path) -> None:
        """Test completing issue IDs with no matches."""
        old_cwd = os.getcwd()
        try:
            os.chdir(tissue_repo.parent)
            completions = complete_issue_ids(None, None, "xyz")  # type: ignore[arg-type]

            assert len(completions) == 0
        finally:
            os.chdir(old_cwd)

    def test_complete_issue_ids_no_tissue_dir(self) -> None:
        """Test completing issue IDs outside tissue repo."""
        with tempfile.TemporaryDirectory() as tmpdir:
            old_cwd = os.getcwd()
            try:
                os.chdir(tmpdir)
                completions = complete_issue_ids(None, None, "")  # type: ignore[arg-type]

                assert len(completions) == 0
            finally:
                os.chdir(old_cwd)


class TestCompleteLabels:
    """Tests for label completion."""

    def test_complete_labels(self, tissue_repo: Path) -> None:
        """Test completing labels."""
        old_cwd = os.getcwd()
        try:
            os.chdir(tissue_repo.parent)
            completions = complete_labels(None, None, "")  # type: ignore[arg-type]

            assert len(completions) == 3
            values = [c.value for c in completions]
            assert "bug" in values
            assert "enhancement" in values
            assert "documentation" in values
        finally:
            os.chdir(old_cwd)

    def test_complete_labels_with_prefix(self, tissue_repo: Path) -> None:
        """Test completing labels with a prefix."""
        old_cwd = os.getcwd()
        try:
            os.chdir(tissue_repo.parent)
            completions = complete_labels(None, None, "bug")  # type: ignore[arg-type]

            assert len(completions) == 1
            assert completions[0].value == "bug"
        finally:
            os.chdir(old_cwd)

    def test_complete_labels_case_insensitive(self, tissue_repo: Path) -> None:
        """Test label completion is case insensitive."""
        old_cwd = os.getcwd()
        try:
            os.chdir(tissue_repo.parent)
            completions = complete_labels(None, None, "BUG")  # type: ignore[arg-type]

            assert len(completions) == 1
            assert completions[0].value == "bug"
        finally:
            os.chdir(old_cwd)

    def test_complete_labels_no_tissue_dir(self) -> None:
        """Test completing labels outside tissue repo."""
        with tempfile.TemporaryDirectory() as tmpdir:
            old_cwd = os.getcwd()
            try:
                os.chdir(tmpdir)
                completions = complete_labels(None, None, "")  # type: ignore[arg-type]

                assert len(completions) == 0
            finally:
                os.chdir(old_cwd)


class TestCompleteMilestones:
    """Tests for milestone completion."""

    def test_complete_milestones(self, tissue_repo: Path) -> None:
        """Test completing milestones."""
        old_cwd = os.getcwd()
        try:
            os.chdir(tissue_repo.parent)
            completions = complete_milestones(None, None, "")  # type: ignore[arg-type]

            assert len(completions) == 2
            values = [c.value for c in completions]
            assert "v1.0" in values
            assert "v2.0" in values
        finally:
            os.chdir(old_cwd)

    def test_complete_milestones_with_prefix(self, tissue_repo: Path) -> None:
        """Test completing milestones with a prefix."""
        old_cwd = os.getcwd()
        try:
            os.chdir(tissue_repo.parent)
            completions = complete_milestones(None, None, "v1")  # type: ignore[arg-type]

            assert len(completions) == 1
            assert completions[0].value == "v1.0"
        finally:
            os.chdir(old_cwd)

    def test_complete_milestones_no_tissue_dir(self) -> None:
        """Test completing milestones outside tissue repo."""
        with tempfile.TemporaryDirectory() as tmpdir:
            old_cwd = os.getcwd()
            try:
                os.chdir(tmpdir)
                completions = complete_milestones(None, None, "")  # type: ignore[arg-type]

                assert len(completions) == 0
            finally:
                os.chdir(old_cwd)


class TestCompletionIntegration:
    """Integration tests for shell completion."""

    def test_completion_command_accessible(self) -> None:
        """Test that completion command is accessible."""
        runner = CliRunner()
        result = runner.invoke(cli, ["completion", "--help"])

        assert result.exit_code == 0
        assert "Generate shell completion script" in result.output

    def test_all_shells_generate_scripts(self) -> None:
        """Test that all supported shells generate valid scripts."""
        runner = CliRunner()

        for shell in ["bash", "zsh", "fish"]:
            result = runner.invoke(cli, ["completion", shell])
            assert result.exit_code == 0
            assert len(result.output) > 100  # Script should have content
