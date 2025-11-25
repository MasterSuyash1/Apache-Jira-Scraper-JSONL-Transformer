# 📘 Apache Jira Scraper & JSONL Transformer  
### A robust pipeline for extracting, cleaning, and transforming Apache Jira issue data for LLM training

---

## 📌 Overview

This project implements a **fault-tolerant, resumable, and efficient data scraping pipeline** that collects issue data from **Apache Jira** and converts it into **clean JSONL files** suitable for training Large Language Models (LLMs).

The pipeline consists of:

1. **Scraper** – Extracts issues, comments, and metadata using Jira’s REST API.  
2. **Transformer** – Converts raw issue data into structured JSONL.  
3. **Utility functions** – HTML cleaning, timestamp normalization, and retry backoff.

This assignment demonstrates the ability to handle real-world data inconsistencies, design resilient systems, and prepare high-quality corpora.

---

## 🧩 Features

### ✔ Robust Data Scraping  
- Fetches issues, fields, metadata, comments  
- Handles **pagination**, **timeouts**, **429**, **5xx**, and **network failures**  
- Supports **resume-on-interrupt** via checkpoints  
- Saves raw pages for reproducibility and debugging

### ✔ Clean Data Transformation  
- Converts HTML descriptions/comments → **plain text**  
- Normalizes timestamps to ISO-8601  
- Creates one JSON object per line (**JSONL**)  
- Includes **derived fields** (summary, qna_pairs, classification) for downstream LLM tasks

### ✔ Optimization & Reliability  
- Exponential backoff with jitter  
- Minimal field selection for efficient API calls  
- Page-level persistence  
- Clean separation of scraping and transformation stages

---

## 📂 Directory Structure
```
├── scraper.py
├── transform.py
├── utils.py
├── requirements.txt
├── checkpoints/    #auto-created, stores resume progress
├── raw/  #auto-created, stores raw API pages
└── output/   # auto-created, stores JSONL files

```

## 🛠 Tech Stack & Tools

| Component | Choice | Why |
|----------|--------|-----|
| Language | Python 3 | mature ecosystem for scraping & data processing |
| HTTP client | `requests` | easy, reliable, handles retry-friendly errors |
| Retry/backoff | custom logic | gives flexibility and control |
| Parsing | `BeautifulSoup4` | robust HTML → text cleaning |
| Timestamp handling | `python-dateutil` | consistent ISO timestamp handling |
| CLI | argparse | clean interface for multi-project scraping |

---


##  Getting Started

### 1. Create and activate virtual environment

```bash
python3 -m venv venv
source venv/bin/activate   # Linux/Mac
venv\Scripts\activate      # Windows

```
### 2. Install dependencies

``` bash 
pip install -r requirements.txt 
```
### 3. Step 1: Scrape Apache Jira Issues

``` bash
python scraper.py --projects HADOOP HDFS SPARK
```
For testing fewer pages:
``` bash
python scraper.py --projects HADOOP HDFS SPARK --max-pages 2
```

Outputs saved to:

- raw/PROJECT_startAt.json

- checkpoints/PROJECT.json

### 3. Step 2: Transform Raw Data → JSONL

``` bash 
python transform.py --projects HADOOP HDFS SPARK
```
Outputs saved to:

- output/HADOOP.jsonl

- output/HDFS.jsonl

- output/SPARK.jsonl

Each line contains:
``` json 
{
  "id": "HADOOP-8",
  "project": "HADOOP",
  "title": "NDFS DataNode advertises localhost...",
  "status": "Closed",
  "priority": "Major",
  "assignee": null,
  "reporter": "Peter Sandström",
  "labels": [],
  "created": "2005-07-24T23:46:18+00:00",
  "updated": "2015-05-18T04:15:07+00:00",
  "issuetype": "Bug",
  "description": "",
  "comments": [...],
  "derived": { "summary": null, "qna_pairs": null, "classification": null }
}
```
## Architecture Overview

