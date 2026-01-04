"""Full-text search functionality for issues and comments."""

import re
from dataclasses import dataclass, field

from tissue.models.issue import Issue


@dataclass
class SearchMatch:
    """A location where a search term matched."""

    field: str  # 'title', 'body', or 'comment'
    text: str  # The full text that matched
    start: int  # Start position of match
    end: int  # End position of match
    comment_index: int | None = None  # Index of comment if match is in a comment


@dataclass
class SearchResult:
    """A search result for an issue."""

    issue: Issue
    matches: list[SearchMatch] = field(default_factory=list)
    score: float = 0.0

    def add_match(self, match: SearchMatch) -> None:
        """Add a match and update score."""
        self.matches.append(match)
        # Title matches are worth more
        if match.field == "title":
            self.score += 10.0
        elif match.field == "body":
            self.score += 5.0
        else:  # comment
            self.score += 2.0


def _tokenize(text: str) -> list[str]:
    """Split text into lowercase tokens.

    Args:
        text: Text to tokenize

    Returns:
        List of lowercase tokens
    """
    # Split on non-alphanumeric characters, keep only non-empty tokens
    return [t.lower() for t in re.split(r"[^\w]+", text) if t]


def _parse_query(query: str) -> tuple[list[str], list[list[str]], bool]:
    """Parse a search query into terms and phrases.

    Supports:
    - Simple terms: word1 word2 (AND by default)
    - Quoted phrases: "exact phrase"
    - OR operator: term1 OR term2
    - Parentheses for grouping: (term1 OR term2) AND term3

    Args:
        query: Search query string

    Returns:
        Tuple of (simple_terms, phrases, is_or_query)
        - simple_terms: List of individual search terms
        - phrases: List of phrase token lists (for quoted phrases)
        - is_or_query: True if query contains OR operator
    """
    simple_terms: list[str] = []
    phrases: list[list[str]] = []
    is_or_query = " OR " in query

    # Extract quoted phrases first
    phrase_pattern = r'"([^"]+)"'
    for match in re.finditer(phrase_pattern, query):
        phrase_text = match.group(1)
        phrase_tokens = _tokenize(phrase_text)
        if phrase_tokens:
            phrases.append(phrase_tokens)

    # Remove quoted phrases and OR operator from query
    remaining = re.sub(phrase_pattern, "", query)
    remaining = remaining.replace(" OR ", " ")

    # Tokenize remaining text
    simple_terms = _tokenize(remaining)

    return simple_terms, phrases, is_or_query


def _text_contains_phrase(text: str, phrase_tokens: list[str]) -> list[tuple[int, int]]:
    """Check if text contains a phrase (sequence of tokens).

    Args:
        text: Text to search in
        phrase_tokens: List of tokens that must appear in sequence

    Returns:
        List of (start, end) positions where phrase was found
    """
    if not phrase_tokens:
        return []

    text_lower = text.lower()
    matches: list[tuple[int, int]] = []

    # Build a regex pattern for the phrase
    # Allow flexible whitespace between tokens
    pattern = r"\b" + r"\s+".join(re.escape(t) for t in phrase_tokens) + r"\b"

    for match in re.finditer(pattern, text_lower):
        matches.append((match.start(), match.end()))

    return matches


def _text_contains_term(text: str, term: str) -> list[tuple[int, int]]:
    """Check if text contains a term.

    Args:
        text: Text to search in
        term: Term to find

    Returns:
        List of (start, end) positions where term was found
    """
    text_lower = text.lower()
    term_lower = term.lower()
    matches: list[tuple[int, int]] = []

    # Use word boundary matching
    pattern = r"\b" + re.escape(term_lower) + r"\b"

    for match in re.finditer(pattern, text_lower):
        matches.append((match.start(), match.end()))

    return matches


