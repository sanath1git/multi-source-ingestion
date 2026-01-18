"""
CSV Reader Fetcher Module

Reads articles from local CSV files and normalizes them to common format.

Features:
- Flexible column mapping (handles different CSV schemas)
- Multiple encoding support (UTF-8, Latin-1, etc.)
- Graceful handling of malformed rows
- Automatic normalization to Article format

Expected CSV columns (flexible):
- title / headline / article_title
- content / body / text / description
- url / link (optional)

Usage:
    articles = fetch_from_csv("path/to/articles.csv")
"""

import csv
import logging
from pathlib import Path
from typing import List, Optional, Dict
import os

from .common import Article, normalize_article

logger = logging.getLogger(__name__)

# Column name mappings (CSV column -> normalized field)
TITLE_COLUMNS = ["title", "headline", "article_title", "heading", "name"]
CONTENT_COLUMNS = ["content", "body", "text", "description", "article_body", "article_content"]
URL_COLUMNS = ["url", "link", "article_url", "source_url"]


class CSVReaderError(Exception):
    """Custom exception for CSV reading errors."""
    pass


def _find_column(headers: List[str], candidates: List[str]) -> Optional[str]:
    """
    Find the first matching column name from a list of candidates.

    Args:
        headers: List of actual column names in the CSV
        candidates: List of possible column names to match

    Returns:
        str or None: The matching column name, or None if not found
    """
    headers_lower = [h.lower().strip() for h in headers]
    for candidate in candidates:
        if candidate.lower() in headers_lower:
            # Return the original case column name
            idx = headers_lower.index(candidate.lower())
            return headers[idx]
    return None


def _detect_encoding(file_path: Path) -> str:
    """
    Detect file encoding by trying common encodings.

    Args:
        file_path: Path to the CSV file

    Returns:
        str: Detected encoding name
    """
    encodings = ["utf-8", "utf-8-sig", "latin-1", "cp1252", "iso-8859-1"]

    for encoding in encodings:
        try:
            with open(file_path, "r", encoding=encoding) as f:
                f.read(1024)  # Read a sample
            return encoding
        except UnicodeDecodeError:
            continue

    # Fallback to utf-8 with error handling
    return "utf-8"


def fetch_from_csv(
    file_path: str,
    encoding: Optional[str] = None,
    delimiter: str = ",",
    title_column: Optional[str] = None,
    content_column: Optional[str] = None,
    url_column: Optional[str] = None
) -> List[Article]:
    """
    Fetch articles from a CSV file.

    Args:
        file_path: Path to the CSV file
        encoding: File encoding (auto-detected if not specified)
        delimiter: CSV delimiter character (default: comma)
        title_column: Override for title column name
        content_column: Override for content column name
        url_column: Override for URL column name

    Returns:
        List[Article]: List of normalized Article objects

    Raises:
        CSVReaderError: If file not found or cannot be parsed

    Example:
        >>> articles = fetch_from_csv("sample_data.csv")
        >>> print(len(articles))
        5
    """
    path = Path(file_path)

    # Check if file exists
    if not path.exists():
        logger.error(f"CSV file not found: {file_path}")
        raise CSVReaderError(f"File not found: {file_path}")

    if not path.is_file():
        logger.error(f"Path is not a file: {file_path}")
        raise CSVReaderError(f"Path is not a file: {file_path}")

    # Detect encoding if not specified
    file_encoding = encoding or _detect_encoding(path)
    logger.info(f"Reading CSV file: {file_path} (encoding: {file_encoding})")

    articles = []

    try:
        with open(path, "r", encoding=file_encoding, errors="replace") as f:
            # Sniff the dialect to handle different CSV formats
            sample = f.read(2048)
            f.seek(0)

            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
            except csv.Error:
                # Fall back to default dialect
                dialect = csv.excel
                dialect.delimiter = delimiter

            reader = csv.DictReader(f, dialect=dialect)

            # Get headers
            if reader.fieldnames is None:
                logger.error("CSV file has no headers")
                raise CSVReaderError("CSV file has no headers")

            headers = list(reader.fieldnames)
            logger.info(f"CSV columns found: {headers}")

            # Map columns
            title_col = title_column or _find_column(headers, TITLE_COLUMNS)
            content_col = content_column or _find_column(headers, CONTENT_COLUMNS)
            url_col = url_column or _find_column(headers, URL_COLUMNS)

            if not title_col:
                logger.warning(f"No title column found. Tried: {TITLE_COLUMNS}")
            if not content_col:
                logger.warning(f"No content column found. Tried: {CONTENT_COLUMNS}")

            logger.info(f"Column mapping - title: {title_col}, content: {content_col}, url: {url_col}")

            # Parse rows
            row_count = 0
            error_count = 0

            for row_num, row in enumerate(reader, start=2):  # Start at 2 (header is row 1)
                row_count += 1
                try:
                    # Extract values with fallbacks
                    title = row.get(title_col, "") if title_col else ""
                    content = row.get(content_col, "") if content_col else ""
                    url = row.get(url_col, "") if url_col else ""

                    # Skip completely empty rows
                    if not title and not content:
                        logger.debug(f"Skipping empty row {row_num}")
                        continue

                    article = normalize_article(
                        title=title,
                        content=content,
                        source="csv",
                        url=url if url else None
                    )
                    articles.append(article)

                except Exception as e:
                    error_count += 1
                    logger.warning(f"Error parsing row {row_num}: {e}")
                    continue

            logger.info(
                f"CSV parsing complete: {len(articles)} articles from {row_count} rows "
                f"({error_count} errors)"
            )

    except csv.Error as e:
        logger.error(f"CSV parsing error: {e}")
        raise CSVReaderError(f"Failed to parse CSV: {e}")

    except IOError as e:
        logger.error(f"IO error reading CSV: {e}")
        raise CSVReaderError(f"Failed to read file: {e}")

    return articles
