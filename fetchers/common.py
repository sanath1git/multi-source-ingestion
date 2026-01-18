"""
Common utilities shared across all fetchers.

This module provides:
- Article dataclass for consistent data structure
- Normalization function to ensure uniform output
- Timestamp helper for ISO 8601 format
"""

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Optional
import logging

# Configure logging for the fetchers package
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@dataclass
class Article:
    """
    Normalized article structure used across all data sources.

    Attributes:
        title: Article headline/title
        content: Full text content of the article
        source: Origin of the article (newsapi, csv, web)
        url: Link to the original article (or "N/A" if not available)
        fetched_at: ISO 8601 timestamp when the article was fetched
    """
    title: str
    content: str
    source: str
    url: str
    fetched_at: str

    def to_dict(self) -> dict:
        """Convert Article to dictionary for JSON serialization."""
        return asdict(self)


def get_current_timestamp() -> str:
    """
    Get current UTC timestamp in ISO 8601 format.

    Returns:
        str: Timestamp in format "2025-01-15T10:30:00Z"
    """
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def normalize_article(
    title: Optional[str],
    content: Optional[str],
    source: str,
    url: Optional[str] = None,
    fetched_at: Optional[str] = None
) -> Article:
    """
    Normalize article data into a consistent Article structure.

    This function handles:
    - None/empty values with sensible defaults
    - Whitespace trimming
    - URL defaulting to "N/A"
    - Automatic timestamp generation

    Args:
        title: Article title (can be None)
        content: Article content (can be None)
        source: Data source identifier (newsapi, csv, web)
        url: Article URL (defaults to "N/A")
        fetched_at: ISO timestamp (auto-generated if not provided)

    Returns:
        Article: Normalized Article dataclass instance
    """
    # Handle None/empty values and strip whitespace
    clean_title = (title or "Untitled").strip()
    clean_content = (content or "No content available").strip()
    clean_url = (url or "N/A").strip()

    # Generate timestamp if not provided
    timestamp = fetched_at or get_current_timestamp()

    return Article(
        title=clean_title,
        content=clean_content,
        source=source,
        url=clean_url,
        fetched_at=timestamp
    )


def safe_get(data: dict, key: str, default: str = "") -> str:
    """
    Safely get a value from a dictionary.

    Args:
        data: Dictionary to extract value from
        key: Key to look up
        default: Default value if key is missing or value is None

    Returns:
        str: The value or default
    """
    value = data.get(key)
    return str(value) if value is not None else default
