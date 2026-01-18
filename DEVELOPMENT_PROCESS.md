# Development Process Documentation

## Project: Multi-Source Data Ingestion Pipeline

This document outlines the thinking process, design decisions, and AI-assisted development approach used to build the multi-source data ingestion system.

---

## 1. Problem Analysis

### Initial Understanding

The task requires building a data ingestion system that:
1. Fetches articles from **NewsAPI** (REST API)
2. Reads articles from **CSV files** (local)
3. Scrapes articles from a **website** (web scraper)
4. Normalizes all data to a **common JSON format**
5. Handles errors gracefully

### Key Challenges Identified

1. **Data Heterogeneity**: Each source has different schemas, access methods, and failure modes
2. **Error Handling**: Network failures, missing files, rate limits, parsing errors
3. **Normalization**: Creating a unified schema while preserving meaningful data
4. **Extensibility**: Design that allows easy addition of new sources

---

## 2. Architecture Design

### Design Principles Applied

1. **Single Responsibility**: Each fetcher module handles one data source
2. **Common Interface**: All fetchers return `List[Article]`
3. **Graceful Degradation**: One source failing doesn't crash the pipeline
4. **Defensive Programming**: Validate inputs, handle edge cases

### Component Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  newsapi.py │     │ csv_reader  │     │ web_scraper │
│             │     │    .py      │     │    .py      │
└──────┬──────┘     └──────┬──────┘     └──────┬──────┘
       │                   │                   │
       └───────────────────┼───────────────────┘
                           │
                    ┌──────▼──────┐
                    │  common.py  │
                    │  (Article,  │
                    │ normalize)  │
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │   main.py   │
                    │ (orchestrate)│
                    └─────────────┘
```

---

## 3. Implementation Decisions

### 3.1 Article Dataclass

**Decision**: Use Python `dataclass` for the Article structure.

**Reasoning**:
- Type hints provide documentation and IDE support
- `to_dict()` method simplifies JSON serialization
- Immutable-ish structure prevents accidental modification

**AI Prompt Used**:
> "Design a dataclass for normalized articles with fields for title, content, source, url, and timestamp"

### 3.2 Error Handling Strategy

**Decision**: Custom exceptions for each fetcher + try-except wrappers in main.py

**Reasoning**:
- Custom exceptions (e.g., `NewsAPIError`) provide clear error types
- Wrappers in main.py catch errors and return empty lists
- Pipeline continues even if one source fails

**Example**:
```python
def fetch_newsapi_articles() -> List[Article]:
    try:
        return fetch_from_newsapi(...)
    except NewsAPIError as e:
        logger.error(f"NewsAPI failed: {e}")
        return []  # Graceful degradation
```

**Why not raise exceptions in main.py?**
- User experience: Better to get partial data than crash
- Logging captures the error for debugging
- Other sources can still contribute data

### 3.3 CSV Column Mapping

**Decision**: Flexible column detection with fallback list.

**AI Prompt Used**:
> "How to handle CSV files with different column names for the same data (e.g., 'title' vs 'headline')?"

**Solution**:
```python
TITLE_COLUMNS = ["title", "headline", "article_title", "heading"]

def _find_column(headers, candidates):
    for candidate in candidates:
        if candidate.lower() in [h.lower() for h in headers]:
            return candidate
    return None
```

**Benefit**: Works with CSVs from different sources without code changes.

### 3.4 Web Scraper Target

**Decision**: Default to Hacker News.

**Reasoning**:
- Clear terms of service that allow scraping
- Consistent HTML structure
- No authentication required
- Good example of a news aggregator

**Alternative Considered**: BBC News
- Rejected due to more complex HTML and potential ToS concerns

### 3.5 Encoding Detection

**Decision**: Try multiple encodings before falling back to UTF-8.

**AI Prompt Used**:
> "Best way to handle CSV files with unknown encodings in Python?"

**Solution**:
```python
def _detect_encoding(file_path):
    for encoding in ["utf-8", "utf-8-sig", "latin-1", "cp1252"]:
        try:
            with open(file_path, encoding=encoding) as f:
                f.read(1024)
            return encoding
        except UnicodeDecodeError:
            continue
    return "utf-8"  # Fallback
```

---

## 4. Testing Strategy

### Test Categories

1. **Unit Tests**: Test individual functions in isolation
2. **Integration Tests**: Test fetcher + normalization together
3. **Mock Tests**: Simulate API responses without network calls

### Key Testing Decisions

| Decision | Reasoning |
|----------|-----------|
| Use `responses` library | Mock HTTP requests cleanly |
| Use `tmp_path` fixture | Pytest provides temp directories |
| Test error paths | Ensure graceful handling |
| Test edge cases | Empty files, special characters, etc. |

### Coverage Goals

- Happy path: API returns data
- Error paths: Timeouts, 401, 429, missing files
- Edge cases: Empty content, special characters, encoding issues

---

## 5. AI-Assisted Development

### How AI Was Used

1. **Architecture Planning**: Discussed data flow and component design
2. **Error Handling Patterns**: Asked about best practices for API error handling
3. **Testing Strategies**: Got recommendations for testing HTTP calls
4. **Documentation**: Generated docstrings and type hints

### Example AI Interactions

**Prompt 1**: "What's the best way to structure a multi-source data ingestion system in Python?"

**Response Summary**: Suggested using a common interface (base class or protocol), separate modules per source, and a coordinator/orchestrator pattern.

**Prompt 2**: "How should I handle NewsAPI rate limits?"

**Response Summary**: Catch HTTP 429 errors, implement exponential backoff for retries, and surface clear error messages to users.

**Prompt 3**: "What CSS selectors work for scraping Hacker News?"

**Response Summary**: Provided specific selectors like `tr.athing`, `span.titleline > a` based on HN's HTML structure.

---

## 6. Challenges & Solutions

### Challenge 1: NewsAPI Content Truncation

**Problem**: NewsAPI free tier truncates content to 200 characters.

**Solution**: Fall back to `description` field when `content` is truncated or missing.

### Challenge 2: CSV Delimiter Detection

**Problem**: Different CSVs use different delimiters (comma, semicolon, tab).

**Solution**: Use `csv.Sniffer` to auto-detect the dialect.

### Challenge 3: Relative URLs in Web Scraping

**Problem**: Some links are relative (e.g., `/article/123`).

**Solution**: Use `urllib.parse.urljoin` to convert to absolute URLs.

---

## 7. Future Improvements

If I had more time, I would add:

1. **Async Fetching**: Use `aiohttp` to fetch all sources in parallel
2. **Retry Logic**: Exponential backoff for transient failures
3. **Caching**: Store responses to reduce API calls during development
4. **Configuration File**: YAML/JSON config for sources and settings
5. **Rate Limiting**: Respect API rate limits with proper delays
6. **Database Storage**: Option to store in SQLite instead of JSON

---

## 8. Running the Project

### Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Set up environment
cp .env.example .env
# Edit .env and add your NEWSAPI_KEY
```

### Run Pipeline

```bash
# Run all fetchers
python main.py

# Run single fetcher
python main.py --source newsapi
python main.py --source csv
python main.py --source web
```

### Run Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=fetchers --cov-report=term-missing
```

---

## 9. Conclusion

This project demonstrates:

1. **Clean Architecture**: Modular design with clear separation of concerns
2. **Robust Error Handling**: Graceful degradation, informative logging
3. **Extensibility**: Easy to add new data sources
4. **Testing**: Comprehensive test coverage with mocked external dependencies
5. **Documentation**: Clear docstrings, type hints, and this process document

The AI-assisted development approach accelerated implementation while maintaining code quality and best practices.
