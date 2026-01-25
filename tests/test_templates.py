"""Tests for template functionality."""

import os
import tempfile
from contextlib import contextmanager
from pathlib import Path

import pytest
from click.testing import CliRunner

from tissue.cli.main import cli
from tissue.models.template import Template
from tissue.storage.template import (
    TemplateStorage,
    parse_template,
    serialize_template,
)


@pytest.fixture
def temp_tissue_dir():
    """Create a temporary tissue directory with proper structure."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tissue_dir = Path(tmpdir)
        (tissue_dir / "issues").mkdir()
        (tissue_dir / "templates").mkdir()
        (tissue_dir / "labels.json").write_text("[]")
        (tissue_dir / "milestones.json").write_text("[]")
        (tissue_dir / "config.json").write_text(
            '{"author": "test@example.com", "tissue_dir": "' + str(tissue_dir) + '"}'
        )
        yield tissue_dir


@pytest.fixture
def runner():
    """Create a CLI test runner."""
    return CliRunner()


@contextmanager
def in_temp_tissue_repo(cli_runner: CliRunner):
    """Context manager that creates a temp tissue repo and changes to it."""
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


class TestTemplateModel:
    """Test Template model."""

    def test_create_template(self):
        """Test creating a template with all fields."""
        template = Template(
            name="bug-report",
            labels=["bug"],
            assignees=["dev@example.com"],
            milestone="v1.0",
            title_prefix="[Bug] ",
            body="## Description\n\nDescribe the bug.",
        )

        assert template.name == "bug-report"
        assert template.labels == ["bug"]
        assert template.assignees == ["dev@example.com"]
        assert template.milestone == "v1.0"
        assert template.title_prefix == "[Bug] "
        assert "Description" in template.body

    def test_template_defaults(self):
        """Test template with minimal fields."""
        template = Template(name="simple")

        assert template.name == "simple"
        assert template.labels == []
        assert template.assignees == []
        assert template.milestone is None
        assert template.title_prefix == ""
        assert template.body == ""

    def test_template_requires_name(self):
        """Test that template requires a name."""
        with pytest.raises(ValueError):
            Template(name="")


class TestTemplateParsing:
    """Test template parsing from markdown with YAML frontmatter."""

    def test_parse_with_frontmatter(self):
        """Test parsing template with YAML frontmatter."""
        content = """---
labels: [bug, critical]
assignees: [dev@example.com]
milestone: v1.0
title_prefix: "[Bug] "
---

## Description

Describe the bug here.
"""
        template = parse_template(content, "bug-report")

        assert template.name == "bug-report"
        assert template.labels == ["bug", "critical"]
        assert template.assignees == ["dev@example.com"]
        assert template.milestone == "v1.0"
        assert template.title_prefix == "[Bug] "
        assert "Describe the bug" in template.body

    def test_parse_without_frontmatter(self):
        """Test parsing template without frontmatter."""
        content = "## Simple Template\n\nJust some content."

        template = parse_template(content, "simple")

        assert template.name == "simple"
        assert template.labels == []
        assert template.milestone is None
        assert "Simple Template" in template.body

    def test_parse_empty_frontmatter(self):
        """Test parsing template with empty frontmatter."""
        content = """---
---

Body content here."""

        template = parse_template(content, "empty-fm")

        assert template.name == "empty-fm"
        assert template.labels == []
        assert "Body content" in template.body

    def test_parse_partial_frontmatter(self):
        """Test parsing template with partial frontmatter."""
        content = """---
labels: [enhancement]
---

