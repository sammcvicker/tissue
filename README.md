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

# View details
tissue view 1

# Filter by label or milestone
tissue list --label bug
tissue list --milestone v1.0
```

### 4. Work with issues

```bash
# Add a comment
tissue comment 1 --body "Working on this now"

# Close an issue
tissue close 1 --comment "Fixed in commit abc123"

# Reopen if needed
tissue reopen 1
```

## Common Commands

### Managing Issues

```bash
tissue create                          # Create a new issue (interactive)
tissue list                            # List open issues
tissue list --status closed            # List closed issues
tissue view 1                          # View issue details
tissue edit 1 --title "New title"      # Update title
tissue edit 1 --add-label priority     # Add label
tissue edit 1 --milestone v1.0         # Set milestone
tissue close 1                         # Close issue
tissue comment 1                       # Add comment (opens editor)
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

# Single issue details
tissue view 1 --json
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
# This creates issue #1

# Work on it, add updates
tissue comment 1 --body "Started implementation in auth-branch"

# Reference in commits
git commit -m "Add login form (fixes #1)"

# Close when done
tissue close 1 --comment "Merged auth-branch"

# Commit the issue updates
git add .tissue/
git commit -m "Close issue #1"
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
- **Mergeable**: Different branches can modify different issues

Example: `.tissue/issues/1.json`

```json
{
  "id": 1,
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

## Working with Git Branches

### Best Practices

When working with tissue across git branches:

1. **Keep branches focused**: Work on one issue per branch when possible
2. **Commit issue updates separately**: Use dedicated commits for `.tissue/` changes
3. **Merge frequently**: Keep branches short-lived to minimize conflicts

```bash
# Good workflow
git checkout -b fix/issue-23
tissue comment 23 --body "Working on this"
# ... make code changes ...
git commit -m "Implement fix for issue #23"
tissue close 23 --comment "Fixed"
git add .tissue/ && git commit -m "Close issue #23"
git checkout main && git merge fix/issue-23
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

## Development

Want to contribute or modify tissue? Easy setup:

```bash
git clone https://github.com/sammcvicker/tissue.git
cd tissue
uv sync --dev        # Install with dev dependencies
uv run pytest        # Run tests
```

## Roadmap

### Current Limitations

- **Issue IDs**: Uses auto-incrementing numbers, which can conflict when merging branches
- **No search**: Full-text search across issues not yet implemented

### Planned Features

- **Hash-based IDs**: Use content hashes instead of numbers for conflict-free merging
- **Search**: Full-text search across issues and comments
- **Templates**: Issue templates for common patterns
- **Bulk operations**: Close, label, or edit multiple issues at once
- **GitHub sync** (optional): Two-way sync with GitHub Issues

See [PRD.md](PRD.md) for detailed product requirements.

## License

MIT
