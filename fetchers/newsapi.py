"""
NewsAPI Fetcher Module

Fetches news articles from NewsAPI (https://newsapi.org/) using their REST API.

Features:
- Configurable query parameters (keywords, language, page size)
- Comprehensive error handling (timeouts, rate limits, API errors)
- Automatic normalization to common Article format

Usage:
    articles = fetch_from_newsapi(query="technology", page_size=10)
"""

import os
import logging
from typing import List, Optional
import requests
from requests.exceptions import RequestException, Timeout, HTTPError
from dotenv import load_dotenv

from .common import Article, normalize_article, safe_get

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

# NewsAPI configuration
NEWSAPI_BASE_URL = "https://newsapi.org/v2/everything"
DEFAULT_TIMEOUT = 30  # seconds
DEFAULT_PAGE_SIZE = 10


class NewsAPIError(Exception):
    """Custom exception for NewsAPI-related errors."""
    pass


def fetch_from_newsapi(
    query: str = "technology",
    language: str = "en",
    page_size: int = DEFAULT_PAGE_SIZE,
    api_key: Optional[str] = None,
    timeout: int = DEFAULT_TIMEOUT
) -> List[Article]:
    """
    Fetch articles from NewsAPI.

    Args:
        query: Search keywords (default: "technology")
        language: Article language code (default: "en")
        page_size: Number of articles to fetch (default: 10, max: 100)
        api_key: NewsAPI key (falls back to NEWSAPI_KEY env variable)
        timeout: Request timeout in seconds (default: 30)

    Returns:
        List[Article]: List of normalized Article objects

    Raises:
        NewsAPIError: If API key is missing or API returns an error

    Example:
        >>> articles = fetch_from_newsapi(query="python programming", page_size=5)
        >>> print(len(articles))
        5
    """
    # Get API key from parameter or environment
    key = api_key or os.getenv("NEWSAPI_KEY")

    if not key:
        logger.error("NewsAPI key not found. Set NEWSAPI_KEY in .env file.")
        raise NewsAPIError("Missing NewsAPI key. Please set NEWSAPI_KEY in .env file.")

    # Build request parameters
    params = {
        "q": query,
        "language": language,
        "pageSize": min(page_size, 100),  # API max is 100
        "apiKey": key,
        "sortBy": "publishedAt"
    }

    logger.info(f"Fetching articles from NewsAPI with query: '{query}'")

    try:
        response = requests.get(
            NEWSAPI_BASE_URL,
            params=params,
            timeout=timeout
        )

        # Raise exception for HTTP errors (4xx, 5xx)
        response.raise_for_status()

        data = response.json()

        # Check API response status
        if data.get("status") != "ok":
            error_msg = data.get("message", "Unknown NewsAPI error")
            logger.error(f"NewsAPI error: {error_msg}")
            raise NewsAPIError(f"NewsAPI returned error: {error_msg}")

        # Parse articles
        articles = []
        raw_articles = data.get("articles", [])

        logger.info(f"Received {len(raw_articles)} articles from NewsAPI")

        for item in raw_articles:
            try:
                article = normalize_article(
                    title=safe_get(item, "title"),
                    content=safe_get(item, "content") or safe_get(item, "description"),
                    source="newsapi",
                    url=safe_get(item, "url")
                )
                articles.append(article)
            except Exception as e:
                logger.warning(f"Failed to parse article: {e}")
                continue

        logger.info(f"Successfully parsed {len(articles)} articles from NewsAPI")
        return articles

    except Timeout:
        logger.error(f"NewsAPI request timed out after {timeout} seconds")
        raise NewsAPIError(f"Request timed out after {timeout} seconds")

    except HTTPError as e:
        status_code = e.response.status_code
        if status_code == 401:
            logger.error("Invalid NewsAPI key")
            raise NewsAPIError("Invalid API key. Please check your NEWSAPI_KEY.")
        elif status_code == 429:
            logger.error("NewsAPI rate limit exceeded")
            raise NewsAPIError("Rate limit exceeded. Please try again later.")
        else:
            logger.error(f"HTTP error {status_code}: {e}")
            raise NewsAPIError(f"HTTP error {status_code}: {e}")

    except RequestException as e:
        logger.error(f"Network error while fetching from NewsAPI: {e}")
        raise NewsAPIError(f"Network error: {e}")

    except ValueError as e:
        logger.error(f"Failed to parse NewsAPI response: {e}")
        raise NewsAPIError(f"Invalid JSON response: {e}")