def _search_text(
    text: str,
    terms: list[str],
    phrases: list[list[str]],
    is_or_query: bool,
) -> list[tuple[int, int]]:
    """Search text for terms and phrases.

    Args:
        text: Text to search in
        terms: List of simple terms
        phrases: List of phrase token lists
        is_or_query: If True, match any term/phrase; if False, match all

    Returns:
        List of (start, end) positions for all matches
    """
    all_matches: list[tuple[int, int]] = []
    term_matched: list[bool] = []
    phrase_matched: list[bool] = []

    # Search for each term
    for term in terms:
        term_matches = _text_contains_term(text, term)
        term_matched.append(len(term_matches) > 0)
        all_matches.extend(term_matches)

    # Search for each phrase
    for phrase in phrases:
        phrase_matches = _text_contains_phrase(text, phrase)
        phrase_matched.append(len(phrase_matches) > 0)
        all_matches.extend(phrase_matches)

    # Check if query is satisfied
    if is_or_query:
        # OR: at least one term or phrase must match
        if not (any(term_matched) or any(phrase_matched)):
            return []
    else:
        # AND: all terms and phrases must match
        if not (all(term_matched) and all(phrase_matched)):
            return []

    return all_matches


def search_issues(
    issues: list[Issue],
    query: str,
) -> list[SearchResult]:
    """Search issues for matching text.

    Args:
        issues: List of issues to search
        query: Search query string

    Returns:
        List of search results, sorted by relevance score
    """
    if not query.strip():
        return []

    terms, phrases, is_or_query = _parse_query(query)

    if not terms and not phrases:
        return []

    results: list[SearchResult] = []

    for issue in issues:
        result = SearchResult(issue=issue)

        # Search title
        title_matches = _search_text(issue.title, terms, phrases, is_or_query)
        for start, end in title_matches:
            result.add_match(
                SearchMatch(field="title", text=issue.title, start=start, end=end)
            )

        # Search body
        body_matches = _search_text(issue.body, terms, phrases, is_or_query)
        for start, end in body_matches:
            result.add_match(
                SearchMatch(field="body", text=issue.body, start=start, end=end)
            )

        # Search comments
        for i, comment in enumerate(issue.comments):
            comment_matches = _search_text(comment.body, terms, phrases, is_or_query)
            for start, end in comment_matches:
                result.add_match(
                    SearchMatch(
                        field="comment",
                        text=comment.body,
                        start=start,
                        end=end,
                        comment_index=i,
                    )
                )

        # Only include if we have matches
        if result.matches:
            results.append(result)

    # Sort by score (descending)
    results.sort(key=lambda r: r.score, reverse=True)

    return results


def get_context_snippet(
    text: str,
    start: int,
    end: int,
    context_chars: int = 50,
) -> tuple[str, int, int]:
    """Get a context snippet around a match.

    Args:
        text: Full text
        start: Start position of match
        end: End position of match
        context_chars: Number of characters to include before/after

    Returns:
        Tuple of (snippet, match_start_in_snippet, match_end_in_snippet)
    """
    # Calculate snippet boundaries
    snippet_start = max(0, start - context_chars)
    snippet_end = min(len(text), end + context_chars)

    # Adjust to word boundaries if possible
    if snippet_start > 0:
        # Find previous space
        space_pos = text.rfind(" ", snippet_start - 20, snippet_start)
        if space_pos > 0:
            snippet_start = space_pos + 1

    if snippet_end < len(text):
        # Find next space
        space_pos = text.find(" ", snippet_end, snippet_end + 20)
        if space_pos > 0:
            snippet_end = space_pos

    snippet = text[snippet_start:snippet_end]

    # Calculate match position within snippet
    match_start = start - snippet_start
    match_end = end - snippet_start

    # Add ellipsis if we truncated
    prefix = "..." if snippet_start > 0 else ""
    suffix = "..." if snippet_end < len(text) else ""

    if prefix:
        match_start += len(prefix)
        match_end += len(prefix)

    return prefix + snippet + suffix, match_start, match_end
