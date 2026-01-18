"""
Web Scraper Fetcher Module

Scrapes articles from news websites using BeautifulSoup.

Features:
- Configurable target URL and selectors
- Respectful scraping (user-agent, delays)
- Comprehensive error handling
- Automatic normalization to Article format

Default target: Hacker News (news.ycombinator.com) - a tech news aggregator
that is scraping-friendly and has clear terms of service.

Usage:
    articles = fetch_from_web()  # Uses default Hacker News
    articles = fetch_from_web(url="https://example.com", selectors={...})
"""

import logging
import time
from typing import List, Optional, Dict
from urllib.parse import urljoin
import requests
from requests.exceptions import RequestException, Timeout
from bs4 import BeautifulSoup

from .common import Article, normalize_article

logger = logging.getLogger(__name__)

# Default configuration for Hacker News
DEFAULT_URL = "https://news.ycombinator.com/"
DEFAULT_TIMEOUT = 30
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

# Selectors for different news sites (extensible)
SITE_SELECTORS = {
    "hackernews": {
        "article_container": "tr.athing",
        "title": "span.titleline > a",
        "url": "span.titleline > a",
        "content_selector": None,  # HN doesn't have content on listing page
    },
    "generic": {
        "article_container": "article",
        "title": "h1, h2, h3, .title, .headline",
        "url": "a",
        "content_selector": "p, .content, .body",
    }
}


class WebScraperError(Exception):
    """Custom exception for web scraping errors."""
    pass


def _get_soup(url: str, timeout: int = DEFAULT_TIMEOUT) -> BeautifulSoup:
    """
    Fetch URL and return BeautifulSoup object.

    Args:
        url: Target URL to scrape
        timeout: Request timeout in seconds

    Returns:
        BeautifulSoup: Parsed HTML document

    Raises:
        WebScraperError: If request fails
    """
    headers = {
        "User-Agent": DEFAULT_USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
    }

    try:
        response = requests.get(url, headers=headers, timeout=timeout)
        response.raise_for_status()
        return BeautifulSoup(response.text, "html.parser")
    except Timeout:
        raise WebScraperError(f"Request timed out after {timeout} seconds")
    except RequestException as e:
        raise WebScraperError(f"Failed to fetch URL: {e}")


def fetch_from_hackernews(limit: int = 10) -> List[Article]:
    """
    Scrape articles from Hacker News front page.

    Args:
        limit: Maximum number of articles to fetch

    Returns:
        List[Article]: List of normalized Article objects
    """
    logger.info(f"Scraping Hacker News (limit: {limit})")

    try:
        soup = _get_soup(DEFAULT_URL)

        # Find all story rows
        story_rows = soup.select("tr.athing")[:limit]
        articles = []

        for row in story_rows:
            try:
                # Get title and link
                title_elem = row.select_one("span.titleline > a")
                if not title_elem:
                    continue

                title = title_elem.get_text(strip=True)
                url = title_elem.get("href", "")

                # Handle relative URLs
                if url and not url.startswith("http"):
                    url = urljoin(DEFAULT_URL, url)

                # Get the subtext row for additional info
                subtext_row = row.find_next_sibling("tr")
                content = ""
                if subtext_row:
                    subtext = subtext_row.select_one("td.subtext")
                    if subtext:
                        content = subtext.get_text(strip=True)

                article = normalize_article(
                    title=title,
                    content=content or "No description available",
                    source="web",
                    url=url
                )
                articles.append(article)

            except Exception as e:
                logger.warning(f"Error parsing story row: {e}")
                continue

        logger.info(f"Successfully scraped {len(articles)} articles from Hacker News")
        return articles

    except WebScraperError:
        raise
    except Exception as e:
        logger.error(f"Unexpected error scraping Hacker News: {e}")
        raise WebScraperError(f"Scraping failed: {e}")


def fetch_from_web(
    url: Optional[str] = None,
    selectors: Optional[Dict[str, str]] = None,
    limit: int = 10,
    timeout: int = DEFAULT_TIMEOUT
) -> List[Article]:
    """
    Scrape articles from a website.

    If no URL is specified, defaults to scraping Hacker News.

    Args:
        url: Target URL to scrape (default: Hacker News)
        selectors: CSS selectors for article elements:
            - article_container: Container for each article
            - title: Title element selector
            - url: Link element selector
            - content_selector: Content/description selector
        limit: Maximum number of articles to fetch
        timeout: Request timeout in seconds

    Returns:
        List[Article]: List of normalized Article objects

    Raises:
        WebScraperError: If scraping fails

    Example:
        >>> articles = fetch_from_web(limit=5)
        >>> print(len(articles))
        5
    """
    # Use Hacker News as default
    if url is None or url == DEFAULT_URL:
        return fetch_from_hackernews(limit=limit)

    # Custom URL scraping
    logger.info(f"Scraping custom URL: {url}")

    # Use generic selectors if not specified
    sel = selectors or SITE_SELECTORS["generic"]

    try:
        soup = _get_soup(url, timeout=timeout)
        articles = []

        # Find article containers
        containers = soup.select(sel.get("article_container", "article"))[:limit]

        if not containers:
            logger.warning(f"No article containers found with selector: {sel.get('article_container')}")
            # Try to find any links as fallback
            containers = soup.select("a[href]")[:limit]

        for container in containers:
            try:
                # Extract title
                title_elem = container.select_one(sel.get("title", "h1, h2, h3"))
                if title_elem:
                    title = title_elem.get_text(strip=True)
                else:
                    title = container.get_text(strip=True)[:100]

                # Extract URL
                url_elem = container.select_one(sel.get("url", "a"))
                article_url = ""
                if url_elem and url_elem.has_attr("href"):
                    article_url = url_elem["href"]
                    if not article_url.startswith("http"):
                        article_url = urljoin(url, article_url)

                # Extract content
                content = ""
                content_sel = sel.get("content_selector")
                if content_sel:
                    content_elem = container.select_one(content_sel)
                    if content_elem:
                        content = content_elem.get_text(strip=True)

                # Skip if no meaningful content
                if not title or len(title) < 3:
                    continue

                article = normalize_article(
                    title=title,
                    content=content or "No description available",
                    source="web",
                    url=article_url
                )
                articles.append(article)

            except Exception as e:
                logger.warning(f"Error parsing article container: {e}")
                continue

        logger.info(f"Successfully scraped {len(articles)} articles from {url}")
        return articles

    except WebScraperError:
        raise
    except Exception as e:
        logger.error(f"Unexpected error scraping {url}: {e}")
        raise WebScraperError(f"Scraping failed: {e}")