### 1. Scraper Component
- Builds JQL queries for each project and requests Jira’s REST API (`/search`).
- Uses `startAt` and `maxResults` for pagination.
- Implements:
  - Timeout handling  
  - Retries with exponential backoff and jitter  
  - 429 (rate limit) handling (honors `Retry-After` header if present)  
  - 500–599 server error retries  
- Persists raw JSON pages to the `raw/` directory.
- Maintains per-project checkpoint files in `checkpoints/`.
- Safe to stop and restart; scraper automatically resumes from the last saved `startAt`.
- Requests only required fields to optimize payload size.
- Ensures idempotency: repeated runs do not re-download already saved pages.

---

### 2. Transformer Component
- Loads raw pages for each project from the `raw/` directory.
- Iterates over issues inside each page and extracts:
  - Metadata (status, priority, reporter, created, updated, labels, etc.)
  - Issue title and description  
  - Comments (author, timestamp, body)  
- Converts HTML descriptions and comment bodies into clean **plain text** using BeautifulSoup.
- Normalizes all timestamps to **ISO-8601** using `dateutil`.
- Determines project name through:
  - `fields.project.key`, **or**
  - fallback extraction from issue key (e.g., `"HADOOP-8" → "HADOOP"`).
- Produces a clean JSON object per issue.
- Writes the final dataset in **JSONL format**, one issue per line, under `output/PROJECT.jsonl`.
- Avoids memory overhead by streaming file output.

---

### 3. Utility Layer (`utils.py`)
- **`html_to_text()`**  
  Safely converts HTML/Wiki markup to clean plain text, preserving readable formatting.
- **`parse_timestamp()`**  
  Converts Jira timestamps of various formats into consistent ISO-8601 format.
- **`backoff_sleep(attempt)`**  
  Implements exponential backoff with jitter for retry logic.
- Ensures modularity, code reuse, and cleaner scraper/transformer logic.

---

## Edge Cases Handled

| Edge Case | How It’s Handled |
|----------|------------------|
| Missing project field | Fallback derived from issue key (`"ABC-123" → "ABC"`) |
| Missing description | Saved as empty string (`""`) |
| Missing assignee | Saved as `null` |
| No comments | Saved as empty list (`[]`) |
| HTML in description/comments | Stripped safely via BeautifulSoup |
| Network timeouts | Automatic retries with backoff |
| HTTP 429 rate limit | Honors `Retry-After` or uses backoff |
| HTTP 5xx server errors | Retries with backoff |
| Unexpected JSON shapes | Handled via safe `.get()` operations |
| End of pagination | Stops when `startAt >= total` or no issues returned |
| Interrupted execution | Resumes using checkpoint |

---

## Optimizations Implemented
- **Field-level filtering** reduces response payload size.
- **Page-level checkpointing** ensures efficient resume and prevents repeated downloads.
- **Separation of raw scraping and transformation** allows reprocessing without API calls.
- **Exponential backoff + jitter** prevents aggressive retrying and avoids API rate-limit bursts.
- **Chunked I/O writing** ensures memory-efficiency when generating JSONL.
- **Minimal dependencies**, keeping environment lightweight and fast.

---

## Possible Future Improvements
- Implement **async scraping** with `aiohttp` for higher throughput.
- Add **incremental updates** using JQL (`updated >= "timestamp"`).
- Add a post-processing stage to populate:
  - `derived.summary`
  - `derived.qna_pairs`
  - `derived.classification`
- Save raw pages to **SQLite/Parquet** for easier querying.
- Add **unit tests** for utilities and transformer logic.
- Implement **schema validation** using JSON Schema.
- Add **issue changelog extraction** for richer temporal insights.
- Add **parallel per-project workers** for large-scale runs.

---

## Conclusion
This system successfully implements a **robust, scalable, and fault-tolerant** pipeline for scraping Apache Jira issue data and converting it into high-quality JSONL suitable for LLM training. The architecture supports retries, backoff, checkpointing, and clean data transformation, fully meeting the assignment requirements.

---
