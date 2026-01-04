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
        tissue completion bash > ~/.tissue-completion.bash
        echo 'source ~/.tissue-completion.bash' >> ~/.bashrc

        # Zsh (add to ~/.zshrc)
        tissue completion zsh > ~/.tissue-completion.zsh
        echo 'source ~/.tissue-completion.zsh' >> ~/.zshrc

        # Fish
        tissue completion fish > ~/.config/fish/completions/tissue.fish
    """
    # Get the program name
    prog_name = "tissue"

    # Generate the completion script
    if shell == "bash":
        script = _generate_bash_completion(prog_name)
    elif shell == "zsh":
        script = _generate_zsh_completion(prog_name)
    else:  # fish
        script = _generate_fish_completion(prog_name)

    click.echo(script)


def _generate_bash_completion(prog_name: str) -> str:
    """Generate bash completion script."""
    return f'''# tissue bash completion script
# Generated by: tissue completion bash
# Add to ~/.bashrc:
#   source ~/.tissue-completion.bash

_{prog_name.upper()}_COMPLETE=bash_source {prog_name}() {{
    local IFS=$'\\n'
    COMPREPLY=( $( env COMP_WORDS="${{COMP_WORDS[*]}}" \\
                   COMP_CWORD=$COMP_CWORD \\
                   _{prog_name.upper()}_COMPLETE=bash_complete $1 ) )
    return 0
}}

complete -o default -F _{prog_name.upper()}_COMPLETE {prog_name}
'''


def _generate_zsh_completion(prog_name: str) -> str:
    """Generate zsh completion script."""
    return f'''#compdef {prog_name}
# tissue zsh completion script
# Generated by: tissue completion zsh
# Add to ~/.zshrc:
#   source ~/.tissue-completion.zsh

_{prog_name}_completion() {{
    local -a completions
    local -a completions_with_descriptions
    local -a response
    (( ! $+commands[{prog_name}] )) && return 1

    response=("${{(@f)$( env COMP_WORDS="${{words[*]}}" \\
                        COMP_CWORD=$((CURRENT-1)) \\
                        _{prog_name.upper()}_COMPLETE=zsh_complete {prog_name} )}}")

    for key descr in ${{(kv)response}}; do
        if [[ "$descr" == "_" ]]; then
            completions+=("$key")
        else
            completions_with_descriptions+=("$key":"$descr")
        fi
    done

    if [ -n "$completions_with_descriptions" ]; then
        _describe -V unsorted completions_with_descriptions -U
    fi

    if [ -n "$completions" ]; then
        compadd -U -V unsorted -a completions
    fi
}}

if [[ $zsh_eval_context[-1] == loadautofunc ]]; then
    # autoload from fpath, call function directly
    _{prog_name}_completion "$@"
else
    # eval/source, register function for completion
    compdef _{prog_name}_completion {prog_name}
fi
'''


def _generate_fish_completion(prog_name: str) -> str:
    """Generate fish completion script."""
    return f'''# tissue fish completion script
# Generated by: tissue completion fish
# Save to: ~/.config/fish/completions/tissue.fish

function _{prog_name}_completion
    set -l response (env _{prog_name.upper()}_COMPLETE=fish_complete COMP_WORDS=(commandline -cp) COMP_CWORD=(commandline -t) {prog_name})

    for completion in $response
        set -l metadata (string split "," -- $completion)

        if test (count $metadata) -eq 1
            echo $metadata
        else
            echo -e "$metadata[1]\\t$metadata[2]"
        end
    end
end

complete --no-files --command {prog_name} --arguments "(_{prog_name}_completion)"
'''