Feature request body."""

        template = parse_template(content, "feature")

        assert template.labels == ["enhancement"]
        assert template.assignees == []
        assert template.milestone is None


class TestTemplateSerialization:
    """Test template serialization to markdown."""

    def test_serialize_with_frontmatter(self):
        """Test serializing template with all fields."""
        template = Template(
            name="bug-report",
            labels=["bug"],
            assignees=["dev@example.com"],
            milestone="v1.0",
            title_prefix="[Bug] ",
            body="## Description\n\nBug details.",
        )

        content = serialize_template(template)

        assert "---" in content
        assert "labels:" in content
        assert "- bug" in content
        assert "milestone: v1.0" in content
        assert "## Description" in content

    def test_serialize_minimal(self):
        """Test serializing template with no frontmatter fields."""
        template = Template(name="simple", body="Just content.")

        content = serialize_template(template)

        # Should not have frontmatter if no fields set
        assert content == "Just content."

    def test_roundtrip(self):
        """Test parse -> serialize -> parse roundtrip."""
        original = Template(
            name="test",
            labels=["bug", "urgent"],
            milestone="v2.0",
            body="Test body content.",
        )

        serialized = serialize_template(original)
        parsed = parse_template(serialized, "test")

        assert parsed.labels == original.labels
        assert parsed.milestone == original.milestone
        assert parsed.body == original.body


class TestTemplateStorage:
    """Test TemplateStorage."""

    def test_save_and_load(self, temp_tissue_dir):
        """Test saving and loading a template."""
        storage = TemplateStorage(temp_tissue_dir)

        template = Template(
            name="bug-report",
            labels=["bug"],
            body="Bug template body.",
        )

        storage.save(template)
        loaded = storage.load("bug-report")

        assert loaded is not None
        assert loaded.name == "bug-report"
        assert loaded.labels == ["bug"]
        assert "Bug template body" in loaded.body

    def test_load_nonexistent(self, temp_tissue_dir):
        """Test loading a nonexistent template."""
        storage = TemplateStorage(temp_tissue_dir)

        result = storage.load("nonexistent")

        assert result is None

    def test_exists(self, temp_tissue_dir):
        """Test template existence check."""
        storage = TemplateStorage(temp_tissue_dir)

        assert not storage.exists("test")

        storage.save(Template(name="test", body="Test"))

        assert storage.exists("test")

    def test_delete(self, temp_tissue_dir):
        """Test deleting a template."""
        storage = TemplateStorage(temp_tissue_dir)
        storage.save(Template(name="delete-me", body="To delete"))

        assert storage.exists("delete-me")

        result = storage.delete("delete-me")

        assert result is True
        assert not storage.exists("delete-me")

    def test_delete_nonexistent(self, temp_tissue_dir):
        """Test deleting a nonexistent template."""
        storage = TemplateStorage(temp_tissue_dir)

        result = storage.delete("nonexistent")

        assert result is False

    def test_list_all(self, temp_tissue_dir):
        """Test listing all templates."""
        storage = TemplateStorage(temp_tissue_dir)

        storage.save(Template(name="alpha", body="Alpha"))
        storage.save(Template(name="beta", body="Beta"))
        storage.save(Template(name="gamma", body="Gamma"))

        templates = storage.list_all()

        assert len(templates) == 3
        names = [t.name for t in templates]
        assert "alpha" in names
        assert "beta" in names
        assert "gamma" in names

    def test_list_names(self, temp_tissue_dir):
        """Test listing template names."""
        storage = TemplateStorage(temp_tissue_dir)

        storage.save(Template(name="first", body="1"))
        storage.save(Template(name="second", body="2"))

        names = storage.list_names()

        assert names == ["first", "second"]

    def test_list_empty(self, temp_tissue_dir):
        """Test listing when no templates exist."""
        storage = TemplateStorage(temp_tissue_dir)

        assert storage.list_all() == []
        assert storage.list_names() == []


class TestTemplateCLI:
    """Test template CLI commands."""

    def test_template_list_empty(self, runner):
        """Test listing templates when none exist."""
        with in_temp_tissue_repo(runner):
            result = runner.invoke(cli, ["template", "list"])
            assert result.exit_code == 0
            assert "No templates found" in result.output

    def test_template_create_and_list(self, runner):
        """Test creating and listing templates."""
        with in_temp_tissue_repo(runner):
            # Create a template
            result = runner.invoke(
                cli,
                [
                    "template",
                    "create",
                    "bug-report",
                    "--label",
                    "bug",
                    "--title-prefix",
                    "[Bug] ",
                    "--body",
                    "Bug description here.",
                ],
            )
            assert result.exit_code == 0
            assert "Created template 'bug-report'" in result.output

            # List templates
            result = runner.invoke(cli, ["template", "list"])
            assert result.exit_code == 0
            assert "bug-report" in result.output

    def test_template_show(self, runner):
        """Test showing template details."""
        with in_temp_tissue_repo(runner):
            # Create a template
            runner.invoke(
                cli,
                [
                    "template",
                    "create",
                    "feature",
                    "--label",
                    "enhancement",
                    "--milestone",
                    "v2.0",
                    "--body",
                    "Feature body.",
                ],
            )

            # Show template
            result = runner.invoke(cli, ["template", "show", "feature"])
            assert result.exit_code == 0
            assert "Template: feature" in result.output
            assert "enhancement" in result.output
            assert "v2.0" in result.output

    def test_template_delete(self, runner):
        """Test deleting a template."""
        with in_temp_tissue_repo(runner):
            # Create and delete
            runner.invoke(cli, ["template", "create", "temp", "--body", "Temp"])
            result = runner.invoke(cli, ["template", "delete", "temp", "--force"])

            assert result.exit_code == 0
            assert "Deleted template 'temp'" in result.output

    def test_template_json_output(self, runner):
        """Test JSON output for templates."""
        import json

        with in_temp_tissue_repo(runner):
            # Create a template
            runner.invoke(
                cli,
                ["template", "create", "json-test", "--label", "test", "--body", "JSON body"],
            )

            # List with JSON output
            result = runner.invoke(cli, ["template", "list", "--json"])
            assert result.exit_code == 0

            data = json.loads(result.output)
            assert len(data) == 1
            assert data[0]["name"] == "json-test"
            assert data[0]["labels"] == ["test"]


class TestIssueCreateWithTemplate:
    """Test creating issues with templates."""

    def test_create_issue_with_template(self, runner):
        """Test creating an issue using a template."""
        with in_temp_tissue_repo(runner):
            # Create a label first
            runner.invoke(cli, ["label", "create", "bug", "--color", "#ff0000"])

            # Create a template
            runner.invoke(
                cli,
                [
                    "template",
                    "create",
                    "bug-report",
                    "--label",
                    "bug",
                    "--title-prefix",
                    "[Bug] ",
                    "--body",
                    "Bug template body.",
                ],
            )

            # Create issue with template
            result = runner.invoke(
                cli,
                [
                    "create",
                    "--template",
                    "bug-report",
                    "--title",
                    "Test bug",
                    "--body",
                    "This is a test bug.",
                ],
            )

            assert result.exit_code == 0
            assert "[Bug] Test bug" in result.output

    def test_template_applies_labels(self, runner):
        """Test that template labels are applied to issue."""
        import json

        with in_temp_tissue_repo(runner):
            # Create labels
            runner.invoke(cli, ["label", "create", "bug", "--color", "#ff0000"])
            runner.invoke(cli, ["label", "create", "urgent", "--color", "#ff00ff"])

            # Create a template with multiple labels
            runner.invoke(
                cli,
                [
                    "template",
                    "create",
                    "urgent-bug",
                    "--label",
                    "bug",
                    "--label",
                    "urgent",
                    "--body",
                    "Urgent bug.",
                ],
            )

            # Create issue
            result = runner.invoke(
                cli,
                [
                    "create",
                    "--template",
                    "urgent-bug",
                    "--title",
                    "Critical issue",
                    "--body",
                    "Critical bug description.",
                ],
            )

            assert result.exit_code == 0

            # List issues and verify labels
            result = runner.invoke(cli, ["list", "--json"])
            issues = json.loads(result.output)
            assert len(issues) >= 1

            # Find our issue
            issue = next((i for i in issues if "Critical issue" in i["title"]), None)
            assert issue is not None
            assert "bug" in issue["labels"]
            assert "urgent" in issue["labels"]

    def test_user_labels_combined_with_template(self, runner):
        """Test that user-provided labels are combined with template labels."""
        import json

        with in_temp_tissue_repo(runner):
            # Create labels
            runner.invoke(cli, ["label", "create", "bug", "--color", "#ff0000"])
            runner.invoke(cli, ["label", "create", "extra", "--color", "#00ff00"])

            # Create a template with one label
            runner.invoke(
                cli,
                ["template", "create", "simple-bug", "--label", "bug", "--body", "Simple bug."],
            )

            # Create issue with additional label
            result = runner.invoke(
                cli,
                [
                    "create",
                    "--template",
                    "simple-bug",
                    "--title",
                    "Bug with extra",
                    "--label",
                    "extra",
                    "--body",
                    "Bug with extra label.",
                ],
            )

            assert result.exit_code == 0

            # List issues and verify both labels are present
            result = runner.invoke(cli, ["list", "--json"])
            issues = json.loads(result.output)

            issue = next((i for i in issues if "Bug with extra" in i["title"]), None)
            assert issue is not None
            assert "bug" in issue["labels"]
            assert "extra" in issue["labels"]

    def test_nonexistent_template_error(self, runner):
        """Test error when using nonexistent template."""
        with in_temp_tissue_repo(runner):
            result = runner.invoke(
                cli,
                ["create", "--template", "nonexistent", "--title", "Test", "--body", "Test"],
            )

            assert result.exit_code == 1
            assert "not found" in result.output


class TestTemplateEdit:
    """Test template editing."""

    def test_edit_add_label(self, runner):
        """Test adding a label to a template."""
        import json

        with in_temp_tissue_repo(runner):
            # Create template
            runner.invoke(cli, ["template", "create", "editable", "--body", "Original"])

            # Edit to add label
            result = runner.invoke(
                cli,
                ["template", "edit", "editable", "--add-label", "new-label"],
            )

            assert result.exit_code == 0

            # Verify
            result = runner.invoke(cli, ["template", "show", "editable", "--json"])
            data = json.loads(result.output)
            assert "new-label" in data["labels"]

    def test_edit_rename(self, runner):
        """Test renaming a template."""
        with in_temp_tissue_repo(runner):
            # Create template
            runner.invoke(cli, ["template", "create", "old-name", "--body", "Content"])

            # Rename
            result = runner.invoke(
                cli,
                ["template", "edit", "old-name", "--new-name", "new-name"],
            )

            assert result.exit_code == 0

            # Verify old name doesn't exist, new name does
            result = runner.invoke(cli, ["template", "show", "old-name"])
            assert result.exit_code == 1

            result = runner.invoke(cli, ["template", "show", "new-name"])
            assert result.exit_code == 0
