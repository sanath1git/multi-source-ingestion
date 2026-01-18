"""
Tests for main.py - the pipeline orchestrator.

Tests cover:
- Individual fetcher wrappers
- Combined pipeline execution
- Output file generation
- Error handling and graceful degradation
"""

import pytest
import json
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from main import (
    fetch_newsapi_articles,
    fetch_csv_articles,
    fetch_web_articles,
    run_all_fetchers,
    run_single_fetcher,
    save_articles,
    generate_summary,
)
from fetchers.common import Article


class TestFetcherWrappers:
    """Tests for individual fetcher wrapper functions."""

    @patch('main.fetch_from_newsapi')
    def test_newsapi_wrapper_success(self, mock_fetch):
        """Test NewsAPI wrapper returns articles on success."""
        mock_articles = [
            Article("Title 1", "Content 1", "newsapi", "http://a.com", "2025-01-01T00:00:00Z"),
            Article("Title 2", "Content 2", "newsapi", "http://b.com", "2025-01-01T00:00:00Z"),
        ]
        mock_fetch.return_value = mock_articles

        result = fetch_newsapi_articles()

        assert len(result) == 2
        assert result[0].source == "newsapi"

    @patch('main.fetch_from_newsapi')
    def test_newsapi_wrapper_error_returns_empty(self, mock_fetch):
        """Test NewsAPI wrapper returns empty list on error."""
        from fetchers.newsapi import NewsAPIError
        mock_fetch.side_effect = NewsAPIError("API error")

        result = fetch_newsapi_articles()

        assert result == []

    @patch('main.fetch_from_csv')
    def test_csv_wrapper_success(self, mock_fetch):
        """Test CSV wrapper returns articles on success."""
        mock_articles = [
            Article("CSV Title", "CSV Content", "csv", "N/A", "2025-01-01T00:00:00Z"),
        ]
        mock_fetch.return_value = mock_articles

        result = fetch_csv_articles()

        assert len(result) == 1
        assert result[0].source == "csv"

    @patch('main.fetch_from_csv')
    def test_csv_wrapper_error_returns_empty(self, mock_fetch):
        """Test CSV wrapper returns empty list on error."""
        from fetchers.csv_reader import CSVReaderError
        mock_fetch.side_effect = CSVReaderError("File not found")

        result = fetch_csv_articles()

        assert result == []

    @patch('main.fetch_from_web')
    def test_web_wrapper_success(self, mock_fetch):
        """Test web wrapper returns articles on success."""
        mock_articles = [
            Article("Web Title", "Web Content", "web", "http://c.com", "2025-01-01T00:00:00Z"),
        ]
        mock_fetch.return_value = mock_articles

        result = fetch_web_articles()

        assert len(result) == 1
        assert result[0].source == "web"

    @patch('main.fetch_from_web')
    def test_web_wrapper_error_returns_empty(self, mock_fetch):
        """Test web wrapper returns empty list on error."""
        from fetchers.web_scraper import WebScraperError
        mock_fetch.side_effect = WebScraperError("Scraping failed")

        result = fetch_web_articles()

        assert result == []


class TestRunAllFetchers:
    """Tests for run_all_fetchers function."""

    @patch('main.fetch_web_articles')
    @patch('main.fetch_csv_articles')
    @patch('main.fetch_newsapi_articles')
    def test_combines_all_sources(self, mock_news, mock_csv, mock_web):
        """Test that all fetcher results are combined."""
        mock_news.return_value = [
            Article("News", "Content", "newsapi", "http://a.com", "2025-01-01T00:00:00Z")
        ]
        mock_csv.return_value = [
            Article("CSV", "Content", "csv", "N/A", "2025-01-01T00:00:00Z")
        ]
        mock_web.return_value = [
            Article("Web", "Content", "web", "http://b.com", "2025-01-01T00:00:00Z")
        ]

        result = run_all_fetchers()

        assert len(result) == 3
        sources = {a.source for a in result}
        assert sources == {"newsapi", "csv", "web"}

    @patch('main.fetch_web_articles')
    @patch('main.fetch_csv_articles')
    @patch('main.fetch_newsapi_articles')
    def test_handles_partial_failures(self, mock_news, mock_csv, mock_web):
        """Test graceful degradation when some sources fail."""
        mock_news.return_value = []  # NewsAPI failed
        mock_csv.return_value = [
            Article("CSV", "Content", "csv", "N/A", "2025-01-01T00:00:00Z")
        ]
        mock_web.return_value = [
            Article("Web", "Content", "web", "http://b.com", "2025-01-01T00:00:00Z")
        ]

        result = run_all_fetchers()

        assert len(result) == 2
        sources = {a.source for a in result}
        assert "newsapi" not in sources


