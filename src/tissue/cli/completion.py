"""Shell completion support for tissue CLI."""

import os

import click
from click.shell_completion import CompletionItem

from tissue.utils.path import find_tissue_dir


def _get_tissue_dir_safe() -> str | None:
    """Get tissue directory path safely for completion.

    Returns:
        Path to .tissue directory if found, None otherwise
    """
    try:
        tissue_dir = find_tissue_dir()
        return str(tissue_dir) if tissue_dir else None
    except Exception:
        return None


def complete_issue_ids(
    ctx: click.Context, param: click.Parameter, incomplete: str
) -> list[CompletionItem]:
    """Complete issue IDs from current tissue repository.

    Args:
        ctx: Click context
        param: Click parameter
        incomplete: Partial input to complete

    Returns:
        List of completion items for matching issue IDs
    """
    tissue_dir = _get_tissue_dir_safe()
    if not tissue_dir:
        return []

    issues_dir = os.path.join(tissue_dir, "issues")
    if not os.path.isdir(issues_dir):
        return []

    completions = []
    try:
        for filename in os.listdir(issues_dir):
            if filename.endswith(".json"):
                issue_id = filename[:-5]  # Remove .json
                short_id = issue_id[:8]
                if short_id.startswith(incomplete) or issue_id.startswith(incomplete):
                    # Try to get title for help text
                    try:
                        import json

                        with open(os.path.join(issues_dir, filename)) as f:
                            data = json.load(f)
                            title = data.get("title", "")[:40]
                            completions.append(CompletionItem(short_id, help=title))
                    except Exception:
                        completions.append(CompletionItem(short_id))
    except Exception:
        pass

    return completions


def complete_labels(
    ctx: click.Context, param: click.Parameter, incomplete: str
) -> list[CompletionItem]:
    """Complete label names from current tissue repository.

    Args:
        ctx: Click context
        param: Click parameter
        incomplete: Partial input to complete

    Returns:
        List of completion items for matching labels
    """
    tissue_dir = _get_tissue_dir_safe()
    if not tissue_dir:
        return []

    labels_file = os.path.join(tissue_dir, "labels.json")
    if not os.path.isfile(labels_file):
        return []

    completions = []
    try:
        import json

        with open(labels_file) as f:
            labels = json.load(f)
            for label in labels:
                name = label.get("name", "")
                if name.lower().startswith(incomplete.lower()):
                    desc = label.get("description", "")[:40]
                    completions.append(CompletionItem(name, help=desc))
    except Exception:
        pass

    return completions


def complete_milestones(
    ctx: click.Context, param: click.Parameter, incomplete: str
) -> list[CompletionItem]:
    """Complete milestone names from current tissue repository.

    Args:
        ctx: Click context
        param: Click parameter
        incomplete: Partial input to complete

    Returns:
        List of completion items for matching milestones
    """
    tissue_dir = _get_tissue_dir_safe()
    if not tissue_dir:
        return []

    milestones_file = os.path.join(tissue_dir, "milestones.json")
    if not os.path.isfile(milestones_file):
        return []

    completions = []
    try:
        import json

        with open(milestones_file) as f:
            milestones = json.load(f)
            for milestone in milestones:
                name = milestone.get("name", "")
                if name.lower().startswith(incomplete.lower()):
                    title = milestone.get("title", "")[:40]
                    completions.append(CompletionItem(name, help=title))
    except Exception:
        pass

    return completions


def complete_statuses(
    ctx: click.Context, param: click.Parameter, incomplete: str
) -> list[str]:
    """Complete status values.

    Args:
        ctx: Click context
        param: Click parameter
        incomplete: Partial input to complete

    Returns:
        List of matching status values
    """
    statuses = ["open", "closed", "all"]
    return [s for s in statuses if s.startswith(incomplete.lower())]


@click.command(name="completion")
@click.argument("shell", type=click.Choice(["bash", "zsh", "fish"]))
def completion_cmd(shell: str) -> None:
    """Generate shell completion script.

    Output the completion script for your shell. Source this script
    to enable tab completion for tissue commands.

    \b
    Examples:
        # Bash (add to ~/.bashrc)
        eval "$(tissue completion bash)"
        # Or save to file:
        tissue completion bash > ~/.tissue-completion.bash
        echo 'source ~/.tissue-completion.bash' >> ~/.bashrc

        # Zsh (add to ~/.zshrc)
        eval "$(tissue completion zsh)"
        # Or save to file:
        tissue completion zsh > ~/.tissue-completion.zsh
        echo 'source ~/.tissue-completion.zsh' >> ~/.zshrc

        # Fish
        tissue completion fish > ~/.config/fish/completions/tissue.fish
    """
    # Import here to avoid circular import
    from click.shell_completion import get_completion_class

    from tissue.cli.main import cli

    comp_cls = get_completion_class(shell)
    if comp_cls is None:
        raise click.ClickException(f"Shell '{shell}' is not supported for completion")

    # Create completion instance and get source script
    comp = comp_cls(cli, {}, "tissue", "_TISSUE_COMPLETE")
    click.echo(comp.source())
