# scraper.py
import os
import json
import logging
import requests
from tqdm import tqdm
from utils import backoff_sleep
import time 

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("jira-scraper")

BASE = "https://issues.apache.org/jira/rest/api/2/search"
HEADERS = {"Accept": "application/json"}
MAX_RESULTS = 100  # Jira page size

def load_checkpoint(project_key):
    path = f"checkpoints/{project_key}.json"
    if os.path.exists(path):
        with open(path, "r") as f:
            return json.load(f)
    return {"startAt": 0, "fetched": []}

def save_checkpoint(project_key, checkpoint):
    os.makedirs("checkpoints", exist_ok=True)
    with open(f"checkpoints/{project_key}.json", "w") as f:
        json.dump(checkpoint, f)

def save_raw_page(project_key, startAt, data):
    os.makedirs("raw", exist_ok=True)
    path = f"raw/{project_key}_{startAt}.json"
    with open(path, "w") as f:
        json.dump(data, f)
    return path

def fetch_project(project_key, max_pages=None):
    checkpoint = load_checkpoint(project_key)
    startAt = checkpoint.get("startAt", 0)
    attempt = 0

    fields = ",".join([
        "summary","description","comment","status","priority",
        "assignee","reporter","labels","created","updated","issuetype"
    ])
    jql = f"project={project_key} ORDER BY created ASC"
    params = {
        "jql": jql,
        "startAt": startAt,
        "maxResults": MAX_RESULTS,
        "fields": fields
    }

    page_count = 0
    while True:
        try:
            r = requests.get(BASE, headers=HEADERS, params=params, timeout=30)
        except requests.RequestException as e:
            logger.warning(f"Request exception: {e}. Retrying with backoff...")
            backoff_sleep(attempt)
            attempt += 1
            continue

        if r.status_code == 429:
            retry_after = r.headers.get("Retry-After")
            if retry_after:
                wait = int(retry_after)
                logger.info(f"429 received; sleeping Retry-After {wait}s")
                time.sleep(wait)
            else:
                backoff_sleep(attempt)
            attempt += 1
            continue
        elif 500 <= r.status_code < 600:
            logger.warning(f"Server error {r.status_code}. Backing off and retrying...")
            backoff_sleep(attempt)
            attempt += 1
            continue
        elif r.status_code == 403:
            logger.error(f"Access forbidden to project {project_key} (403). Stopping fetch.")
            break
        elif r.status_code != 200:
            logger.error(f"Unexpected status {r.status_code}: {r.text[:500]}")
            break

        attempt = 0
        data = r.json()

        # save raw page
        save_raw_page(project_key, params["startAt"], data)

        issues = data.get("issues", [])
        total = data.get("total", 0)
        fetched = len(issues)
        logger.info(f"Fetched {fetched} issues (startAt={params['startAt']}) of total {total} for {project_key}")

        # update checkpoint
        checkpoint["startAt"] = params["startAt"] + fetched
        save_checkpoint(project_key, checkpoint)

        page_count += 1
        if max_pages and page_count >= max_pages:
            logger.info("Reached max_pages limit. Stopping.")
            break

        if checkpoint["startAt"] >= total or fetched == 0:
            logger.info(f"Completed fetching project {project_key}.")
            break

        params["startAt"] = checkpoint["startAt"]

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--projects", nargs="+", required=True, help="Project keys to fetch (space separated)")
    parser.add_argument("--max-pages", type=int, default=None, help="Limit pages per project (for testing)")
    args = parser.parse_args()

    for prj in args.projects:
        logger.info(f"Starting fetch for project {prj}")
        fetch_project(prj, max_pages=args.max_pages)
