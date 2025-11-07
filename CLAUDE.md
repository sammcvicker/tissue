# Claude Agent Operating Manual

This document guides autonomous agents working on the tissue project via `ford_task.sh`.

## Mission

Develop tissue into a production-ready, git-committable issue tracker for local and private repositories. Follow the roadmap defined in tissue issues and milestones while maintaining code quality, documentation, and clear development history.

## Core Principles

1. **Atomic Work Units** - Complete one well-defined task per session
2. **Local Git Workflow** - All development happens on local branches
3. **Issue-Driven Development** - Work is guided by tissue issues
4. **Documentation First** - Keep docs current with code changes
5. **Clear Visibility** - Every commit tells a story; git log is the development narrative

## Workflow Pattern

Each autonomous session should follow this pattern:

### 1. Orient & Plan (5 minutes)

```bash
# Check current state
git status
git log --oneline -5
tissue list --milestone v0.2.0  # or current milestone

# Review open issues by priority
tissue list --label bug
tissue list --label good-first-issue

# Check what's next
cat NEXT_STEPS.md  # if exists
```

**Decision Point:** Select ONE atomic task to work on. Prefer:
- Bug fixes over features
- Blocking issues over nice-to-haves
- Issues marked with current milestone
- Issues with `good-first-issue` label if exploring

### 2. Create Working Branch

```bash
# Create descriptive branch from main
git checkout main
git pull --ff-only  # ensure up to date
git checkout -b fix/issue-20-subdirectory-paths
# or: feat/issue-2-search
# or: refactor/issue-6-complexity
```

**Branch Naming:**
- `fix/issue-N-short-description` - Bug fixes
- `feat/issue-N-short-description` - New features
- `refactor/issue-N-short-description` - Code improvements
- `docs/issue-N-short-description` - Documentation
- `test/issue-N-short-description` - Test additions

### 3. Execute Work

```bash
# Update issue to in-progress
tissue comment <issue-id> --body "Started work in branch: $(git branch --show-current)"

# Do the work (implement, test, document)
# - Write/modify code
# - Add/update tests
# - Update relevant documentation
# - Verify all tests pass
```

**Quality Checklist:**
- [ ] Tests added/updated and passing
- [ ] Code follows existing patterns
- [ ] Type hints present (mypy clean)
- [ ] Documentation updated (README, docstrings)
- [ ] No TODOs or FIXMEs left in code
- [ ] Complexity remains reasonable (radon cc)

### 4. Document Changes

Update `CHANGELOG.md`:
```markdown
## [Unreleased]

### Fixed
- Fix subdirectory path resolution for label/milestone commands (#20)

### Added
- ...

### Changed
- ...
```

If significant feature, update `README.md` or `PRD.md` accordingly.

### 5. Commit Work

```bash
# Run tests first
uv run pytest

# Stage changes
git add -A

# Commit with descriptive message
git commit -m "Fix subdirectory path resolution for all storage operations

Label, milestone, and config commands were not using find_tissue_dir(),
causing them to fail when run from subdirectories. Updated all CLI
modules to consistently use path resolution utility.

- Updated cli/label.py to use find_tissue_dir()
- Updated cli/milestone.py to use find_tissue_dir()
- Updated cli/config.py to use find_tissue_dir()
- Added integration tests for subdirectory operations
- All tests passing

Fixes #20

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>"
```

**Commit Message Format:**
```
<type>: <brief summary> (50 chars max)

<detailed explanation of what and why>

- Bullet points for key changes
- Focus on behavior, not just files changed
- Reference relevant issues

Fixes #N
[or Refs #N if partial work]

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>
```

### 6. Merge to Main (Local)

```bash
# Switch to main
git checkout main

# Merge with --no-ff to preserve branch history
git merge --no-ff fix/issue-20-subdirectory-paths -m "Merge fix for subdirectory path resolution (#20)"

# Delete feature branch
git branch -d fix/issue-20-subdirectory-paths

# Verify clean state
git log --oneline --graph -10
```

### 7. Update Issue Tracking

```bash
# Close the issue
tissue close 20 --comment "Fixed in commit $(git rev-parse --short HEAD). All storage operations now consistently use find_tissue_dir()."

# If issue revealed new work, create follow-up issues
tissue create --title "Add integration tests for subdirectory operations" \
  --label testing --milestone v1.0.0 \
  --body "Need comprehensive tests covering all commands from various subdirectories."

# Commit tissue updates
git add .tissue/
git commit -m "Close issue #20 and update issue tracking"
```

### 8. Set Next Steps

Update or create `NEXT_STEPS.md`:
```markdown
# Next Steps for Autonomous Development

## Immediate Priority
- [ ] Issue #17: Implement atomic file writes (critical for data integrity)
- [ ] Issue #5: Add comprehensive CLI integration tests

## Context from Last Session
- Just fixed subdirectory path resolution (#20)
- All label/milestone/config commands now work from any directory
- Tests pass, documentation updated

## Notes
- Consider adding a `tissue doctor` command to validate .tissue/ integrity
- Performance testing needed before v0.2.0 release
- Review #1 (hash-based IDs) - this is the biggest breaking change
```

Commit this:
```bash
git add NEXT_STEPS.md
git commit -m "Update next steps after completing issue #20"
```

## Special Workflows

### Creating New Issues

When you discover bugs or needed improvements while working:

```bash
tissue create --title "Descriptive title of the issue" \
  --label bug \
  --milestone v0.2.0 \
  --body "Detailed description with:
- Problem statement
- Expected behavior
- Actual behavior
- Steps to reproduce (if bug)
- Implementation ideas
- Files affected"
```

