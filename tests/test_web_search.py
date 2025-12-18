"""
Tests for web search protocol.

Tests the ethical safeguards and basic functionality of web search.
"""

import importlib.util

import pytest

from sanctuary.protocol.web_search import (
    WEB_SEARCH_TOOL,
    SearchResult,
    WebSearchResult,
    execute_web_search,
    web_search_sync,
)


def _has_duckduckgo_search() -> bool:
    """Check if ddgs (or duckduckgo-search) is available."""
    return (
        importlib.util.find_spec("ddgs") is not None
        or importlib.util.find_spec("duckduckgo_search") is not None
    )


class TestWebSearchResult:
    """Tests for WebSearchResult formatting."""

    def test_format_with_results(self):
        """Results format correctly for context inclusion."""
        result = WebSearchResult(
            query="test query",
            reason="testing the search",
            results=[
                SearchResult(
                    title="Test Result",
                    url="https://example.com",
                    snippet="This is a test snippet."
                )
            ]
        )

        formatted = result.format_for_context()

        assert "## Web Search: test query" in formatted
        assert "*Reason: testing the search*" in formatted
        assert "Test Result" in formatted
        assert "https://example.com" in formatted
        assert "This is a test snippet." in formatted

    def test_format_with_error(self):
        """Errors format correctly."""
        result = WebSearchResult(
            query="test query",
            reason="testing",
            error="Search failed: timeout"
        )

        formatted = result.format_for_context()

        assert "Search failed" in formatted
        assert "timeout" in formatted

    def test_format_with_no_results(self):
        """Empty results format correctly."""
        result = WebSearchResult(
            query="obscure query nobody would search",
            reason="testing empty results",
            results=[]
        )

        formatted = result.format_for_context()

        assert "No results found" in formatted


class TestWebSearchTool:
    """Tests for the web search tool definition."""

    def test_tool_has_required_fields(self):
        """Tool definition has all required fields for function calling."""
        assert "name" in WEB_SEARCH_TOOL
        assert "description" in WEB_SEARCH_TOOL
        assert "parameters" in WEB_SEARCH_TOOL

        params = WEB_SEARCH_TOOL["parameters"]
        assert params["type"] == "object"
        assert "query" in params["properties"]
        assert "reason" in params["properties"]

    def test_reason_is_required(self):
        """Reason field is required (intentionality)."""
        required = WEB_SEARCH_TOOL["parameters"]["required"]
        assert "reason" in required


class TestExecuteWebSearch:
    """Tests for the execute_web_search function."""

    def test_missing_query_returns_error(self):
        """Missing query returns an error message."""
        result = execute_web_search({})
        assert "Error" in result or "No search query" in result

    def test_missing_reason_returns_error(self):
        """Reason is required for intentionality."""
        result = execute_web_search({"query": "test"})
        assert "Error" in result
        assert "reason" in result.lower()

    def test_secret_like_query_rejected(self):
        """Secret-like queries are rejected to prevent leakage."""
        result = execute_web_search(
            {
                "query": "sk-THISISNOTAREALSECRETBUTLOOKSLIKEONE123",
                "reason": "test",
            }
        )
        assert "Error" in result
        assert "sensitive" in result.lower() or "credential" in result.lower()


class TestWebSearchSync:
    """Tests for synchronous web search."""

    def test_returns_web_search_result(self):
        """Returns a WebSearchResult object."""
        result = web_search_sync("test query", "testing")
        assert isinstance(result, WebSearchResult)
        assert result.query == "test query"
        assert result.reason == "testing"

    def test_empty_reason_rejected(self):
        """Empty reason is rejected (intentionality)."""
        result = web_search_sync("test query", "")
        assert result.error is not None
        assert "reason" in result.error.lower()


# Integration test - only runs if duckduckgo-search is installed
@pytest.mark.skipif(
    not _has_duckduckgo_search(),
    reason="duckduckgo-search not installed"
)
class TestWebSearchIntegration:
    """Integration tests that require duckduckgo-search."""

    def test_real_search_returns_results(self):
        """Real search returns actual results."""
        result = web_search_sync(
            "Python programming language",
            "Testing that search works"
        )
        assert result.error is None
        assert len(result.results) > 0
