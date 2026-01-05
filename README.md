# Tissue

[![Test & Lint](https://github.com/sammcvicker/tissue/actions/workflows/test.yml/badge.svg)](https://github.com/sammcvicker/tissue/actions/workflows/test.yml)
[![codecov](https://codecov.io/gh/sammcvicker/tissue/branch/main/graph/badge.svg)](https://codecov.io/gh/sammcvicker/tissue)
[![Python 3.13+](https://img.shields.io/badge/python-3.13+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**A lightweight, git-committable issue tracker for your local and private repositories.**

## Why Tissue?

Sometimes you have private local git repositories and want issue tracking—but you don't want the overhead of self-hosting GitHub, GitLab, or other issue management systems. Tissue gives you a **much lighter-weight alternative**: issue tracking that lives right alongside your code.

- **No server required**: Everything lives in `.tissue/` directory
- **Git-friendly**: Issues are stored as JSON files with meaningful, readable diffs
- **Works from anywhere**: Run commands from any subdirectory in your project
- **Offline-first**: No network, no database, no dependencies
- **Full-featured**: Labels, milestones, assignments, comments—all the basics

Perfect for personal projects, private repos, or teams that want issue tracking without the infrastructure.

## Installation

### Using uv (for dev)

```bash
git clone https://github.com/sammcvicker/tissue.git
cd tissue
uv sync --dev
```

### Using pipx (for use)

```bash
uv build
pipx install dist/tissue-0.1.0-py3-none-any.whl # Or similar
```

## Quick Start

### 1. Initialize in your project

```bash
cd your-project/
tissue init
# You'll be prompted for your name/email
```

This creates a `.tissue/` directory. Add it to git to track issues with your code:

```bash
git add .tissue/
git commit -m "Initialize tissue issue tracking"
```

### 2. Create your first issue

```bash
# Quick create
tissue label create bug # No labels are created by default
tissue create --title "Fix login bug" --label bug

# Or interactive (opens your $EDITOR for the body)
tissue create
```

### 3. List and view issues

```bash
# List all open issues
tissue list

# View details (use short hash prefix)
tissue view a1b2c3d4

# Filter by label or milestone
tissue list --label bug
tissue list --milestone v1.0
```

### 4. Work with issues

```bash
# Add a comment (use any unique hash prefix)
tissue comment a1b2 --body "Working on this now"

# Close an issue
tissue close a1b2c3d4 --comment "Fixed in commit abc123"

# Reopen if needed
tissue reopen a1b2c3d4
```

## Common Commands

### Managing Issues

```bash
tissue create                               # Create a new issue (interactive)
tissue list                                 # List open issues
tissue list --status closed                 # List closed issues
tissue view a1b2c3d4                        # View issue details (short hash)
tissue edit a1b2 --title "New title"        # Update title (short hash)
tissue edit a1b2 --add-label priority       # Add label
tissue edit a1b2 --milestone v1.0           # Set milestone
tissue close a1b2c3d4                       # Close issue
tissue comment a1b2                         # Add comment (opens editor)
```

### Working with Labels

```bash
tissue label create bug --description "Something broken" --color "#ff0000"
tissue label list
tissue label delete bug
```

### Working with Milestones

```bash
tissue milestone create v1.0 --title "Version 1.0" --due-date 2025-12-31
tissue milestone list
tissue milestone close v1.0
```

### Issue Dependencies

Track blocking relationships between issues:

```bash
# Issue a1b2 is blocked by issue c3d4
tissue edit a1b2 --blocked-by c3d4

# Issue a1b2 blocks issue e5f6
tissue edit a1b2 --blocks e5f6

# Remove a dependency
tissue edit a1b2 --remove-blocked-by c3d4

# List only blocked issues
tissue list --blocked

# List unblocked issues (ready to work on)
tissue list --unblocked
```

When viewing an issue, dependencies are shown:

```bash
tissue view a1b2
# Shows "Blocked by:" and "Blocks:" sections
```

Closing a blocking issue shows a warning:

```bash
tissue close c3d4
# Warning: Issue #c3d4 blocks 1 open issue(s)
# Use --force to close anyway

tissue close c3d4 --force
# Closed issue #c3d4
```

Circular dependencies are automatically detected and prevented.

### Searching Issues

Search through all issue titles, bodies, and comments:

```bash
# Simple search
tissue search bug

# Multiple terms (AND by default)
tissue search authentication error

# OR operator
tissue search bug OR enhancement

# Quoted phrases
tissue search "user authentication"

# Filter by status
tissue search login --status open

# Limit results
tissue search performance --limit 5

# JSON output for scripting
tissue search bug --json
```

### JSON Output for Scripting

All list commands support `--json` output for scripting and automation:

```bash
# Get issues as JSON
tissue list --json

# Filter with jq
tissue list --json | jq '.[] | select(.labels[] == "bug")'

# Count open issues by milestone
tissue list --json | jq 'group_by(.milestone) | map({milestone: .[0].milestone, count: length})'

# Get label and milestone data
tissue label list --json
tissue milestone list --json

# Single issue details (using short hash)
tissue view a1b2c3d4 --json
```

This enables integration with scripts, CI/CD pipelines, and external tools.

## Workflow Example

```bash
# Set up tracking
cd my-private-repo/
tissue init --author "you@email.com"

# Create some labels
tissue label create bug --color "#d73a4a"
tissue label create enhancement --color "#a2eeef"

# Track an issue
tissue create --title "Add user authentication" --label enhancement
# Output: Created issue #a1b2c3d4: Add user authentication

# Work on it, add updates (use short hash prefix)
tissue comment a1b2 --body "Started implementation in auth-branch"

# Reference in commits
git commit -m "Add login form (fixes #a1b2c3d4)"

# Close when done
tissue close a1b2 --comment "Merged auth-branch"

# Commit the issue updates
git add .tissue/
git commit -m "Close issue #a1b2c3d4"
```

## Running from Subdirectories

Tissue works like git—run commands from anywhere in your project:

```bash
cd your-project/src/components/
tissue list                    # Works!
tissue create --title "Fix button styling"  # Works!
```

Tissue searches upward to find the `.tissue/` directory automatically.

## Data Storage

Issues are stored as individual JSON files in `.tissue/issues/`. This makes them:

- **Human-readable**: Open any issue in a text editor
- **Git-friendly**: Meaningful diffs when issues change
- **Conflict-free**: Hash-based IDs mean no conflicts when merging branches

Example: `.tissue/issues/a1b2c3d4...64chars.json`

```json
{
  "id": "a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0u1v2w3x4y5z6a7b8c9d0e1f2",
  "title": "Fix authentication bug",
  "body": "Users can't log in when...",
  "status": "open",
  "author": "you@email.com",
  "labels": ["bug"],
  "milestone": null,
  "created_at": "2025-01-01T00:00:00Z",
  "updated_at": "2025-01-01T00:00:00Z"
}
```

Issue IDs are SHA256 hashes derived from content (title, author, body, timestamp). Use short prefixes (e.g., `a1b2c3d4`) in commands—tissue finds the matching issue.

## Working with Git Branches

### Best Practices

When working with tissue across git branches:

1. **Keep branches focused**: Work on one issue per branch when possible
2. **Commit issue updates separately**: Use dedicated commits for `.tissue/` changes
3. **Merge frequently**: Keep branches short-lived to minimize conflicts

```bash
# Good workflow
git checkout -b fix/issue-a1b2c3d4
tissue comment a1b2 --body "Working on this"
# ... make code changes ...
git commit -m "Implement fix for issue #a1b2c3d4"
tissue close a1b2 --comment "Fixed"
git add .tissue/ && git commit -m "Close issue #a1b2c3d4"
git checkout main && git merge fix/issue-a1b2c3d4
```

### Handling Merge Conflicts

If multiple branches modify the same issue, git may create conflicts in JSON files. See [MERGE_CONFLICTS.md](MERGE_CONFLICTS.md) for a detailed guide on:

- Common conflict scenarios
- Prevention strategies
- Step-by-step resolution instructions
- Recovery procedures

Quick tips:
- Keep branches focused on single issues to avoid conflicts
- Use `tissue comment` to signal you're working on an issue
- Validate JSON after resolving conflicts: `python -m json.tool .tissue/issues/X.json`

## Configuration

Customize tissue's display preferences with the `config` command:

```bash
# List all configuration options
tissue config list

# Get a specific setting
tissue config get display.date_format

# Set a configuration value
tissue config set display.date_format absolute
tissue config set display.color_output false
tissue config set display.table_style minimal
```

### Available Settings

| Key | Values | Default | Description |
|-----|--------|---------|-------------|
| `author` | string | (from init) | Default author for issues |
| `display.date_format` | `relative`, `absolute`, `iso` | `relative` | Date display format |
| `display.color_output` | `true`, `false` | `true` | Enable colored output |
| `display.max_title_length` | 20-200 | `50` | Max title length in lists |
| `display.table_style` | `rounded`, `square`, `minimal`, `simple` | `rounded` | Table border style |

The `NO_COLOR` environment variable is respected—set it to disable colors regardless of configuration.

## Issue Templates

Create templates for common issue types (bug reports, feature requests, etc.):

### Creating Templates

```bash
# Create a bug report template
tissue template create bug-report \
  --label bug \
  --title-prefix "[Bug] " \
  --body "## Description

Describe the bug here.

## Steps to Reproduce

1.
2.
3.

## Expected Behavior

What should happen?"

# Create a feature request template
tissue template create feature-request \
  --label enhancement \
  --body "## Feature Description

What would you like to add?

## Use Case

Why is this needed?"
```

### Managing Templates

```bash
# List all templates
tissue template list

# Show template details
tissue template show bug-report

# Edit a template
tissue template edit bug-report --add-label urgent
tissue template edit bug-report --milestone v1.0

# Delete a template
tissue template delete bug-report
```

### Using Templates

When creating issues, use the `--template` option to apply a template:

```bash
# Create issue from template
tissue create --template bug-report --title "Login button not working"

# Template provides default values that can be overridden
tissue create --template bug-report --title "Fix crash" --label critical
```

Templates apply:
- **Labels**: Template labels are merged with command-line labels
- **Assignees**: Template assignees are merged with command-line assignees
- **Milestone**: Template milestone used if not specified on command line
- **Title prefix**: Added to the beginning of your title
- **Body**: Pre-populated in editor (or used as default body)

### Template Format

Templates are stored as Markdown files with YAML frontmatter in `.tissue/templates/`:

```markdown
---
labels: [bug, needs-triage]
assignees: [dev@example.com]
milestone: v1.0
title_prefix: "[Bug] "
---

## Description

Describe the bug here.

## Steps to Reproduce

1.
2.
3.
```

## Shell Completion

Tissue supports tab completion for Bash, Zsh, and Fish shells. This includes:
- Command and option names
- Issue IDs (with title hints)
- Label names
- Milestone names

### Installation

Generate and source the completion script for your shell:

```bash
# Bash (add to ~/.bashrc)
tissue completion bash > ~/.tissue-completion.bash
echo 'source ~/.tissue-completion.bash' >> ~/.bashrc

# Zsh (add to ~/.zshrc)
tissue completion zsh > ~/.tissue-completion.zsh
echo 'source ~/.tissue-completion.zsh' >> ~/.zshrc

# Fish
tissue completion fish > ~/.config/fish/completions/tissue.fish
```

After adding, restart your shell or source the file to enable completion:

```bash
# Example: try typing and press Tab
tissue view <TAB>        # Shows available issue IDs
tissue list --label <TAB> # Shows available labels
tissue edit a1b2 --milestone <TAB>  # Shows milestones
```

## Development

Want to contribute or modify tissue? Easy setup:

```bash
git clone https://github.com/sammcvicker/tissue.git
cd tissue
uv sync --dev        # Install with dev dependencies
uv run pytest        # Run tests
```

## Roadmap

### Recent Additions

- **Issue Templates**: Create reusable templates for bug reports, feature requests, etc. with `tissue template`
- **Issue Dependencies**: Track blocking relationships with `--blocked-by` and `--blocks` options, filter with `--blocked`/`--unblocked`, circular dependency detection
- **Configuration Preferences**: Customize date formats, colors, and table styles with `tissue config`
- **Shell Completion**: Tab completion for Bash, Zsh, and Fish with dynamic issue, label, and milestone suggestions
- **Full-text Search**: Search across issue titles, bodies, and comments with AND/OR operators and phrase matching
- **Hash-based IDs**: Content-based SHA256 hashes for conflict-free merging across branches
- **Migration Tool**: `tissue migrate` converts existing repos from integer to hash-based IDs
- **Short Hash Lookups**: Use any unique prefix (e.g., `a1b2`) instead of full 64-char IDs
- **CI/CD Pipeline**: Automated testing with GitHub Actions
- **JSON Output**: `--json` flag for all list commands for scripting

### Planned Features

- **Bulk operations**: Close, label, or edit multiple issues at once
- **Import/Export**: Migrate issues from GitHub, GitLab, or other systems
- **Git hooks**: Automatic issue updates from commit messages

See [PRD.md](PRD.md) for detailed product requirements.

## License

MIT
