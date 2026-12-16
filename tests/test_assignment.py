import sqlite3
import tempfile
import unittest
from contextlib import closing
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import requests

import books
import import_users
import scores
import sources


class ExerciseTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.db = self.folder / "test.sqlite3"

    def query(self, sql):
        with closing(sqlite3.connect(self.db)) as connection:
            return connection.execute(sql).fetchall()

    def test_book_replay_and_correction(self):
        rows = books.parse_books(sources.fetch(sources.BOOK_URL, "books.json", True))
        self.assertEqual(len(books.store_books(rows, self.db)), 5)
        self.assertEqual(len(books.store_books(rows, self.db)), 5)
        changed = books.store_books([(rows[0][0], "New title", "A", 2000)], self.db)
        self.assertEqual(len(changed), 5)
        self.assertEqual(changed[-1], ("New title", "A", 2000))

    def test_authors_and_missing_metadata(self):
        rows = books.parse_books(
            '{"docs":[{"key":"1","title":"X","author_name":["A","B"]},'
            '{"key":"2","title":"Y"}]}'
        )
        self.assertEqual(rows, [("1", "X", "A, B", None), ("2", "Y", None, None)])

    def test_bad_books(self):
        for text in [
            "not JSON",
            "[]",
            '{"docs":[]}',
            '{"docs":[{}]}',
            '{"docs":[{"key":"1","title":"x","first_publish_year":true}]}',
        ]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                books.parse_books(text)

    def test_score_snapshot_and_plot(self):
        values = scores.parse_scores(
            sources.fetch(sources.SCORE_URL, "scores.csv", True)
        )
        self.assertEqual((len(values), sum(values)), (25, 1287))
        image = self.folder / "scores.png"
        self.assertAlmostEqual(scores.plot_scores(values, image), 51.48)
        self.assertTrue(image.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))

    def test_boundaries(self):
        self.assertEqual(scores.parse_scores("Scores\n0\n100\n55.5"), [0, 100, 55.5])

    def test_bad_scores(self):
        for value in ["", "nan", "Infinity", "-1", "101", "abc", "12,5"]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                scores.parse_scores("Hours,Scores\n2," + value)
        for text in ["Scores\n", "Points\n3", "Scores,Scores\n3,4"]:
            with self.assertRaises(ValueError):
                scores.parse_scores(text)

    def test_csv_replay_quotes_and_case(self):
        for _ in range(2):
            self.assertEqual(import_users.run(db=self.db), 4)
        self.assertEqual(
            self.query("SELECT name FROM users ORDER BY email"),
            [("Asha M. Mehta",), ("Maya O'Neil",), ("Rao, Nikhil",), ("Zara Khan",)],
        )

    def test_csv_rollback_restores_prior_state(self):
        import_users.run(db=self.db)
        path = self.folder / "broken.csv"
        path.write_text(
            "name,email\nChanged,asha@example.org\nNew,new@example.org\nBad,missing",
            encoding="utf-8-sig",
        )
        with self.assertRaisesRegex(ValueError, "line 4"):
            import_users.run(path, self.db)
        self.assertEqual(self.query("SELECT count(*) FROM users"), [(4,)])
        self.assertEqual(
            self.query("SELECT name FROM users WHERE email='asha@example.org'"),
            [("Asha M. Mehta",)],
        )

    def test_csv_schema(self):
        for text in [
            "name\nA",
            "email,name,email",
            "name,email\n,A@b.com",
            "name,email\nA,x@y.z,B",
        ]:
            with self.assertRaises(ValueError):
                list(import_users.read_users(StringIO(text)))

    @patch("sources.requests.get")
    def test_api_failure_propagates(self, get):
        get.return_value.raise_for_status.side_effect = requests.HTTPError("503")
        with self.assertRaises(requests.HTTPError):
            books.run()
        self.assertIn("timeout", get.call_args.kwargs)
        get.side_effect = requests.Timeout()
        with self.assertRaises(requests.Timeout):
            scores.run()


if __name__ == "__main__":
    unittest.main()
