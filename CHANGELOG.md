# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed
- CI failures due to MyPy type checking and Ruff linting errors (#085aa2e5)
  - Fixed missing import in `bulk.py` for forward reference to `IssueStorage`
  - Fixed generic type parameters in `bulk.py` for `dict` annotation
  - Fixed variable shadowing issue in `issue.py` that caused MyPy assignment errors
  - Cleaned up unused imports (`short_hash`, `confirm_bulk_operation`)
  - Removed unused variables across test files and source code
  - Applied consistent code formatting with `ruff format`
  - All MyPy checks now pass in strict mode
  - All Ruff linting checks now pass with zero errors

### Added
- Bulk operations for issues (#1d56a2b6)
  - Close multiple issues: `tissue close abc123 def456 --comment "Fixed in v1.0"`
  - Edit multiple issues: `tissue edit abc123 def456 --add-label urgent`
  - Reopen multiple issues: `tissue reopen abc123 def456`
  - Delete issues: `tissue delete abc123 --force`
  - Filter-based selection: `tissue close --label bug --milestone v1.0`
  - Confirmation prompts with `--yes` to skip
  - Requires `--force` for destructive operations on >5 issues
  - Transaction-like behavior: validates all before applying changes
  - Skips already-closed/open issues with warnings
  - 19 comprehensive tests for bulk functionality
- Issue templates for streamlined issue creation (#63ce7029)
  - Create reusable templates with `tissue template create <name>`
  - Templates support default labels, assignees, milestone, title prefix, and body
  - Use templates when creating issues: `tissue create --template bug-report`
  - Template values merge with command-line options (CLI takes precedence)
  - Manage templates: `tissue template list`, `show`, `edit`, `delete`
  - Templates stored as Markdown with YAML frontmatter in `.tissue/templates/`
  - JSON output support for all template commands
  - Shell completion for template names
  - 29 comprehensive tests for template functionality
  - Added PyYAML dependency for frontmatter parsing
- Issue dependencies and blocking relationships (#11)
  - Track which issues block other issues with `--blocked-by` and `--blocks` options
  - Edit dependencies: `tissue edit <id> --blocked-by <blocker-id>`
  - Remove dependencies: `tissue edit <id> --remove-blocked-by <blocker-id>`
  - View dependencies in issue detail view (`tissue view <id>`)
  - Filter issues: `tissue list --blocked` or `--unblocked`
  - Circular dependency detection prevents invalid dependency chains
  - Warning when closing issues that block other open issues
  - Use `--force` flag to close blocking issues anyway
  - Reciprocal updates: adding A blocks B automatically adds B blocked-by A
  - 28 comprehensive tests for dependency functionality
- Configuration for display preferences (#14)
  - New `tissue config list` command shows all configuration options
  - New `tissue config get <key>` command gets a configuration value
  - New `tissue config set <key> <value>` command sets a configuration value
  - Nested key support with dot notation (e.g., `display.date_format`)
  - Display settings: date_format (relative/absolute/iso), color_output, max_title_length, table_style
  - Respects NO_COLOR environment variable for accessibility
  - 11 comprehensive tests for configuration functionality
- Shell completion for Bash, Zsh, and Fish (#18)
  - New `tissue completion <shell>` command generates completion scripts
  - Dynamic completion for issue IDs with title hints
  - Dynamic completion for label names with descriptions
  - Dynamic completion for milestone names with titles
  - All issue-related commands support tab completion
  - 17 comprehensive tests for completion functionality
- Full-text search functionality across issues and comments (#2)
  - New `tissue search <query>` command for searching
  - Searches through issue titles, bodies, and comments
  - Supports AND (default), OR operators, and quoted phrases
  - Results sorted by relevance with title matches ranked higher
  - Context snippets with highlighted matching terms
  - Filter by status with `--status open|closed|all`
  - Limit results with `--limit N`
  - JSON output support with `--json` flag
  - 22 comprehensive tests for search functionality
- **BREAKING**: Hash-based issue IDs for conflict-free merging (#1)
  - Issue IDs are now SHA256 hashes derived from content (title, author, body, timestamp)
  - Comment IDs are also hash-based
  - Use short hash prefixes (e.g., `a1b2c3d4`) instead of integer IDs in commands
  - Tissue resolves unique short prefixes to full 64-character hashes
  - Issue files are now named by their hash (e.g., `a1b2c3d4...64chars.json`)
  - Config no longer tracks `next_issue_id` or `next_comment_id`
- Migration tool for upgrading existing repositories (#1)
  - `tissue migrate` command converts integer IDs to hash-based IDs
  - Includes dry-run mode (`--dry-run`) to preview changes
  - Creates automatic backup before migration
  - Migrates all issues and their comments
  - Updates config.json to remove ID counters
- Hash utility functions (#1)
  - `generate_content_hash()` for creating deterministic hashes from data
  - `short_hash()` for getting display-friendly 8-character prefixes
  - `find_by_short_hash()` for resolving short prefixes to full hashes
- CI/CD workflows for automated testing and releases (#19)
  - GitHub Actions workflow for testing (runs on push/PR to main)
  - Tests run on Ubuntu, macOS, and Windows with Python 3.13
  - Automated pytest with coverage reporting to Codecov
  - Mypy type checking in CI
  - Ruff linting and formatting checks
  - Radon complexity checking (enforces average grade A/B)
  - Automated release workflow (builds and publishes to PyPI on version tags)
  - GitHub release creation with changelog extraction
  - Dependabot configuration for automated dependency updates
  - Added CI badges to README (test status, coverage, Python version, license)
  - Comprehensive CONTRIBUTING.md guide with development setup, quality standards, and PR process
- Development tooling configuration (#19)
  - Added pytest-cov for test coverage reporting (configured for 80% minimum)
  - Added ruff for fast linting and formatting (configured with common rules)
  - Added radon for cyclomatic complexity analysis
  - Configured ruff with PEP 8, pyflakes, isort, pyupgrade, bugbear, and simplify rules
  - Added pytest configuration with strict markers and coverage exclusions
  - All development dependencies now in pyproject.toml dev group
- Comprehensive CLI integration tests (#5)
  - Added 17 end-to-end integration tests covering full CLI workflows
  - Test complete issue lifecycle (create, edit, view, close, reopen, comment)
  - Test label management and filtering
  - Test milestone management
  - Test JSON output mode
  - Test error handling for non-existent resources
  - Created reusable test fixtures and helpers for CLI testing
  - All 67 tests passing (50 unit + 17 integration)
- Merge conflict resolution guide and best practices (#9)
  - Created comprehensive MERGE_CONFLICTS.md documentation
  - Covers common conflict scenarios (comments, labels, ID collisions)
  - Provides step-by-step resolution instructions for each scenario
  - Includes prevention strategies and best practices
  - Documents emergency recovery procedures
  - Added git branch workflow section to README
  - Quick reference for validating and resolving conflicts
- Type safety improvements with mypy strict mode (#7)
  - Added py.typed marker for PEP 561 compliance
  - Configured mypy with strict type checking in pyproject.toml
  - Added return type annotations to all CLI command functions
  - Fixed type hint for ConfigStorage.get() method to properly handle Any
  - Fixed Rich console.print() call that incorrectly used file parameter
  - All 23 source files now pass mypy strict mode checks
  - Improved IDE autocomplete and error detection
  - Better code maintainability with explicit type contracts

### Changed
- Improved code quality with ruff linting (#19)
  - Fixed exception handling to use proper `raise ... from` syntax
  - Removed ambiguous single-letter variable names (l -> lbl, existing)
  - Fixed duplicate console import in issue.py
  - Removed unused variables in test files
  - Applied ruff auto-formatting across entire codebase
  - All code now passes ruff linting with zero errors
- Reduced cyclomatic complexity in edit functions (#6)
  - Extracted validation logic into separate helper functions
  - Separated update logic into dedicated functions
  - Improved code maintainability and testability
  - All functions now at complexity B or better (previously had C-level complexity)
  - Average complexity improved from C (10.3) to A (2.7)

### Added
- Comprehensive issue tracking system with 20 issues across 4 milestones
- Label system with 8 predefined labels (bug, enhancement, refactor, etc.)
- Autonomous agent operating manual (CLAUDE.md)
- Development guidance and next steps tracking (NEXT_STEPS.md)
- Changelog for tracking version history
- JSON output flag for all list commands (#12)
  - `tissue list --json` outputs issues as JSON array
  - `tissue label list --json` outputs labels as JSON array
  - `tissue milestone list --json` outputs milestones with open issue counts
  - Enables scripting, CI/CD integration, and external tool integration
  - Empty results output `[]` instead of human-readable message
  - Documented in README with jq usage examples
- Atomic file writes with write-then-rename pattern (#17)
  - Prevents data corruption on interrupted writes (crash, ctrl+c, disk full)
  - Uses temporary files with fsync to ensure data integrity
  - Automatic cleanup of temporary files on error
  - Comprehensive tests for atomic write behavior
- Graceful error handling for corrupted or invalid JSON files (#16)
  - Custom exception classes: CorruptedFileError and ValidationFailedError
  - Clear error messages with file path and error location
  - Recovery suggestions (restore from git, delete file, manual repair)
  - Handles invalid JSON syntax, truncated files, missing fields, wrong data types
  - Permission error handling with helpful diagnostics
  - 10 comprehensive tests for error scenarios

### Changed
- All storage operations now use atomic writes for data integrity
- JSONStorage.write_raw() now uses atomic_write_json() helper
- ListStorage.save() now uses atomic_write_json() helper
- JSONStorage.read_raw() and load() now raise descriptive errors on corruption
- ListStorage.load() now raises descriptive errors on corruption
- IssueStorage.list_all() continues to skip corrupted files gracefully

### Fixed
- Fix subdirectory path resolution for label, milestone, and config commands (#20)
  - Label commands now work from any subdirectory within a repository
  - Milestone commands now work from any subdirectory within a repository
  - All storage operations now consistently use `find_tissue_dir()` for path resolution
  - Removed dependency on relative `config.tissue_dir` path that caused failures from subdirectories
- Data corruption vulnerability in file writes (#17)
  - File writes now atomic, preventing partial writes and corruption
  - Safe concurrent reads during write operations
  - Platform-safe rename handling (POSIX and Windows)
- Unhelpful error messages when JSON files are corrupted (#16)
  - Commands now show clear error messages with recovery suggestions
  - Users can identify and fix corrupted files quickly
  - No more crashes with cryptic Python tracebacks

## [0.1.0] - 2025-11-05

### Added
- Initial release of tissue issue tracker
- Issue management (create, list, view, edit, close, reopen, comment)
- Label management (create, list, edit, delete)
- Milestone management (create, list, edit, close, reopen, delete)
- Configuration management (init, get, set)
- Rich terminal output with colored tables
- Editor integration for long-form input
- Filtering and sorting for issue lists
- Subdirectory support (works from any directory in repo, like git)
- JSON output for `tissue view` command
- Pydantic models for data validation
- Click-based CLI interface

### Known Issues
- Missing comprehensive integration tests (see #5)
- High cyclomatic complexity in some edit functions (see #6)

## Project Status

**Current Focus:** v0.4.0 - Templates & Bulk Operations

**Completed: v0.3.0** (Search & Discovery)
- ✅ Full-text search across issues and comments (#2)
- ✅ Bash/zsh/fish completion scripts (#18)
- ✅ Issue dependencies (#11)
- ✅ Configuration preferences (#14)

**Completed: v0.2.0** (Hash-based IDs & Merge Safety)
- ✅ Replace auto-incrementing IDs with content hashes (#1)
- ✅ Migration tool for existing repositories
- ✅ Improve merge conflict resolution (#9)
- ✅ Fix subdirectory path resolution (#20)
- ✅ Add atomic file writes (#17)

**Next Milestone:** v0.4.0
- ✅ Issue templates (#63ce7029)
- ✅ Bulk operations (#1d56a2b6)
- Git hooks integration (#d793f3bd)
- Import/Export functionality (#9ef99139, #eb744770)

**Future Milestones:**
- v1.0.0: Production Ready

---

## Version History Notes

### Version Numbering
- **Major (X.0.0)**: Breaking changes to data format or API
- **Minor (0.X.0)**: New features, non-breaking changes
- **Patch (0.0.X)**: Bug fixes, documentation updates

### Release Process
1. Update version in `pyproject.toml`
2. Update CHANGELOG.md with version and date
3. Commit: `git commit -m "Release vX.Y.Z"`
4. Tag: `git tag -a vX.Y.Z -m "Release vX.Y.Z"`
5. Build: `uv build`
6. (Optional) Publish: `pipx install dist/tissue-X.Y.Z-py3-none-any.whl`

[unreleased]: https://github.com/sammcvicker/tissue/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/sammcvicker/tissue/releases/tag/v0.1.0
