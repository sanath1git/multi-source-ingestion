"""
Tests for NewsAPI fetcher module.

Tests cover:
- Successful API responses
- Error handling (missing key, timeouts, rate limits)
- Response parsing
"""

import pytest
import responses
from unittest.mock import patch

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from fetchers.newsapi import fetch_from_newsapi, NewsAPIError, NEWSAPI_BASE_URL


class TestFetchFromNewsAPI:
    """Tests for fetch_from_newsapi function."""

    @responses.activate
    def test_successful_fetch(self):
        """Test successful API response parsing."""
        # Mock API response
        mock_response = {
            "status": "ok",
            "totalResults": 2,
            "articles": [
                {
                    "title": "Test Article 1",
                    "description": "Description 1",
                    "content": "Full content 1",
                    "url": "https://example.com/article1"
                },
                {
                    "title": "Test Article 2",
                    "description": "Description 2",
                    "content": "Full content 2",
                    "url": "https://example.com/article2"
                }
            ]
        }

        responses.add(
            responses.GET,
            NEWSAPI_BASE_URL,
            json=mock_response,
            status=200
        )

        articles = fetch_from_newsapi(
            query="test",
            api_key="test_api_key",
            page_size=10
        )

        assert len(articles) == 2
        assert articles[0].title == "Test Article 1"
        assert articles[0].source == "newsapi"
        assert articles[1].url == "https://example.com/article2"

    @responses.activate
    def test_empty_response(self):
        """Test handling of empty article list."""
        mock_response = {
            "status": "ok",
            "totalResults": 0,
            "articles": []
        }

        responses.add(
            responses.GET,
            NEWSAPI_BASE_URL,
            json=mock_response,
            status=200
        )

        articles = fetch_from_newsapi(api_key="test_key")
        assert len(articles) == 0

    def test_missing_api_key(self):
        """Test error when API key is not provided."""
        with patch.dict('os.environ', {}, clear=True):
            with pytest.raises(NewsAPIError) as exc_info:
                fetch_from_newsapi(api_key=None)

            assert "Missing NewsAPI key" in str(exc_info.value)

    @responses.activate
    def test_api_error_response(self):
        """Test handling of API error status."""
        mock_response = {
            "status": "error",
            "code": "apiKeyInvalid",
            "message": "Your API key is invalid"
        }

        responses.add(
            responses.GET,
            NEWSAPI_BASE_URL,
            json=mock_response,
            status=200
        )

        with pytest.raises(NewsAPIError) as exc_info:
            fetch_from_newsapi(api_key="invalid_key")

        assert "Your API key is invalid" in str(exc_info.value)

    @responses.activate
    def test_http_401_error(self):
        """Test handling of 401 Unauthorized."""
        responses.add(
            responses.GET,
            NEWSAPI_BASE_URL,
            json={"error": "Unauthorized"},
            status=401
        )

        with pytest.raises(NewsAPIError) as exc_info:
            fetch_from_newsapi(api_key="bad_key")

        assert "Invalid API key" in str(exc_info.value)

    @responses.activate
    def test_http_429_rate_limit(self):
        """Test handling of 429 Rate Limit."""
        responses.add(
            responses.GET,
            NEWSAPI_BASE_URL,
            json={"error": "Rate limit exceeded"},
            status=429
        )

        with pytest.raises(NewsAPIError) as exc_info:
            fetch_from_newsapi(api_key="test_key")

        assert "Rate limit exceeded" in str(exc_info.value)

    @responses.activate
    def test_timeout_handling(self):
        """Test handling of request timeout."""
        from requests.exceptions import Timeout

        responses.add(
            responses.GET,
            NEWSAPI_BASE_URL,
            body=Timeout()
        )

        with pytest.raises(NewsAPIError) as exc_info:
            fetch_from_newsapi(api_key="test_key", timeout=1)

        assert "timed out" in str(exc_info.value)

    @responses.activate
    def test_malformed_article_handling(self):
        """Test graceful handling of malformed articles in response."""
        mock_response = {
            "status": "ok",
            "articles": [
                {"title": "Valid Article", "url": "https://example.com"},
                None,  # Malformed entry
                {"title": "Another Valid", "content": "Content here"}
            ]
        }

        responses.add(
            responses.GET,
            NEWSAPI_BASE_URL,
            json=mock_response,
            status=200
        )

        # Should not raise, should skip malformed entries
        articles = fetch_from_newsapi(api_key="test_key")
        assert len(articles) >= 1

    @responses.activate
    def test_content_fallback_to_description(self):
        """Test that content falls back to description if not available."""
        mock_response = {
            "status": "ok",
            "articles": [
                {
                    "title": "Test",
                    "description": "This is the description",
                    "content": None,
                    "url": "https://example.com"
                }
            ]
        }

        responses.add(
            responses.GET,
            NEWSAPI_BASE_URL,
            json=mock_response,
            status=200
        )

        articles = fetch_from_newsapi(api_key="test_key")
        assert articles[0].content == "This is the description"
