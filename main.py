"""
Multi-Source Data Ingestion - Main Entry Point

This script orchestrates data fetching from multiple sources:
1. NewsAPI (REST API)
2. CSV file (local)
3. Web scraper (Hacker News)

All data is normalized to a common JSON format and saved to output/articles.json.

Usage:
    python main.py                    # Run all fetchers
    python main.py --source newsapi   # Run specific fetcher
    python main.py --help             # Show help

Environment Variables:
    NEWSAPI_KEY: Your NewsAPI API key (required for newsapi source)
"""

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime, timezone

from dotenv import load_dotenv

from fetchers import (
    Article,
    fetch_from_newsapi,
    fetch_from_csv,
    fetch_from_web,
)
from fetchers.newsapi import NewsAPIError
from fetchers.csv_reader import CSVReaderError
from fetchers.web_scraper import WebScraperError

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
    ]
)
logger = logging.getLogger(__name__)

# Project paths
PROJECT_ROOT = Path(__file__).parent
OUTPUT_DIR = PROJECT_ROOT / "output"
SAMPLE_CSV = PROJECT_ROOT / "sample_data.csv"
OUTPUT_FILE = OUTPUT_DIR / "articles.json"


def fetch_newsapi_articles() -> List[Article]:
    """
    Fetch articles from NewsAPI with error handling.

    Returns:
        List[Article]: Articles from NewsAPI, or empty list on error
    """
    logger.info("=" * 50)
    logger.info("Fetching from NewsAPI...")
    logger.info("=" * 50)

    try:
        articles = fetch_from_newsapi(
            query="technology",
            page_size=10
        )
        logger.info(f"NewsAPI: Successfully fetched {len(articles)} articles")
        return articles

    except NewsAPIError as e:
        logger.error(f"NewsAPI fetch failed: {e}")
        logger.info("Continuing with other sources...")
        return []


def fetch_csv_articles() -> List[Article]:
    """
    Fetch articles from local CSV file with error handling.

    Returns:
        List[Article]: Articles from CSV, or empty list on error
    """
    logger.info("=" * 50)
    logger.info("Fetching from CSV file...")
    logger.info("=" * 50)

    try:
        articles = fetch_from_csv(str(SAMPLE_CSV))
        logger.info(f"CSV: Successfully fetched {len(articles)} articles")
        return articles

    except CSVReaderError as e:
        logger.error(f"CSV fetch failed: {e}")
        logger.info("Continuing with other sources...")
        return []


def fetch_web_articles() -> List[Article]:
    """
    Fetch articles from web scraper with error handling.

    Returns:
        List[Article]: Articles from web, or empty list on error
    """
    logger.info("=" * 50)
    logger.info("Fetching from Web (Hacker News)...")
    logger.info("=" * 50)

    try:
        articles = fetch_from_web(limit=10)
        logger.info(f"Web: Successfully fetched {len(articles)} articles")
        return articles

    except WebScraperError as e:
        logger.error(f"Web scraping failed: {e}")
        logger.info("Continuing with other sources...")
        return []


def save_articles(articles: List[Article], output_path: Path) -> None:
    """
    Save articles to JSON file.

    Args:
        articles: List of Article objects to save
        output_path: Path to output JSON file
    """
    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Convert articles to dictionaries
    data = [article.to_dict() for article in articles]

    # Write to JSON file
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    logger.info(f"Saved {len(articles)} articles to {output_path}")


def generate_summary(articles: List[Article]) -> Dict[str, Any]:
    """
    Generate a summary of fetched articles.

    Args:
        articles: List of Article objects

    Returns:
        dict: Summary statistics
    """
    source_counts = {}
    for article in articles:
        source = article.source
        source_counts[source] = source_counts.get(source, 0) + 1

    return {
        "total_articles": len(articles),
        "by_source": source_counts,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    }


def run_all_fetchers() -> List[Article]:
    """
    Run all fetchers and combine results.

    Returns:
        List[Article]: Combined list of articles from all sources
    """
    all_articles = []

    # Fetch from all sources
    all_articles.extend(fetch_newsapi_articles())
    all_articles.extend(fetch_csv_articles())
    all_articles.extend(fetch_web_articles())

    return all_articles


def run_single_fetcher(source: str) -> List[Article]:
    """
    Run a single fetcher by source name.

    Args:
        source: Source name (newsapi, csv, web)

    Returns:
        List[Article]: Articles from the specified source
    """
    fetchers = {
        "newsapi": fetch_newsapi_articles,
        "csv": fetch_csv_articles,
        "web": fetch_web_articles,
    }

    if source not in fetchers:
        logger.error(f"Unknown source: {source}. Available: {list(fetchers.keys())}")
        return []

    return fetchers[source]()


def main():
    """Main entry point for the data ingestion pipeline."""
    parser = argparse.ArgumentParser(
        description="Multi-Source Data Ingestion Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python main.py                    # Run all fetchers
    python main.py --source newsapi   # Fetch only from NewsAPI
    python main.py --source csv       # Fetch only from CSV
    python main.py --source web       # Fetch only from web scraper
        """
    )
    parser.add_argument(
        "--source",
        choices=["newsapi", "csv", "web"],
        help="Run only a specific fetcher"
    )
    parser.add_argument(
        "--output",
        type=str,
        default=str(OUTPUT_FILE),
        help=f"Output JSON file path (default: {OUTPUT_FILE})"
    )

    args = parser.parse_args()

    logger.info("=" * 60)
    logger.info("Multi-Source Data Ingestion Pipeline")
    logger.info("=" * 60)

    # Fetch articles
    if args.source:
        logger.info(f"Running single fetcher: {args.source}")
        articles = run_single_fetcher(args.source)
    else:
        logger.info("Running all fetchers...")
        articles = run_all_fetchers()

    # Check if any articles were fetched
    if not articles:
        logger.warning("No articles were fetched from any source!")
        logger.info("Please check:")
        logger.info("  - NEWSAPI_KEY is set in .env file")
        logger.info(f"  - {SAMPLE_CSV} exists and is valid")
        logger.info("  - Internet connection for web scraping")
        return 1

    # Generate and display summary
    summary = generate_summary(articles)
    logger.info("=" * 60)
    logger.info("Summary")
    logger.info("=" * 60)
    logger.info(f"Total articles: {summary['total_articles']}")
    for source, count in summary['by_source'].items():
        logger.info(f"  - {source}: {count} articles")

    # Save to JSON
    output_path = Path(args.output)
    save_articles(articles, output_path)

    logger.info("=" * 60)
    logger.info("Pipeline completed successfully!")
    logger.info("=" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(main())
