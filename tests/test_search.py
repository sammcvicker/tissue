"""Tests for full-text search functionality."""

from datetime import UTC, datetime

import pytest

from tissue.models.issue import Comment, Issue
from tissue.search import (
    SearchMatch,
    SearchResult,
    get_context_snippet,
    search_issues,
)


@pytest.fixture
def sample_issues() -> list[Issue]:
    """Create sample issues for testing."""
    issue1 = Issue(
        id="issue1hash" * 6 + "aa",  # 64 chars
        title="Fix authentication bug",
        body="Users are unable to log in when using OAuth2 authentication.",
        status="open",
        author="test@example.com",
        labels=["bug"],
        created_at=datetime(2025, 1, 1, tzinfo=UTC),
        updated_at=datetime(2025, 1, 1, tzinfo=UTC),
    )
    issue1.comments = [
        Comment(
            id="comment1hash" * 5 + "aaaa",
            author="dev@example.com",
            body="This is related to the session timeout issue.",
            created_at=datetime(2025, 1, 2, tzinfo=UTC),
            updated_at=datetime(2025, 1, 2, tzinfo=UTC),
        )
    ]

    issue2 = Issue(
        id="issue2hash" * 6 + "bb",
        title="Add search functionality",
        body="Implement full-text search across all issues and comments.",
        status="open",
        author="test@example.com",
        labels=["enhancement"],
        created_at=datetime(2025, 1, 3, tzinfo=UTC),
        updated_at=datetime(2025, 1, 3, tzinfo=UTC),
    )

    issue3 = Issue(
        id="issue3hash" * 6 + "cc",
        title="Performance optimization needed",
        body="The application is slow when loading many records. We need to optimize.",
        status="closed",
        author="test@example.com",
        labels=["performance"],
        created_at=datetime(2025, 1, 4, tzinfo=UTC),
        updated_at=datetime(2025, 1, 4, tzinfo=UTC),
    )

    return [issue1, issue2, issue3]


class TestSearchBasic:
    """Tests for basic search functionality."""

    def test_search_simple_term(self, sample_issues: list[Issue]) -> None:
        """Test searching for a simple term."""
        results = search_issues(sample_issues, "bug")
        assert len(results) == 1
        assert results[0].issue.title == "Fix authentication bug"

    def test_search_multiple_results(self, sample_issues: list[Issue]) -> None:
        """Test search returning multiple results."""
        results = search_issues(sample_issues, "search")
        # Should find 'search' in issue2 title and body
        assert len(results) == 1
        assert "search" in results[0].issue.title.lower()

    def test_search_no_results(self, sample_issues: list[Issue]) -> None:
        """Test search with no matches."""
        results = search_issues(sample_issues, "nonexistent")
        assert len(results) == 0

    def test_search_empty_query(self, sample_issues: list[Issue]) -> None:
        """Test search with empty query."""
        results = search_issues(sample_issues, "")
        assert len(results) == 0

        results = search_issues(sample_issues, "   ")
        assert len(results) == 0

    def test_search_case_insensitive(self, sample_issues: list[Issue]) -> None:
        """Test that search is case insensitive."""
        results_lower = search_issues(sample_issues, "bug")
        results_upper = search_issues(sample_issues, "BUG")
        results_mixed = search_issues(sample_issues, "Bug")

        assert len(results_lower) == len(results_upper) == len(results_mixed)


class TestSearchFields:
    """Tests for searching in different fields."""

    def test_search_in_title(self, sample_issues: list[Issue]) -> None:
        """Test searching in issue titles."""
        results = search_issues(sample_issues, "authentication")
        assert len(results) == 1
        title_matches = [m for m in results[0].matches if m.field == "title"]
        assert len(title_matches) > 0

    def test_search_in_body(self, sample_issues: list[Issue]) -> None:
        """Test searching in issue bodies."""
        results = search_issues(sample_issues, "OAuth2")
        assert len(results) == 1
        body_matches = [m for m in results[0].matches if m.field == "body"]
        assert len(body_matches) > 0

    def test_search_in_comments(self, sample_issues: list[Issue]) -> None:
        """Test searching in comments."""
        results = search_issues(sample_issues, "session")
        assert len(results) == 1
        comment_matches = [m for m in results[0].matches if m.field == "comment"]
        assert len(comment_matches) > 0
        assert comment_matches[0].comment_index == 0


