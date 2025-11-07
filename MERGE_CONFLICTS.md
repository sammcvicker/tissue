# Merge Conflict Resolution Guide

## Understanding Merge Conflicts in Tissue

When multiple branches modify the same issue file, git may create merge conflicts in the JSON files. This guide explains how to handle these conflicts safely and effectively.

## Why Conflicts Occur

Tissue stores each issue as a separate JSON file in `.tissue/issues/`. When two branches:
- Modify the same issue (e.g., add different comments, change labels)
- Create issues with the same ID (auto-increment collision)
- Update the same metadata fields

Git cannot automatically merge these changes and creates a conflict.

## Conflict Scenarios

### Scenario 1: Different Comments Added

**Branch A**: Adds comment "Started work on authentication"
**Branch B**: Adds comment "Fixed login validation"

**Conflict**: Both modified the `comments` array in the same issue.

### Scenario 2: Different Label Changes

**Branch A**: Adds label "bug"
**Branch B**: Adds label "urgent"

**Conflict**: Both modified the `labels` array.

### Scenario 3: ID Collision

**Branch A**: Creates new issue (gets ID 10)
**Branch B**: Creates new issue (also gets ID 10)

**Conflict**: Two different issues with the same filename `10.json`.

### Scenario 4: Status vs. Content Changes

**Branch A**: Closes issue #5
**Branch B**: Adds comment to issue #5

**Conflict**: One changed status, other added comments.

## Prevention Strategies

### 1. Branch-Per-Issue Workflow (Recommended)

Keep branches focused on single issues to minimize conflicts:

```bash
# Good: Focused branch
git checkout -b fix/issue-23-login-bug
tissue comment 23 --body "Working on fix"
# ... do work ...
tissue close 23 --comment "Fixed"
git add .tissue/
git commit -m "Fix and close issue #23"

# Avoid: Touching many issues in one branch
```

### 2. Communicate About Active Issues

Before working on an issue, check if others are too:

```bash
# Check recent activity
tissue view 23

# Add comment to signal you're working on it
tissue comment 23 --body "Taking this one"
git add .tissue/ && git commit -m "Claim issue #23"
git push  # If using remote
```

### 3. Merge Frequently

Keep branches short-lived and merge often:

```bash
# Update from main regularly
git checkout feature-branch
git merge main
# Resolve any conflicts while they're small
```

### 4. Use Separate Issues for Parallel Work

Instead of both modifying issue #5, create separate tracking issues:

```bash
# Person A
tissue create --title "Investigate issue #5 - login timeout"

# Person B
tissue create --title "Test issue #5 - edge cases"
```

## Resolution Methods

### Method 1: Accept One Side (Simple but Data Loss)

Use when one branch's changes are clearly correct:

```bash
# Accept your changes
git checkout --ours .tissue/issues/23.json

# Accept their changes
git checkout --theirs .tissue/issues/23.json

git add .tissue/issues/23.json
git commit
```

**Warning**: This discards the other branch's changes completely.

### Method 2: Manual JSON Merge (Careful but Complete)

For preserving both sets of changes:

1. Open the conflicted file:
```bash
$EDITOR .tissue/issues/23.json
```

2. You'll see conflict markers:
```json
{
  "id": 23,
  "title": "Fix login bug",
<<<<<<< HEAD
  "status": "closed",
  "comments": [
    {"id": 1, "body": "Fixed in commit abc123", ...}
  ]
=======
  "status": "open",
  "comments": [
    {"id": 2, "body": "Tested with Chrome", ...}
  ]
>>>>>>> feature-branch
}
```

3. Manually merge by combining non-conflicting changes:
```json
{
  "id": 23,
  "title": "Fix login bug",
  "status": "closed",
  "comments": [
    {"id": 1, "body": "Fixed in commit abc123", ...},
    {"id": 2, "body": "Tested with Chrome", ...}
  ]
}
```

4. Verify JSON is valid:
```bash
python -m json.tool .tissue/issues/23.json
# Should print formatted JSON without errors
```

5. Mark as resolved:
```bash
git add .tissue/issues/23.json
git commit
```

### Method 3: Recreate Issue (ID Collisions)

When two branches created different issues with the same ID:

