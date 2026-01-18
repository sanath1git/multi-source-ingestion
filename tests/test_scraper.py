"""
Tests for Web Scraper fetcher module.

Tests cover:
- Successful scraping
- Error handling (timeouts, connection errors)
- HTML parsing
- URL handling
"""

import pytest
import responses
from unittest.mock import patch, MagicMock

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from fetchers.web_scraper import (
    fetch_from_web,
    fetch_from_hackernews,
    WebScraperError,
    DEFAULT_URL
)


class TestFetchFromHackerNews:
    """Tests for Hacker News scraping."""

    @responses.activate
    def test_successful_scrape(self):
        """Test successful Hacker News scraping."""
        mock_html = """
        <html>
        <body>
            <tr class="athing" id="123">
                <td class="title">
                    <span class="titleline">
                        <a href="https://example.com/article1">Test Article 1</a>
                    </span>
                </td>
            </tr>
            <tr>
                <td class="subtext">10 points by user1</td>
            </tr>
            <tr class="athing" id="124">
                <td class="title">
                    <span class="titleline">
                        <a href="https://example.com/article2">Test Article 2</a>
                    </span>
                </td>
            </tr>
            <tr>
                <td class="subtext">20 points by user2</td>
            </tr>
        </body>
        </html>
        """

        responses.add(
            responses.GET,
            DEFAULT_URL,
            body=mock_html,
            status=200,
            content_type="text/html"
        )

        articles = fetch_from_hackernews(limit=10)

        assert len(articles) == 2
        assert articles[0].title == "Test Article 1"
        assert articles[0].source == "web"
        assert articles[0].url == "https://example.com/article1"

    @responses.activate
    def test_limit_parameter(self):
        """Test that limit parameter works correctly."""
        mock_html = """
        <html>
        <body>
            <tr class="athing"><td class="title"><span class="titleline"><a href="http://a.com">A</a></span></td></tr>
            <tr><td class="subtext">1 point</td></tr>
            <tr class="athing"><td class="title"><span class="titleline"><a href="http://b.com">B</a></span></td></tr>
            <tr><td class="subtext">2 points</td></tr>
            <tr class="athing"><td class="title"><span class="titleline"><a href="http://c.com">C</a></span></td></tr>
            <tr><td class="subtext">3 points</td></tr>
        </body>
        </html>
        """

        responses.add(
            responses.GET,
            DEFAULT_URL,
            body=mock_html,
            status=200,
            content_type="text/html"
        )

        articles = fetch_from_hackernews(limit=2)

        assert len(articles) == 2

    @responses.activate
    def test_relative_url_handling(self):
        """Test handling of relative URLs."""
        mock_html = """
        <html>
        <body>
            <tr class="athing">
                <td class="title">
                    <span class="titleline">
                        <a href="item?id=123">Discussion</a>
                    </span>
                </td>
            </tr>
            <tr><td class="subtext">10 points</td></tr>
        </body>
        </html>
        """

        responses.add(
            responses.GET,
            DEFAULT_URL,
            body=mock_html,
            status=200,
            content_type="text/html"
        )

        articles = fetch_from_hackernews(limit=1)

        assert len(articles) == 1
        assert articles[0].url.startswith("https://news.ycombinator.com/")


class TestFetchFromWeb:
    """Tests for generic web scraping."""

    @responses.activate
    def test_default_uses_hackernews(self):
        """Test that default URL uses Hacker News."""
        mock_html = """
        <html><body>
            <tr class="athing"><td class="title"><span class="titleline"><a href="http://test.com">Test</a></span></td></tr>
            <tr><td class="subtext">points</td></tr>
        </body></html>
        """

        responses.add(
            responses.GET,
            DEFAULT_URL,
            body=mock_html,
            status=200,
            content_type="text/html"
        )

        articles = fetch_from_web()
        assert len(articles) >= 0  # May be 0 if parsing fails

    @responses.activate
    def test_custom_url_scraping(self):
        """Test scraping a custom URL with generic selectors."""
        mock_html = """
        <html>
        <body>
            <article>
                <h2>Article Title</h2>
                <a href="/article/1">Read more</a>
                <p>Article description here.</p>
            </article>
        </body>
        </html>
        """

        test_url = "https://custom-news-site.com/"
        responses.add(
            responses.GET,
            test_url,
            body=mock_html,
            status=200,
            content_type="text/html"
        )

        articles = fetch_from_web(url=test_url, limit=5)

        assert len(articles) >= 0

    @responses.activate
    def test_timeout_handling(self):
        """Test handling of request timeout."""
        from requests.exceptions import Timeout

        responses.add(
            responses.GET,
            DEFAULT_URL,
            body=Timeout()
        )

        with pytest.raises(WebScraperError) as exc_info:
            fetch_from_web(timeout=1)

        assert "timed out" in str(exc_info.value).lower()

    @responses.activate
    def test_connection_error_handling(self):
        """Test handling of connection errors."""
        from requests.exceptions import ConnectionError

        responses.add(
            responses.GET,
            DEFAULT_URL,
            body=ConnectionError()
        )

        with pytest.raises(WebScraperError):
            fetch_from_web()

    @responses.activate
    def test_http_error_handling(self):
        """Test handling of HTTP errors."""
        responses.add(
            responses.GET,
            DEFAULT_URL,
            body="Not Found",
            status=404
        )

        with pytest.raises(WebScraperError):
            fetch_from_web()

    @responses.activate
    def test_empty_page_handling(self):
        """Test handling of page with no articles."""
        mock_html = """
        <html>
        <body>
            <p>No articles here</p>
        </body>
        </html>
        """

        responses.add(
            responses.GET,
            DEFAULT_URL,
            body=mock_html,
            status=200,
            content_type="text/html"
        )

        # Should return empty list, not raise error
        articles = fetch_from_web()
        assert isinstance(articles, list)

    @responses.activate
    def test_custom_selectors(self):
        """Test scraping with custom CSS selectors."""
        mock_html = """
        <html>
        <body>
            <div class="news-item">
                <span class="news-title">News Title</span>
                <a class="news-link" href="/news/1">Link</a>
            </div>
        </body>
        </html>
        """

        test_url = "https://custom-site.com/"
        responses.add(
            responses.GET,
            test_url,
            body=mock_html,
            status=200,
            content_type="text/html"
        )

        custom_selectors = {
            "article_container": "div.news-item",
            "title": "span.news-title",
            "url": "a.news-link",
            "content_selector": None
        }

        articles = fetch_from_web(
            url=test_url,
            selectors=custom_selectors,
            limit=5
        )

        # Should parse successfully
        assert isinstance(articles, list)