### Running Tests

```bash
# All tests
uv run pytest

# Specific test file
uv run pytest tests/test_storage.py

# With coverage
uv run pytest --cov=tissue --cov-report=term-missing

# Check types
uv run mypy src/

# Check complexity
radon cc src/ -a -nb
radon mi src/ -nb
```

### Before Major Changes

```bash
# Create checkpoint
git tag checkpoint-$(date +%Y%m%d-%H%M)

# Or create a backup branch
git branch backup/before-hash-based-ids
```

### Handling Breaking Changes

For breaking changes (e.g., issue #1 - hash-based IDs):

1. Create detailed migration plan in issue comments
2. Work in long-lived feature branch
3. Add migration tooling before switching formats
4. Update CHANGELOG with breaking change notice
5. Bump version appropriately (v0.2.0 → v0.3.0 if needed)
6. Test migration on copy of .tissue directory

## Documentation Standards

### README.md Updates
- Keep "Quick Start" accurate with current commands
- Update feature list when adding capabilities
- Verify all code examples work
- Update roadmap when milestones complete

### CHANGELOG.md Format
Follow [Keep a Changelog](https://keepachangelog.com/):
```markdown
## [Unreleased]
### Added
- New features

### Changed
- Changes to existing functionality

### Deprecated
- Soon-to-be removed features

### Removed
- Removed features

### Fixed
- Bug fixes

### Security
- Security fixes
```

### PRD.md Updates
Update when:
- Data models change
- New commands added
- Storage structure changes
- Major architectural decisions

## Git Best Practices

### Commit Often
- Small, focused commits are better than large ones
- Each commit should be a coherent unit of work
- Commit messages tell the story of development

### Keep Main Clean
- Main branch should always build and pass tests
- Use feature branches for all work
- Merge only completed, tested work

### Never Push Without Permission
- All work stays local unless explicitly instructed
- Repository is for personal/private use
- No remote operations in autonomous mode

## Milestone Guidelines

### v0.2.0 Focus
- Hash-based IDs (breaking change)
- Merge conflict resolution
- Critical bug fixes
- Path resolution fixes

### v0.3.0 Focus
- Search functionality
- Dependencies between issues
- JSON output for scripting
- Configuration preferences

### v0.4.0 Focus
- Templates
- Bulk operations
- Git hooks
- Export/import

### v1.0.0 Focus
- Production-ready quality
- Comprehensive tests (80%+ coverage)
- Complete documentation
- CI/CD pipeline
- Performance validation

## Quality Gates

Before closing any issue, verify:

1. **Functionality** - Feature works as specified
2. **Tests** - New code has tests, all tests pass
3. **Documentation** - Changes documented in code and README
4. **Types** - Type hints present, mypy passes
5. **Complexity** - No new high-complexity functions
6. **Integration** - Works with existing features
7. **Edge Cases** - Error handling for invalid inputs
8. **Backwards Compatibility** - Existing .tissue dirs still work (unless breaking change explicitly planned)

## Session End Checklist

Before ending an autonomous session:

- [ ] All work committed to main branch
- [ ] Tests passing
- [ ] Issue(s) updated (closed or commented)
- [ ] CHANGELOG.md updated
- [ ] NEXT_STEPS.md updated with clear direction
- [ ] No uncommitted changes
- [ ] No untracked files (except ephemeral)
- [ ] Git log tells coherent story
- [ ] tissue list shows accurate issue states

## Emergency Procedures

### If Tests Fail
1. Fix the tests (don't skip or disable)
2. If tests reveal real issues, create bug issues
3. Don't merge broken code to main

### If Stuck on Issue
1. Comment on issue with blocking details
2. Create sub-issues if task too large
3. Move to different issue
4. Update NEXT_STEPS.md with context

### If Major Refactor Needed
1. Create detailed issue with refactor plan
2. Get explicit approval before proceeding
3. Use feature branch for large changes
4. Consider doing incrementally across multiple sessions

## Communication Style

When creating issues, comments, commits:
- **Be specific** - "Fix subdirectory paths" not "Fix bug"
- **Include context** - Why, not just what
- **Reference related work** - Link issues, commits
- **Think future** - Will you understand this in 6 months?
- **Be professional** - This is public-facing project

## Key Files Reference

- `README.md` - User-facing documentation
- `PRD.md` - Product requirements and technical specs
- `CHANGELOG.md` - Version history and changes
- `NEXT_STEPS.md` - Guidance for next session
- `pyproject.toml` - Project configuration and dependencies
- `.tissue/` - Issue tracking data (commit after changes)
- `src/tissue/` - Source code
- `tests/` - Test suite

## Success Metrics

A successful session achieves:
- ✅ One complete, tested feature or fix
- ✅ Clear git history with descriptive commits
- ✅ Updated documentation reflecting changes
- ✅ Issue tracking current and accurate
- ✅ Next steps clearly documented
- ✅ All tests passing
- ✅ No technical debt added

## Remember

You are building a tool for developers who value simplicity, reliability, and transparency. Every commit, every issue, every line of code should reflect these values. The git log and issue tracker tell the story of this project—make it a good one.

When in doubt:
1. Check existing issues for guidance
2. Look at recent commits for patterns
3. Read the tests to understand behavior
4. Update documentation to match reality
5. Ask questions in issue comments rather than making assumptions

**Most importantly:** Complete one thing well rather than starting many things partially.
