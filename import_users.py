"""Task 3. Update users from a UTF-8 CSV in a single transaction."""

import argparse
import csv
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from sources import DATA, DB

SAMPLE = DATA / "users.csv"


def read_users(stream):
    reader = csv.DictReader(stream, strict=True)
    headers = reader.fieldnames or []
    if len(set(headers)) != len(headers) or not {"name", "email"} <= set(headers):
        raise ValueError("Expected unique headers including name and email")
    for row in reader:
        name = (row["name"] or "").strip()
        email = (row["email"] or "").strip().casefold()
        if (
            None in row
            or not name
            or not re.fullmatch(r"[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+", email)
        ):
            raise ValueError(f"Invalid user at CSV line {reader.line_num}")
        yield name, email


def run(path=SAMPLE, db=DB):
    db.parent.mkdir(parents=True, exist_ok=True)
    with (
        path.open(encoding="utf-8-sig", newline="") as stream,
        closing(sqlite3.connect(db)) as conn,
    ):
        with conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS users (name TEXT NOT NULL, email TEXT PRIMARY KEY NOT NULL)"
            )
            # Streaming the rows keeps the memory requirement independent of file size.
            result = conn.executemany(
                """
                INSERT INTO users (name, email) VALUES (?, ?)
                ON CONFLICT(email) DO UPDATE SET name=excluded.name
            """,
                read_users(stream),
            )
        count = conn.execute("SELECT count(*) FROM users").fetchone()[0]
        print(f"Processed {result.rowcount} CSV rows. Users in SQLite: {count}")
        return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", type=Path, nargs="?", default=SAMPLE)
    run(parser.parse_args().csv_path)
