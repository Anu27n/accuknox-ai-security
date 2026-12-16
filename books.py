"""Task 1. Fetch book metadata, persist it, then read it back."""

import argparse
import json
import sqlite3
from contextlib import closing

from sources import BOOK_URL, DB, fetch


def parse_books(text):
    payload = json.loads(text)
    docs = payload.get("docs") if isinstance(payload, dict) else None
    if not isinstance(docs, list) or not docs:
        raise ValueError("Expected a non-empty Open Library docs array")
    rows = []
    for i, doc in enumerate(docs, 1):
        if not isinstance(doc, dict) or not doc:
            raise ValueError(f"Book {i} must be a non-empty object")
        key, title = doc.get("key"), doc.get("title")
        if not all(isinstance(v, str) and v.strip() for v in (key, title)):
            raise ValueError(f"Book {i} needs a work key and title")
        authors = doc.get("author_name", [])
        if not isinstance(authors, list) or not all(
            isinstance(a, str) and a.strip() for a in authors
        ):
            raise ValueError(f"Book {i} has invalid authors")
        year = doc.get("first_publish_year")
        if year is not None and (type(year) is not int or not 1 <= year <= 9999):
            raise ValueError(f"Book {i} has an invalid year")
        rows.append(
            (
                key.strip(),
                title.strip(),
                ", ".join(a.strip() for a in authors) or None,
                year,
            )
        )
    return rows


def store_books(rows, db=DB):
    db.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db)) as conn:
        with conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS books (
                    work_key TEXT PRIMARY KEY NOT NULL, title TEXT NOT NULL,
                    author TEXT, publication_year INTEGER
                )
            """)
            conn.executemany(
                """
                INSERT INTO books (work_key, title, author, publication_year)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(work_key) DO UPDATE SET title=excluded.title,
                    author=excluded.author, publication_year=excluded.publication_year
            """,
                rows,
            )
        return conn.execute("""
            SELECT title, author, publication_year FROM books
            ORDER BY publication_year IS NULL, publication_year, title
        """).fetchall()


def run(offline=False):
    rows = parse_books(fetch(BOOK_URL, "books.json", offline))
    stored = store_books(rows)
    print(f"Books in SQLite ({len(stored)})")
    for title, author, year in stored:
        print(f"{year or 'n.d.'}  {title}  /  {author or 'Unknown author'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    run(parser.parse_args().offline)
