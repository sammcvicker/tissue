# Next Steps for Autonomous Development

## Immediate Priority (Start Here)

### Critical Bugs - Fix First
1. **Issue #20: Fix subdirectory path resolution** ⚠️ HIGH PRIORITY
   - Label/milestone/config commands fail from subdirectories
   - Breaks advertised "works like git" functionality
   - Should be quick win - just need to add `find_tissue_dir()` calls
   - Files: `src/tissue/cli/label.py`, `src/tissue/cli/milestone.py`, `src/tissue/cli/config.py`

2. **Issue #17: Add atomic file writes** ⚠️ DATA INTEGRITY
   - Prevents file corruption on interrupted writes
   - Critical for reliability
   - Use write-to-temp-then-rename pattern
   - Files: `src/tissue/storage/*.py`

### Quick Wins - Build Momentum
3. **Issue #6: Reduce cyclomatic complexity** ✨ GOOD-FIRST-ISSUE
   - Refactor complex edit functions
   - Good code cleanup task
   - Already identified in radon analysis
   - Will make code more maintainable

4. **Issue #12: Add --json output flag** ✨ GOOD-FIRST-ISSUE
   - Enable scripting and automation
   - Already implemented for `tissue view`
   - Extend to list commands
   - Straightforward feature addition

## Current State (Last Updated: 2025-11-05)

### What's Working
- ✅ Basic issue CRUD operations
- ✅ Label and milestone management
- ✅ Issue commands work from subdirectories
- ✅ Rich terminal output with colors
- ✅ Editor integration for long-form input
- ✅ Filtering and sorting
- ✅ 20 issues created for roadmap
- ✅ Comprehensive labels and milestones defined

### What's Broken
- ❌ Label/milestone/config commands from subdirectories (#20)
- ❌ File writes not atomic (#17)
- ❌ Error handling for corrupted JSON (#16)

### What's Missing
- ⬜ Comprehensive integration tests (#5)
- ⬜ Type coverage and mypy strict mode (#7)
- ⬜ CI/CD pipeline (#19)
- ⬜ Hash-based IDs for merge safety (#1)
- ⬜ Search functionality (#2)

## Milestone Status

### v0.2.0 - Hash-based IDs & Merge Safety (Due: 2025-02-01)
**Status:** Not started (2 open issues)
- Issue #1: Replace auto-increment IDs (breaking change, large effort)
- Issue #9: Merge conflict resolution documentation
- Issue #20: Subdirectory path fix (blocking)

**Recommendation:** Complete #20 first, then plan #1 carefully as it's a breaking change.

### v0.3.0 - Search & Discovery (Due: 2025-03-15)
**Status:** Not started (5 open issues)
Major features: search, dependencies, JSON output

### v0.4.0 - Templates & Bulk Operations (Due: 2025-04-30)
**Status:** Not started (5 open issues)
Major features: templates, bulk ops, git hooks, import/export

### v1.0.0 - Production Ready (Due: 2025-06-30)
**Status:** Not started (6 open issues)
Focus: testing, documentation, CI/CD, data integrity

## Suggested Task Order

### Week 1: Foundation & Quick Fixes
1. Fix #20 (subdirectory paths) - 1-2 hours
2. Fix #17 (atomic writes) - 2-3 hours
3. Add #16 (error handling) - 2-3 hours
4. Add #12 (JSON output) - 1-2 hours

### Week 2: Code Quality
5. Refactor #6 (complexity) - 3-4 hours
6. Add #7 (type coverage) - 2-3 hours
7. Start #5 (integration tests) - ongoing

### Week 3: Major Feature Planning
8. Plan #1 (hash-based IDs) - create migration strategy
9. Design #2 (search) - architecture decisions
10. Continue #5 (more tests)

### Week 4: Infrastructure
11. Set up #19 (CI/CD)
12. Complete #5 (test coverage to 80%)
13. Document #15 (performance characteristics)

## Development Notes

### Code Patterns to Follow
- Use Pydantic for all data models (already established)
- Click for CLI commands (already established)
- Rich for terminal output (already established)
- Storage classes for persistence (already established)
- Use `find_tissue_dir()` for path resolution (needs consistency fix!)

### Testing Strategy
- Unit tests for models and storage (`tests/test_models.py`, `tests/test_storage.py`)
- Integration tests for CLI commands (needs creation - #5)
- Use pytest fixtures for temp .tissue directories
- Mock editor calls in tests

### Documentation
- Keep README.md user-focused
- Keep PRD.md technical and detailed
- Keep CHANGELOG.md for version history
- Use docstrings for API documentation

## Open Questions / Decisions Needed

1. **Hash-based IDs (#1)**:
   - Should we use full SHA256 or shorter hash?
   - Migration strategy for existing repos?
   - Display format (show full or truncated)?

2. **Search (#2)**:
   - In-memory index vs. external library (whoosh, tantivy)?
   - Index persistence or rebuild each time?
   - Query syntax (simple text vs. advanced operators)?

3. **Breaking Changes**:
   - Version numbering for breaking changes?
   - Support for old format or require migration?
   - Migration tooling priority?

## Context for Next Session

This is the first autonomous session after initial setup. The repository has:
- Full issue tracking initialized (20 issues, 4 milestones, 8 labels)
- Working implementation of core features
- Identified bugs and technical debt
- Clear roadmap through v1.0.0

**Best starting point:** Issue #20 (subdirectory path fix)
- It's a critical bug affecting user experience
- It's clearly scoped and solvable
- Quick win to build momentum
- Unblocks other work

**After #20, move to:** Issue #17 (atomic writes) for data integrity, then pick up good-first-issues for momentum.

## Remember

- Work on ONE issue at a time
- Create branch, do work, test, merge, update issues
- Keep git log clean and descriptive
- Update this file after each session
- Commit all .tissue/ changes after updating issues

---
*Last updated: 2025-11-05 by initial setup session*
