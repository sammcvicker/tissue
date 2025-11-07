# Next Steps for Autonomous Development

## Immediate Priority (Start Here)

### Quick Wins - Build Momentum
1. ✅ **Issue #6: Reduce cyclomatic complexity** - COMPLETED
   - Refactored complex edit functions
   - All functions now at complexity B or better
   - Average complexity improved from C (10.3) to A (2.7)

2. ✅ **Issue #7: Add type coverage and mypy strict mode** - COMPLETED
   - Added py.typed marker for PEP 561 compliance
   - Configured mypy with comprehensive strict mode settings
   - Added return type annotations to all 34 CLI command functions
   - Fixed type issues in ConfigStorage and CLI modules
   - All 23 source files now pass mypy strict checks with zero errors

3. ✅ **Issue #9: Merge conflict resolution documentation** - COMPLETED
   - Created comprehensive MERGE_CONFLICTS.md guide
   - Covers 4 common conflict scenarios with step-by-step resolutions
   - Added prevention strategies and best practices
   - Updated README with git branch workflow section
   - Provides stopgap guidance until hash-based IDs implemented

## Current State (Last Updated: 2025-11-07)

### What's Working
- ✅ Basic issue CRUD operations
- ✅ Label and milestone management
- ✅ All commands work from subdirectories (fixed #20)
- ✅ Rich terminal output with colors
- ✅ Editor integration for long-form input
- ✅ Filtering and sorting
- ✅ 20 issues created for roadmap
- ✅ Comprehensive labels and milestones defined
- ✅ Atomic file writes for data integrity (fixed #17)
- ✅ Graceful error handling for corrupted JSON (fixed #16)
- ✅ JSON output for all list commands (fixed #12)
- ✅ Type safety with mypy strict mode (fixed #7)
- ✅ Reduced cyclomatic complexity across codebase (fixed #6)

### What's Broken
- No critical bugs currently open!

### What's Missing
- ⬜ Comprehensive integration tests (#5)
- ⬜ CI/CD pipeline (#19)
- ⬜ Hash-based IDs for merge safety (#1)
- ⬜ Search functionality (#2)

## Milestone Status

### v0.2.0 - Hash-based IDs & Merge Safety (Due: 2025-02-01)
**Status:** In progress (1 open issue, 2 completed)
- Issue #1: Replace auto-increment IDs (breaking change, large effort)
- ✅ Issue #9: Merge conflict resolution documentation (COMPLETED)
- ✅ Issue #20: Subdirectory path fix (COMPLETED)

**Recommendation:** Plan #1 carefully as it's a breaking change requiring migration tooling.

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
1. ✅ Fix #20 (subdirectory paths) - COMPLETED
2. ✅ Fix #17 (atomic writes) - COMPLETED
3. ✅ Fix #16 (error handling) - COMPLETED
4. ✅ Add #12 (JSON output) - COMPLETED

### Week 2: Code Quality
5. ✅ Refactor #6 (complexity) - COMPLETED
6. ✅ Add #7 (type coverage) - COMPLETED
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

**Just completed:** Issue #9 (merge conflict resolution documentation)
- Created comprehensive MERGE_CONFLICTS.md guide (319 lines)
- Documented 4 common conflict scenarios:
  - Different comments added to same issue
  - Different label changes
  - ID collisions from parallel branch work
  - Status vs. content changes
- Provided step-by-step resolution instructions for each scenario
- Included prevention strategies (branch-per-issue workflow, communication)
- Added emergency recovery procedures and validation checklist
- Updated README.md with "Working with Git Branches" section
- Added best practices and workflow examples
- All 50 tests continue to pass
- Provides clear guidance for teams until hash-based IDs (#1) implemented

**Previous completions:**
- Issue #7 (type coverage and mypy strict mode) - Full type safety with zero errors
- Issue #6 (complexity reduction) - Refactored edit functions, improved from C to A complexity
- Issue #12 (JSON output) - Added --json flag to all list commands
- Issue #16 (handle corrupted JSON) - Graceful error handling with helpful messages
- Issue #17 (atomic file writes) - Write-then-rename pattern with fsync
- Issue #20 (subdirectory path fix) - All commands work from any subdirectory

The repository has:
- Full issue tracking initialized (20 issues, 4 milestones, 8 labels)
- Working implementation of core features with data integrity guarantees
- Robust atomic file writes preventing corruption
- Graceful error handling with helpful recovery suggestions
- JSON output for automation and scripting
- Type safety with mypy strict mode
- Low cyclomatic complexity (average A rating)
- 50 comprehensive tests
- Clear roadmap through v1.0.0

**Best starting point for next session:** Issue #1 (hash-based IDs) or Issue #5 (integration tests)
- Issue #1 is the only remaining issue for v0.2.0 milestone but requires careful planning
  - Breaking change requiring migration tooling
  - Should create detailed implementation plan first
  - Consider creating sub-issues for: design, implementation, migration, testing
- Issue #5 is good for v1.0.0 progress
  - Currently have 50 unit tests, need integration tests for CLI commands
  - Will ensure end-to-end functionality works correctly
  - Use pytest fixtures for temp .tissue directories
  - Mock editor calls in tests

**Other good choices:**
- Issue #14 (configuration preferences) for v0.3.0 milestone progress
- Issue #18 (bash/zsh completion) - good-first-issue for v0.3.0 milestone
- Issue #2 (full-text search) - major feature for v0.3.0

## Remember

- Work on ONE issue at a time
- Create branch, do work, test, merge, update issues
- Keep git log clean and descriptive
- Update this file after each session
- Commit all .tissue/ changes after updating issues

---
*Last updated: 2025-11-07 after completing issue #9*
