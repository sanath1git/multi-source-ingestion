# Fetchers package
from .common import Article, normalize_article, get_current_timestamp
from .newsapi import fetch_from_newsapi
from .csv_reader import fetch_from_csv
from .web_scraper import fetch_from_web

__all__ = [
    "Article",
    "normalize_article",
    "get_current_timestamp",
    "fetch_from_newsapi",
    "fetch_from_csv",
    "fetch_from_web",
]
