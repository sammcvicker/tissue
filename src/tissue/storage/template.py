"""Template storage.

Templates are stored as Markdown files with YAML frontmatter in .tissue/templates/.
"""

import re
from pathlib import Path

import yaml

from tissue.models.template import Template
from tissue.utils.path import find_tissue_dir


class TemplateParseError(Exception):
    """Exception raised when template parsing fails."""

    def __init__(self, message: str, file_path: Path):
        self.file_path = file_path
        super().__init__(f"{message}: {file_path}")


def parse_template(content: str, name: str) -> Template:
    """Parse a template from markdown content with YAML frontmatter.

    Expected format:
    ---
    labels: [bug]
    assignees: []
    milestone: v1.0
    title_prefix: "[Bug] "
    ---
    # Template body content

    Args:
        content: Raw template file content
        name: Template name (filename without extension)

    Returns:
        Parsed Template object

    Raises:
        TemplateParseError: If parsing fails
    """
    # Match YAML frontmatter (between --- delimiters at start of file)
    pattern = r"^---\s*\n(.*?)\n---\s*\n(.*)$"
    match = re.match(pattern, content.strip(), re.DOTALL)

    if match:
        frontmatter_str = match.group(1)
        body = match.group(2).strip()

        try:
            frontmatter = yaml.safe_load(frontmatter_str) or {}
        except yaml.YAMLError as e:
            raise TemplateParseError(f"Invalid YAML frontmatter: {e}", Path(name)) from e
    else:
        # No frontmatter - entire content is the body
        frontmatter = {}
        body = content.strip()

    return Template(
        name=name,
        labels=frontmatter.get("labels", []),
        assignees=frontmatter.get("assignees", []),
        milestone=frontmatter.get("milestone"),
        title_prefix=frontmatter.get("title_prefix", ""),
        body=body,
    )


def serialize_template(template: Template) -> str:
    """Serialize a template to markdown with YAML frontmatter.

    Args:
        template: Template to serialize

    Returns:
        Markdown string with YAML frontmatter
    """
    frontmatter: dict[str, object] = {}

    if template.labels:
        frontmatter["labels"] = template.labels
    if template.assignees:
        frontmatter["assignees"] = template.assignees
    if template.milestone:
        frontmatter["milestone"] = template.milestone
    if template.title_prefix:
        frontmatter["title_prefix"] = template.title_prefix

    if frontmatter:
        yaml_str = yaml.safe_dump(frontmatter, default_flow_style=False, sort_keys=False)
        return f"---\n{yaml_str}---\n\n{template.body}"
    else:
        return template.body


class TemplateStorage:
    """Storage manager for issue templates."""

    def __init__(self, tissue_dir: Path | None = None):
        """Initialize template storage.

        Args:
            tissue_dir: Root tissue directory (if None, searches upwards from cwd)
        """
        if tissue_dir is None:
            tissue_dir = find_tissue_dir()
            if tissue_dir is None:
                raise FileNotFoundError(
                    "No .tissue directory found. Run 'tissue init' to initialize a repository."
                )
        self.tissue_dir = tissue_dir
        self.templates_dir = tissue_dir / "templates"

    def _get_template_path(self, name: str) -> Path:
        """Get the file path for a template."""
        return self.templates_dir / f"{name}.md"

    def ensure_templates_dir(self) -> None:
        """Ensure the templates directory exists."""
        self.templates_dir.mkdir(parents=True, exist_ok=True)

    def exists(self, name: str) -> bool:
        """Check if a template exists.

        Args:
            name: Template name

        Returns:
            True if template exists
        """
        return self._get_template_path(name).exists()

    def load(self, name: str) -> Template | None:
        """Load a template by name.

        Args:
            name: Template name

        Returns:
            Template object if found, None otherwise
        """
        path = self._get_template_path(name)
        if not path.exists():
            return None

        try:
            content = path.read_text()
            return parse_template(content, name)
        except Exception:
            return None

    def save(self, template: Template) -> None:
        """Save a template.

        Args:
            template: Template to save
        """
        self.ensure_templates_dir()
        path = self._get_template_path(template.name)
        content = serialize_template(template)
        path.write_text(content)

    def delete(self, name: str) -> bool:
        """Delete a template.

        Args:
            name: Template name

        Returns:
            True if deleted, False if not found
        """
        path = self._get_template_path(name)
        if path.exists():
            path.unlink()
            return True
        return False

    def list_all(self) -> list[Template]:
        """Load all templates.

        Returns:
            List of all templates
        """
        if not self.templates_dir.exists():
            return []

        templates = []
        for template_file in self.templates_dir.glob("*.md"):
            name = template_file.stem
            template = self.load(name)
            if template:
                templates.append(template)

        return sorted(templates, key=lambda t: t.name)

    def list_names(self) -> list[str]:
        """List all template names.

        Returns:
            List of template names
        """
        if not self.templates_dir.exists():
            return []

        return sorted(f.stem for f in self.templates_dir.glob("*.md"))
