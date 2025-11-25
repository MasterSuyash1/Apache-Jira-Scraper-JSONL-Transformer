# utils.py
import time
import random
import logging
from bs4 import BeautifulSoup
from dateutil.parser import parse as parse_date

logger = logging.getLogger(__name__)

def html_to_text(html):
    if html is None:
        return ""
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(separator="\n")
    # normalize whitespace
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())

def backoff_sleep(attempt, base=1.0, cap=60.0):
    # exponential backoff with jitter
    exp = min(cap, base * (2 ** attempt))
    jitter = random.uniform(0, exp * 0.1)
    sleep_time = exp + jitter
    logger.debug(f"backoff sleeping {sleep_time:.2f}s (attempt {attempt})")
    time.sleep(sleep_time)

def parse_timestamp(ts):
    if ts is None:
        return None
    try:
        return parse_date(ts).isoformat()
    except Exception:
        return ts
