# Contributing to Tissue

Thank you for your interest in contributing to Tissue! This document provides guidelines and instructions for contributing to the project.

## Getting Started

### Development Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/sammcvicker/tissue.git
   cd tissue
   ```

2. **Install uv** (if not already installed)
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

3. **Install dependencies**
   ```bash
   uv sync --all-groups
   ```

4. **Verify setup**
   ```bash
   uv run pytest
   uv run mypy src/
   uv run ruff check src/ tests/
   ```

### Development Workflow

1. **Create a feature branch**
   ```bash
   git checkout -b feat/your-feature-name
   # or: fix/bug-description
   # or: docs/documentation-update
   ```

2. **Make your changes**
   - Write code following existing patterns
   - Add tests for new functionality
   - Update documentation as needed

3. **Run quality checks**
   ```bash
   # Run tests
   uv run pytest --cov=tissue --cov-report=term-missing

   # Type checking
   uv run mypy src/

   # Linting and formatting
   uv run ruff check src/ tests/ --fix
   uv run ruff format src/ tests/

   # Complexity check
   uv run radon cc src/ -a -nb --total-average
   ```

4. **Commit your changes**
   ```bash
   git add .
   git commit -m "feat: add new feature description"
   ```

5. **Push and create a pull request**
   ```bash
   git push origin feat/your-feature-name
   ```

## Quality Standards

All contributions must meet these standards:

### Testing
- **Minimum 80% test coverage** for new code
- All tests must pass: `uv run pytest`
- Add both unit tests and integration tests where appropriate
- Use descriptive test names that explain what is being tested

### Type Safety
- **All functions must have type hints** for parameters and return values
- Code must pass mypy strict mode: `uv run mypy src/`
- Use proper type annotations (no `Any` unless absolutely necessary)

### Code Style
- **Follow PEP 8** style guidelines
- Code must pass ruff linting: `uv run ruff check src/ tests/`
- Use ruff formatting: `uv run ruff format src/ tests/`
- Maximum line length: 100 characters (handled by formatter)

### Complexity
- **Keep functions simple** (cyclomatic complexity B or better)
- Average project complexity must remain at grade A
- Check with: `radon cc src/ -a -nb --total-average`
- Refactor complex functions into smaller, focused functions

### Documentation
- **All public functions must have docstrings** following Google style
- Update README.md if adding user-facing features
- Update CHANGELOG.md following [Keep a Changelog](https://keepachangelog.com/)
- Include code examples in docstrings where helpful

## Commit Message Guidelines

We follow [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Types
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `refactor`: Code refactoring (no functional changes)
- `test`: Adding or updating tests
- `chore`: Maintenance tasks (deps, CI, etc.)
- `perf`: Performance improvements

### Examples
```
feat(search): add full-text search across issues

Implements search functionality using in-memory indexing.
Searches across issue titles, bodies, and comments.

Closes #2

fix(storage): handle corrupted JSON files gracefully

Added try-catch blocks and helpful error messages when
JSON files are corrupted or invalid.

Fixes #16
```

## Issue Tracking with Tissue

We use Tissue to track our own issues! To contribute:

1. **Browse open issues**
   ```bash
   tissue list --status open
   ```

2. **Find a good starting point**
   ```bash
   tissue list --label good-first-issue
   ```

3. **View issue details**
   ```bash
   tissue view <issue-id>
   ```

4. **Comment on an issue you're working on**
   ```bash
   tissue comment <issue-id> --body "Working on this in branch feat/..."
   ```

## Pull Request Process

1. **Ensure all quality checks pass** (tests, types, linting, complexity)
2. **Update documentation** (README, docstrings, CHANGELOG)
3. **Write a clear PR description** explaining:
   - What changes you made
   - Why you made them
   - How to test them
4. **Link related issues** (e.g., "Closes #123")
5. **Respond to review feedback** promptly and professionally

### PR Requirements
- All CI checks must pass
- At least one approving review
- No merge conflicts with main branch
- CHANGELOG.md updated
- Documentation updated if needed

## Code Review Guidelines

### As a Reviewer
- Be constructive and respectful
- Focus on code quality, not personal preferences
- Ask questions rather than make demands
- Recognize good work with positive comments
- Test the changes locally when possible

### As an Author
- Respond to all comments
- Ask for clarification if feedback is unclear
- Make requested changes or explain why not
- Mark conversations as resolved after addressing
- Be open to suggestions and learning

## Release Process

Releases are automated via GitHub Actions:

1. **Update CHANGELOG.md** with version and release notes
2. **Update version in pyproject.toml**
3. **Create and push a tag**
   ```bash
   git tag -a v0.2.0 -m "Release v0.2.0: Hash-based IDs"
   git push origin v0.2.0
   ```
4. **GitHub Actions will:**
   - Run all tests
   - Build the package
   - Publish to PyPI
   - Create a GitHub release

## Development Tips

### Running Tissue on Itself
Tissue is self-hosted! Use it for development:

```bash
# List all issues
tissue list

# View a specific issue
tissue view 1

# Create a new issue for a bug you found
tissue create --title "Bug: describe the bug" --label bug

# Comment on your progress
tissue comment 5 --body "Fixed by implementing..."

# Close an issue when done
tissue close 5
```

### Project Structure
```
tissue/
├── src/tissue/
│   ├── cli/          # Click CLI commands
│   ├── models/       # Pydantic data models
│   ├── storage/      # JSON file storage layer
│   └── utils/        # Utilities (display, time, editor)
├── tests/            # Pytest test suite
├── .github/          # GitHub Actions workflows
└── .tissue/          # Self-hosted issue tracking!
```

### Key Design Principles
1. **Git-friendly**: All data in JSON for readable diffs
2. **Atomic writes**: Use write-then-rename pattern
3. **Path resolution**: Work from any subdirectory
4. **Rich output**: Beautiful terminal UI with colors
5. **Type safety**: Full mypy strict mode compliance
6. **Simplicity**: No database, no server, no complexity

## Getting Help

- **Questions?** Open an issue with the `question` label
- **Bug reports?** Use the `bug` label and include reproduction steps
- **Feature ideas?** Use the `enhancement` label with detailed description
- **Want to contribute but unsure where?** Look for `good-first-issue` label

## Code of Conduct

- Be respectful and inclusive
- Focus on constructive feedback
- Welcome newcomers and help them learn
- Assume good intentions
- No harassment, discrimination, or offensive behavior

## License

By contributing to Tissue, you agree that your contributions will be licensed under the MIT License.

---

Thank you for contributing to Tissue! Your efforts help make local issue tracking better for everyone.
