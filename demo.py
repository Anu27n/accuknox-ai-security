"""Run all three exercises using live APIs or the saved samples."""

import argparse
import csv
import sqlite3
import sys

import requests

import books
import import_users
import scores


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline", action="store_true", help="Use both API snapshots in data/"
    )
    args = parser.parse_args()
    print("Source:", "local snapshots" if args.offline else "live APIs")
    try:
        books.run(args.offline)
        scores.run(args.offline)
        import_users.run()
    except requests.RequestException as error:
        sys.exit(f"API failure: {error}. Use --offline for the saved examples.")
    except (ValueError, csv.Error, sqlite3.Error, OSError) as error:
        sys.exit(f"Unable to finish: {error}")


if __name__ == "__main__":
    main()
