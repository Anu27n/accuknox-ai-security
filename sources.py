"""Shared paths and the two read-only API requests."""

from pathlib import Path
from urllib.parse import urlencode

import requests

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "output"
DB = OUT / "assignment.sqlite3"

WORKS = ["OL66554W", "OL66513W", "OL66562W", "OL1168007W", "OL1168083W"]
BOOK_URL = "https://openlibrary.org/search.json?" + urlencode(
    {
        "q": "key:(" + " OR ".join("/works/" + key for key in WORKS) + ")",
        "fields": "key,title,author_name,first_publish_year",
        "limit": len(WORKS),
    }
)
SCORE_URL = (
    "https://api.github.com/repos/AdiPersonalWorks/Random/contents/"
    "student_scores%20-%20student_scores.csv?ref=ec5181bd4719e7591d84b7d6843a967a556c04ac"
)


def fetch(url, snapshot, offline=False):
    if offline:
        return (DATA / snapshot).read_bytes().decode("utf-8-sig")
    headers = {"User-Agent": "BookScoreStudy/1.0"}
    if url == SCORE_URL:
        headers["Accept"] = "application/vnd.github.raw+json"
    response = requests.get(url, headers=headers, timeout=(5, 15))
    response.raise_for_status()
    return response.content.decode("utf-8-sig")
