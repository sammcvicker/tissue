# Tissue - Local Issue Tracking System

## Product Requirements Document

### Overview
Tissue is a lightweight, git-committable issue tracking system that stores issues locally as JSON files. It provides a GitHub Issues-like interface through a CLI, allowing teams to track issues alongside their code in version control.

### Goals
- Provide simple, local issue tracking that can be committed to git
- Support core issue management features: labels, milestones, assignments, status
- Offer a clean CLI interface with rich terminal output
- Enable offline-first workflow with optional sync capabilities
- Maintain human-readable JSON storage for easy inspection and manual editing

### Non-Goals
- Metrics, analytics, or reporting dashboards
- Web interface or GUI
- Real-time collaboration features
- GitHub API integration (initially)
- Complex workflow automation

---

## Data Models

### Issue
```python
{
  "id": int,                    # Auto-incrementing ID
  "title": str,                 # Issue title
  "body": str,                  # Markdown description
  "status": "open" | "closed",  # Issue state
  "author": str,                # Creator username/email
  "assignees": [str],           # List of assigned users
  "labels": [str],              # Label names
  "milestone": str | null,      # Milestone name
  "created_at": datetime,       # Creation timestamp
  "updated_at": datetime,       # Last update timestamp
  "closed_at": datetime | null, # Close timestamp
  "comments": [Comment]         # List of comments
}
```

### Comment
```python
{
  "id": int,                    # Auto-incrementing comment ID
  "author": str,                # Comment author
  "body": str,                  # Comment text (markdown)
  "created_at": datetime,       # Creation timestamp
  "updated_at": datetime        # Last update timestamp
}
```

### Label
```python
{
  "name": str,                  # Label identifier (unique)
  "description": str,           # Label description
  "color": str                  # Hex color code (e.g., "#ff0000")
}
```

### Milestone
```python
{
  "name": str,                  # Milestone identifier (unique)
  "title": str,                 # Display title
  "description": str,           # Milestone description
  "due_date": datetime | null,  # Target completion date
  "status": "open" | "closed"   # Milestone state
}
```

### Config
```python
{
  "author": str,                # Default author for issues/comments
  "tissue_dir": str,            # Storage directory (default: .tissue)
  "next_issue_id": int,         # Counter for issue IDs
  "next_comment_id": int        # Counter for comment IDs
}
```

---

## Storage Structure

```
.tissue/
├── config.json               # Configuration file
├── issues/
│   ├── 1.json
│   ├── 2.json
│   └── ...
├── labels.json               # All labels
└── milestones.json          # All milestones
```

Each issue is stored as a separate JSON file for better git diff support.

---

## CLI Commands

### Issue Management

#### `tissue init`
Initialize a new tissue repository in the current directory.
- Creates `.tissue/` directory
- Generates default `config.json`
- Creates empty `labels.json` and `milestones.json`

#### `tissue create`
Create a new issue interactively.
- Prompts for: title, body (opens editor), labels, milestone, assignees
- Generates new issue ID
- Saves to `.tissue/issues/{id}.json`
- Validates that labels and milestones exist before creation

**Flags:**
- `--title TEXT`: Issue title
- `--body TEXT`: Issue body
- `--label TEXT`: Add label (multiple)
- `--milestone TEXT`: Set milestone
- `--assignee TEXT`: Add assignee (multiple)

#### `tissue list`
List all issues in a table format.

**Default columns:** ID, Title, Status, Labels, Milestone, Assignees

**Flags:**
- `--status [open|closed|all]`: Filter by status (default: open)
- `--label TEXT`: Filter by label (multiple)
- `--milestone TEXT`: Filter by milestone
- `--assignee TEXT`: Filter by assignee
- `--sort [id|created|updated]`: Sort order (default: id)
- `--reverse`: Reverse sort order

#### `tissue view ID`
Display detailed view of an issue including all comments.

**Flags:**
- `--json`: Output raw JSON

#### `tissue edit ID`
Edit an issue.
- Validates that labels and milestones exist before adding them

**Flags:**
- `--title TEXT`: Update title
- `--body TEXT`: Update body
- `--add-label TEXT`: Add label (multiple)
- `--remove-label TEXT`: Remove label (multiple)
- `--milestone TEXT`: Set milestone
- `--add-assignee TEXT`: Add assignee (multiple)
- `--remove-assignee TEXT`: Remove assignee (multiple)

#### `tissue close ID`
Close an issue.

**Flags:**
- `--comment TEXT`: Add closing comment

#### `tissue reopen ID`
Reopen a closed issue.

#### `tissue comment ID`
Add a comment to an issue.

**Flags:**
- `--body TEXT`: Comment text (otherwise opens editor)

---

### Label Management

#### `tissue label list`
List all labels in a table format.

**Columns:** Name, Description, Color

#### `tissue label create NAME`
Create a new label.