1. Examine both versions:
```bash
git show HEAD:.tissue/issues/10.json > /tmp/issue-10-head.json
git show MERGE_HEAD:.tissue/issues/10.json > /tmp/issue-10-merge.json
cat /tmp/issue-10-head.json
cat /tmp/issue-10-merge.json
```

2. Accept one as ID 10:
```bash
git checkout --ours .tissue/issues/10.json  # Keep current
```

3. Recreate the other with next available ID:
```bash
# Check next ID
tissue list | tail -1  # See highest ID, add 1

# Manually create file with next ID
cp /tmp/issue-10-merge.json .tissue/issues/11.json
# Edit file to set "id": 11
$EDITOR .tissue/issues/11.json

# Update counter in config
$EDITOR .tissue/config.json  # Set next_issue_id to 12
```

4. Commit resolution:
```bash
git add .tissue/
git commit -m "Resolve issue ID collision: kept #10, moved conflicting to #11"
```

## Resolution Checklist

After resolving any conflict:

- [ ] JSON files are valid (test with `python -m json.tool`)
- [ ] No duplicate issue IDs
- [ ] No duplicate comment IDs within an issue
- [ ] All timestamps are valid ISO format
- [ ] `next_issue_id` in config.json is higher than highest ID
- [ ] All referenced labels exist in labels.json
- [ ] All referenced milestones exist in milestones.json
- [ ] Verify with `tissue list` after committing

## Advanced: Custom Merge Driver (Future)

In v0.3.0+, tissue will support a custom git merge driver for automatic conflict resolution:

```gitattributes
# .gitattributes
.tissue/issues/*.json merge=tissue
```

```gitconfig
# .git/config or ~/.gitconfig
[merge "tissue"]
    name = Tissue issue merge driver
    driver = tissue merge-driver %O %A %B %P
```

This will automatically merge non-conflicting changes (like different comments added to different parts of an issue).

## Emergency Recovery

If merge conflict resolution corrupted your .tissue directory:

### Validate Current State
```bash
# Check if tissue commands work
tissue list

# Validate all JSON files
for f in .tissue/issues/*.json; do
  echo "Checking $f"
  python -m json.tool "$f" > /dev/null || echo "INVALID: $f"
done
```

### Restore from Previous Commit
```bash
# Find last good commit
git log --oneline .tissue/

# Restore specific file
git checkout <commit-hash> -- .tissue/issues/23.json

# Or restore entire .tissue directory
git checkout <commit-hash> -- .tissue/
```

### Rebuild from Scratch (Last Resort)
```bash
# Backup current state
cp -r .tissue .tissue.backup

# Find where tissue was last good
git log --oneline .tissue/

# Reset .tissue to that point
git checkout <good-commit> -- .tissue/

# Re-apply any needed changes manually
tissue list  # Verify it works
```

## Best Practices Summary

1. **Keep branches focused**: One issue per branch when possible
2. **Merge frequently**: Don't let branches diverge for weeks
3. **Communicate**: Comment on issues you're working on
4. **Validate after merging**: Always run `tissue list` after merge
5. **Commit .tissue/ separately**: Keep issue updates in dedicated commits
6. **Use descriptive commit messages**: "Update issue #23" not "Update JSON"
7. **Test JSON validity**: Use `python -m json.tool` before committing

## Getting Help

If you encounter a merge conflict you can't resolve:

1. Check this guide for your scenario
2. Look at git history: `git log --oneline .tissue/`
3. Examine both versions: `git show HEAD:.tissue/issues/X.json`
4. Create a backup before attempting resolution: `cp -r .tissue .tissue.backup`
5. When in doubt, accept one side and manually recreate lost changes using tissue commands

## Future Improvements

Planned enhancements for merge conflict handling:

- **Hash-based IDs** (v0.2.0): Eliminate ID collision conflicts entirely
- **Merge driver** (v0.3.0): Automatic resolution of non-conflicting changes
- **Interactive merge tool**: `tissue merge-helper` command to guide resolution
- **Validation command**: `tissue doctor` to check .tissue integrity
- **Conflict detection**: Warning before merge if conflicts likely

---

**See also**:
- [README.md](README.md) for basic usage
- [PRD.md](PRD.md) for technical details
- Issue #1 for hash-based ID implementation plans
