"""
Tests for CSV reader fetcher module.

Tests cover:
- Successful CSV parsing
- Error handling (missing files, malformed data)
- Column mapping flexibility
- Encoding handling
"""

import pytest
import tempfile
import os
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from fetchers.csv_reader import fetch_from_csv, CSVReaderError


class TestFetchFromCSV:
    """Tests for fetch_from_csv function."""

    def test_successful_parse(self, tmp_path):
        """Test successful CSV parsing with standard columns."""
        csv_content = """title,content,url
"Article One","This is the content of article one",https://example.com/1
"Article Two","This is the content of article two",https://example.com/2
"""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        articles = fetch_from_csv(str(csv_file))

        assert len(articles) == 2
        assert articles[0].title == "Article One"
        assert articles[0].content == "This is the content of article one"
        assert articles[0].source == "csv"
        assert articles[0].url == "https://example.com/1"
        assert articles[1].title == "Article Two"

    def test_file_not_found(self):
        """Test error when file doesn't exist."""
        with pytest.raises(CSVReaderError) as exc_info:
            fetch_from_csv("/nonexistent/path/file.csv")

        assert "not found" in str(exc_info.value).lower()

    def test_directory_instead_of_file(self, tmp_path):
        """Test error when path is a directory."""
        with pytest.raises(CSVReaderError) as exc_info:
            fetch_from_csv(str(tmp_path))

        assert "not a file" in str(exc_info.value).lower()

    def test_alternative_column_names(self, tmp_path):
        """Test parsing with alternative column names."""
        csv_content = """headline,body,link
"Test Headline","Test body content",https://example.com
"""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        articles = fetch_from_csv(str(csv_file))

        assert len(articles) == 1
        assert articles[0].title == "Test Headline"
        assert articles[0].content == "Test body content"

    def test_missing_optional_url_column(self, tmp_path):
        """Test parsing when URL column is missing."""
        csv_content = """title,content
"Article Without URL","Some content here"
"""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        articles = fetch_from_csv(str(csv_file))

        assert len(articles) == 1
        assert articles[0].url == "N/A"

    def test_empty_rows_skipped(self, tmp_path):
        """Test that empty rows are skipped."""
        csv_content = """title,content,url
"Article One","Content one",https://example.com/1
,,
"Article Two","Content two",https://example.com/2
"""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        articles = fetch_from_csv(str(csv_file))

        assert len(articles) == 2

    def test_semicolon_delimiter(self, tmp_path):
        """Test parsing CSV with semicolon delimiter."""
        csv_content = """title;content;url
"Article One";"Content one";https://example.com/1
"""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        articles = fetch_from_csv(str(csv_file))

        assert len(articles) == 1
        assert articles[0].title == "Article One"

    def test_utf8_encoding(self, tmp_path):
        """Test parsing UTF-8 encoded content."""
        csv_content = """title,content,url
"Artículo en Español","Contenido con caracteres especiales: áéíóú ñ",https://example.com
"""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        articles = fetch_from_csv(str(csv_file))

        assert len(articles) == 1
        assert "Español" in articles[0].title
        assert "áéíóú" in articles[0].content

    def test_custom_column_mapping(self, tmp_path):
        """Test parsing with custom column name overrides."""
        csv_content = """my_title,my_body,my_link
"Custom Title","Custom Content",https://example.com
"""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        articles = fetch_from_csv(
            str(csv_file),
            title_column="my_title",
            content_column="my_body",
            url_column="my_link"
        )

        assert len(articles) == 1
        assert articles[0].title == "Custom Title"

    def test_whitespace_handling(self, tmp_path):
        """Test that whitespace is properly trimmed."""
        csv_content = """title,content,url
"  Article with spaces  ","  Content with spaces  ",https://example.com
"""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        articles = fetch_from_csv(str(csv_file))

        assert articles[0].title == "Article with spaces"
        assert articles[0].content == "Content with spaces"

    def test_empty_file(self, tmp_path):
        """Test handling of empty CSV file."""
        csv_file = tmp_path / "empty.csv"
        csv_file.write_text("", encoding="utf-8")

        with pytest.raises(CSVReaderError):
            fetch_from_csv(str(csv_file))

    def test_header_only_file(self, tmp_path):
        """Test handling of CSV with headers but no data."""
        csv_content = """title,content,url
"""
        csv_file = tmp_path / "headers_only.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        articles = fetch_from_csv(str(csv_file))
        assert len(articles) == 0

    def test_special_characters_in_content(self, tmp_path):
        """Test handling of special characters in content."""
        csv_content = '''title,content,url
"Test Article","Content with ""quotes"" and commas, etc.",https://example.com
'''
        csv_file = tmp_path / "special.csv"
        csv_file.write_text(csv_content, encoding="utf-8")

        articles = fetch_from_csv(str(csv_file))

        assert len(articles) == 1
        assert "quotes" in articles[0].content