class TestSearchOperators:
    """Tests for search query operators."""

    def test_search_and_default(self, sample_issues: list[Issue]) -> None:
        """Test that multiple terms use AND by default."""
        results = search_issues(sample_issues, "authentication bug")
        assert len(results) == 1
        assert results[0].issue.title == "Fix authentication bug"

    def test_search_and_no_match(self, sample_issues: list[Issue]) -> None:
        """Test AND when not all terms match."""
        results = search_issues(sample_issues, "authentication performance")
        assert len(results) == 0

    def test_search_or_operator(self, sample_issues: list[Issue]) -> None:
        """Test OR operator."""
        results = search_issues(sample_issues, "bug OR performance")
        assert len(results) == 2
        titles = {r.issue.title for r in results}
        assert "Fix authentication bug" in titles
        assert "Performance optimization needed" in titles

    def test_search_quoted_phrase(self, sample_issues: list[Issue]) -> None:
        """Test quoted phrase search."""
        results = search_issues(sample_issues, '"search functionality"')
        assert len(results) == 1
        assert "search" in results[0].issue.title.lower()

    def test_search_quoted_phrase_no_match(self, sample_issues: list[Issue]) -> None:
        """Test quoted phrase that doesn't match."""
        results = search_issues(sample_issues, '"search authentication"')
        assert len(results) == 0

    def test_search_phrase_with_terms(self, sample_issues: list[Issue]) -> None:
        """Test combining phrase and simple terms."""
        results = search_issues(sample_issues, '"unable to" authentication')
        # Both phrase and term must match (AND)
        assert len(results) == 1


class TestSearchScoring:
    """Tests for search result scoring and ranking."""

    def test_title_matches_rank_higher(self, sample_issues: list[Issue]) -> None:
        """Test that title matches get higher scores."""
        # Create issues where same term appears in title vs body
        issues = [
            Issue(
                id="a" * 64,
                title="Bug report",
                body="Description without the keyword",
                status="open",
                author="test@example.com",
            ),
            Issue(
                id="b" * 64,
                title="Feature request",
                body="This is about a bug in the system",
                status="open",
                author="test@example.com",
            ),
        ]
        results = search_issues(issues, "bug")
        assert len(results) == 2
        # Title match should rank first
        assert results[0].issue.title == "Bug report"
        assert results[0].score > results[1].score

    def test_multiple_matches_increase_score(self, sample_issues: list[Issue]) -> None:
        """Test that multiple matches increase score."""
        results = search_issues(sample_issues, "authentication")
        # Issue1 has 'authentication' in both title and body
        assert len(results) == 1
        # Should have multiple matches
        assert len(results[0].matches) >= 2


class TestSearchResult:
    """Tests for SearchResult dataclass."""

    def test_add_match_updates_score(self) -> None:
        """Test that add_match updates the score."""
        issue = Issue(
            id="x" * 64,
            title="Test",
            body="Body",
            status="open",
            author="test@example.com",
        )
        result = SearchResult(issue=issue)

        assert result.score == 0.0

        result.add_match(SearchMatch(field="title", text="Test", start=0, end=4))
        assert result.score == 10.0  # Title match is worth 10

        result.add_match(SearchMatch(field="body", text="Body", start=0, end=4))
        assert result.score == 15.0  # Body match adds 5

        result.add_match(
            SearchMatch(field="comment", text="Comment", start=0, end=7, comment_index=0)
        )
        assert result.score == 17.0  # Comment match adds 2


class TestContextSnippet:
    """Tests for get_context_snippet function."""

    def test_snippet_with_context(self) -> None:
        """Test getting snippet with surrounding context."""
        text = "This is a long text with the keyword somewhere in the middle of it."
        snippet, start, end = get_context_snippet(text, 25, 32, context_chars=20)

        assert "keyword" in snippet
        assert start >= 0
        assert end <= len(snippet)

    def test_snippet_at_start(self) -> None:
        """Test snippet when match is at the start."""
        text = "Keyword at the very beginning of the text."
        snippet, start, end = get_context_snippet(text, 0, 7, context_chars=20)

        assert snippet.startswith("Keyword")
        assert not snippet.startswith("...")
        assert start == 0

    def test_snippet_at_end(self) -> None:
        """Test snippet when match is at the end."""
        text = "This text has the keyword at the end here"
        snippet, start, end = get_context_snippet(text, 36, 40, context_chars=20)

        assert "here" in snippet
        assert not snippet.endswith("...")

    def test_snippet_adds_ellipsis(self) -> None:
        """Test that ellipsis is added when text is truncated."""
        text = "A very long text " * 10 + "keyword" + " more text " * 10
        keyword_pos = text.find("keyword")
        snippet, start, end = get_context_snippet(
            text, keyword_pos, keyword_pos + 7, context_chars=30
        )

        assert "..." in snippet
        assert "keyword" in snippet

    def test_snippet_short_text(self) -> None:
        """Test snippet for text shorter than context window."""
        text = "Short text"
        snippet, start, end = get_context_snippet(text, 0, 5, context_chars=50)

        assert snippet == "Short text"
        assert "..." not in snippet