**Flags:**
- `--description TEXT`: Label description
- `--color TEXT`: Hex color code (default: random)

#### `tissue label edit NAME`
Edit a label.

**Flags:**
- `--name TEXT`: Rename label
- `--description TEXT`: Update description
- `--color TEXT`: Update color

#### `tissue label delete NAME`
Delete a label.

**Flags:**
- `--force`: Skip confirmation

---

### Milestone Management

#### `tissue milestone list`
List all milestones in a table format.

**Columns:** Name, Title, Due Date, Status, Open Issues

**Flags:**
- `--status [open|closed|all]`: Filter by status (default: open)

#### `tissue milestone create NAME`
Create a new milestone.

**Flags:**
- `--title TEXT`: Milestone title (defaults to name)
- `--description TEXT`: Milestone description
- `--due-date TEXT`: Due date (ISO format or natural language)

#### `tissue milestone edit NAME`
Edit a milestone.

**Flags:**
- `--name TEXT`: Rename milestone
- `--title TEXT`: Update title
- `--description TEXT`: Update description
- `--due-date TEXT`: Update due date

#### `tissue milestone close NAME`
Close a milestone.

#### `tissue milestone reopen NAME`
Reopen a milestone.

#### `tissue milestone delete NAME`
Delete a milestone.

**Flags:**
- `--force`: Skip confirmation

---

### Configuration

#### `tissue config get KEY`
Get a configuration value.

#### `tissue config set KEY VALUE`
Set a configuration value.

**Supported keys:**
- `author`: Default author name
- `tissue_dir`: Storage directory path

---

## User Experience

### Terminal Output
- Use **Rich** tables for list views with proper column alignment
- Color-code status (green=open, red=closed)
- Display labels with their configured colors
- Use syntax highlighting for markdown in view mode
- Show relative timestamps (e.g., "2 days ago") with absolute dates on hover

### Editor Integration
- Open `$EDITOR` for multi-line input (body, comments)
- Support inline `--body` for single-line or scripting

### Error Handling
- Clear error messages for invalid IDs, missing issues
- Validation errors for required fields
- Confirmation prompts for destructive actions (delete)

---

## Testing Strategy

### Unit Tests
- Pydantic model validation
- Storage layer (read/write JSON)
- ID generation and uniqueness
- Date/time handling

### Integration Tests
- CLI command execution
- Issue lifecycle (create → edit → close → reopen)
- Label and milestone management
- Filtering and sorting

### Edge Cases
- Concurrent ID generation
- Missing or corrupted JSON files
- Empty tissue directory
- Invalid filter combinations

---

## Future Enhancements (Out of Scope for v1)

1. **Search**: Full-text search across issues
2. **Templates**: Issue and PR templates
3. **GitHub Sync**: Two-way sync with GitHub Issues
4. **Attachments**: File attachments to issues
5. **Notifications**: Desktop notifications for updates
6. **Export**: Export to GitHub, Linear, Jira formats
7. **Bulk Operations**: Batch edit, close, label operations
8. **Custom Fields**: User-defined metadata fields
9. **Workflow Automation**: Git hooks for issue state changes
10. **Web Viewer**: Optional local web UI

---

## Success Metrics

- Successful initialization and basic CRUD operations
- Zero data loss during normal operations
- Git-friendly JSON diffs
- Sub-100ms response time for list operations (< 1000 issues)
- 100% type safety with Pydantic validation

---

## Dependencies

- **click**: CLI framework (>=8.3.0)
- **pydantic**: Data validation (>=2.12.3)
- **rich**: Terminal formatting (>=14.2.0)
- **pytest**: Testing framework (>=8.4.2, dev)

---

## Project Structure

```
tissue/
├── src/
│   └── tissue/
│       ├── __init__.py
│       ├── cli/
│       │   ├── __init__.py
│       │   ├── main.py          # Main CLI entry point
│       │   ├── issue.py         # Issue commands
│       │   ├── label.py         # Label commands
│       │   ├── milestone.py     # Milestone commands
│       │   └── config.py        # Config commands
│       ├── models/
│       │   ├── __init__.py
│       │   ├── issue.py         # Issue & Comment models
│       │   ├── label.py         # Label model
│       │   ├── milestone.py     # Milestone model
│       │   └── config.py        # Config model
│       ├── storage/
│       │   ├── __init__.py
│       │   ├── base.py          # Base storage interface
│       │   ├── issue.py         # Issue storage
│       │   ├── label.py         # Label storage
│       │   ├── milestone.py     # Milestone storage
│       │   └── config.py        # Config storage
│       └── utils/
│           ├── __init__.py
│           ├── display.py       # Rich formatting helpers
│           ├── editor.py        # Editor integration
│           └── time.py          # Date/time utilities
├── tests/
│   ├── test_models.py
│   ├── test_storage.py
│   ├── test_cli.py
│   └── fixtures/
├── pyproject.toml
├── README.md
└── PRD.md
```
