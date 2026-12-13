import json
import sqlite3
import unittest
from pathlib import Path

from integrate_sqlite import import_resume, initialize_database


PROJECT_DIR = Path(__file__).parent
SAMPLE_PATH = PROJECT_DIR / "data" / "expected" / "cv-exemple-data-analyst.json"


class SQLiteIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        initialize_database(self.connection)
        self.resume = json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))

    def tearDown(self):
        self.connection.close()

    def test_imports_resume_and_related_rows(self):
        cv_id = import_resume(
            self.connection,
            self.resume,
            "data/expected/cv-exemple-data-analyst.json",
        )

        self.assertEqual(
            self.connection.execute(
                "SELECT nom, email, telephone FROM cvs WHERE id = ?", (cv_id,)
            ).fetchone(),
            ("Jean Dupont", "exemple@cvmaker.fr", "+33 6 45 85 95 65"),
        )
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM competences WHERE cv_id = ?", (cv_id,)
            ).fetchone()[0],
            len(self.resume["competences"]),
        )
        self.assertEqual(
            self.connection.execute(
                "SELECT poste, entreprise FROM experiences WHERE cv_id = ? ORDER BY id",
                (cv_id,),
            ).fetchall(),
            [
                (item["poste"], item["entreprise"])
                for item in self.resume["experiences"]
            ],
        )
        self.assertEqual(
            self.connection.execute(
                "SELECT diplome, etablissement FROM formations WHERE cv_id = ?",
                (cv_id,),
            ).fetchone(),
            (
                self.resume["formations"][0]["diplome"],
                self.resume["formations"][0]["etablissement"],
            ),
        )

    def test_reimport_replaces_child_rows_without_duplicates(self):
        source = "data/expected/cv-exemple-data-analyst.json"
        first_id = import_resume(self.connection, self.resume, source)
        changed_resume = dict(self.resume)
        changed_resume["competences"] = ["SQL"]
        second_id = import_resume(self.connection, changed_resume, source)

        self.assertEqual(first_id, second_id)
        self.assertEqual(
            self.connection.execute(
                "SELECT nom FROM competences WHERE cv_id = ?", (first_id,)
            ).fetchall(),
            [("SQL",)],
        )
        self.assertEqual(
            self.connection.execute("SELECT COUNT(*) FROM cvs").fetchone()[0],
            1,
        )

    def test_rejects_malformed_resume(self):
        with self.assertRaisesRegex(ValueError, "competences doit être une liste"):
            import_resume(
                self.connection,
                {**self.resume, "competences": "SQL"},
                "data/expected/cv-exemple-data-analyst.json",
            )

        self.assertEqual(
            self.connection.execute("SELECT COUNT(*) FROM cvs").fetchone()[0],
            0,
        )


if __name__ == "__main__":
    unittest.main()