class TestRunSingleFetcher:
    """Tests for run_single_fetcher function."""

    @patch('main.fetch_newsapi_articles')
    def test_runs_newsapi_only(self, mock_fetch):
        """Test running only NewsAPI fetcher."""
        mock_fetch.return_value = [
            Article("News", "Content", "newsapi", "http://a.com", "2025-01-01T00:00:00Z")
        ]

        result = run_single_fetcher("newsapi")

        assert len(result) == 1
        mock_fetch.assert_called_once()

    @patch('main.fetch_csv_articles')
    def test_runs_csv_only(self, mock_fetch):
        """Test running only CSV fetcher."""
        mock_fetch.return_value = [
            Article("CSV", "Content", "csv", "N/A", "2025-01-01T00:00:00Z")
        ]

        result = run_single_fetcher("csv")

        assert len(result) == 1
        mock_fetch.assert_called_once()

    def test_unknown_source_returns_empty(self):
        """Test that unknown source returns empty list."""
        result = run_single_fetcher("unknown_source")
        assert result == []


class TestSaveArticles:
    """Tests for save_articles function."""

    def test_saves_valid_json(self, tmp_path):
        """Test that articles are saved as valid JSON."""
        articles = [
            Article("Title 1", "Content 1", "newsapi", "http://a.com", "2025-01-01T00:00:00Z"),
            Article("Title 2", "Content 2", "csv", "N/A", "2025-01-01T00:00:00Z"),
        ]
        output_file = tmp_path / "output" / "articles.json"

        save_articles(articles, output_file)

        assert output_file.exists()
        with open(output_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        assert len(data) == 2
        assert data[0]["title"] == "Title 1"
        assert data[1]["source"] == "csv"

    def test_creates_output_directory(self, tmp_path):
        """Test that output directory is created if it doesn't exist."""
        articles = [
            Article("Test", "Content", "web", "http://a.com", "2025-01-01T00:00:00Z"),
        ]
        output_file = tmp_path / "nested" / "deep" / "articles.json"

        save_articles(articles, output_file)

        assert output_file.exists()

    def test_handles_unicode_content(self, tmp_path):
        """Test that Unicode content is properly saved."""
        articles = [
            Article("Título en Español", "Contenido con áéíóú", "csv", "N/A", "2025-01-01T00:00:00Z"),
        ]
        output_file = tmp_path / "articles.json"

        save_articles(articles, output_file)

        with open(output_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        assert "Español" in data[0]["title"]
        assert "áéíóú" in data[0]["content"]


class TestGenerateSummary:
    """Tests for generate_summary function."""

    def test_summary_counts_by_source(self):
        """Test that summary correctly counts articles by source."""
        articles = [
            Article("A", "C", "newsapi", "url", "ts"),
            Article("B", "C", "newsapi", "url", "ts"),
            Article("C", "C", "csv", "url", "ts"),
            Article("D", "C", "web", "url", "ts"),
            Article("E", "C", "web", "url", "ts"),
            Article("F", "C", "web", "url", "ts"),
        ]

        summary = generate_summary(articles)

        assert summary["total_articles"] == 6
        assert summary["by_source"]["newsapi"] == 2
        assert summary["by_source"]["csv"] == 1
        assert summary["by_source"]["web"] == 3

    def test_summary_with_empty_list(self):
        """Test summary generation with no articles."""
        summary = generate_summary([])

        assert summary["total_articles"] == 0
        assert summary["by_source"] == {}

    def test_summary_includes_timestamp(self):
        """Test that summary includes generation timestamp."""
        summary = generate_summary([])

        assert "generated_at" in summary
        assert summary["generated_at"].endswith("Z")
