import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path


PROJECT_DIR = Path(__file__).parent
DEFAULT_INPUT = PROJECT_DIR / "data" / "expected" / "cv-exemple-data-analyst.json"
DEFAULT_DATABASE = PROJECT_DIR / "data" / "processed" / "cv.sqlite3"


def _required_string(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} doit être une chaîne non vide.")
    return value.strip()


def _optional_string(value, field):
    if value is not None and not isinstance(value, str):
        raise ValueError(f"{field} doit être une chaîne ou null.")
    return value.strip() if value else None


def validate_resume(data):
    if not isinstance(data, dict):
        raise ValueError("Le JSON du CV doit être un objet.")

    for field in (
        "nom",
        "email",
        "telephone",
        "competences",
        "experiences",
        "formations",
    ):
        if field not in data:
            raise ValueError(f"Champ requis absent : {field}.")

    if data["nom"] is not None and not isinstance(data["nom"], str):
        raise ValueError("nom doit être une chaîne ou null.")
    if data["email"] is not None and not isinstance(data["email"], str):
        raise ValueError("email doit être une chaîne ou null.")
    if data["telephone"] is not None and not isinstance(data["telephone"], str):
        raise ValueError("telephone doit être une chaîne ou null.")
    for field in ("competences", "experiences", "formations"):
        if not isinstance(data[field], list):
            raise ValueError(f"{field} doit être une liste.")

    skills = [
        _required_string(skill, "Chaque compétence")
        for skill in data["competences"]
    ]
    experiences = []
    for experience in data["experiences"]:
        if not isinstance(experience, dict):
            raise ValueError("Chaque expérience doit être un objet.")
        experiences.append(
            (
                _required_string(experience.get("poste"), "poste"),
                _required_string(experience.get("entreprise"), "entreprise"),
                _optional_string(experience.get("lieu"), "lieu"),
                _optional_string(experience.get("periode"), "periode"),
            )
        )

    educations = []
    for education in data["formations"]:
        if not isinstance(education, dict):
            raise ValueError("Chaque formation doit être un objet.")
        educations.append(
            (
                _required_string(education.get("diplome"), "diplome"),
                _required_string(education.get("etablissement"), "etablissement"),
                _optional_string(education.get("annee"), "annee"),
            )
        )

    return {
        "nom": _optional_string(data["nom"], "nom"),
        "email": _optional_string(data["email"], "email"),
        "telephone": _optional_string(data["telephone"], "telephone"),
        "competences": list(dict.fromkeys(skills)),
        "experiences": experiences,
        "formations": educations,
    }


def initialize_database(connection):
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS cvs (
            id INTEGER PRIMARY KEY,
            source_file TEXT NOT NULL UNIQUE,
            nom TEXT,
            email TEXT,
            telephone TEXT
        );
        CREATE TABLE IF NOT EXISTS competences (
            cv_id INTEGER NOT NULL REFERENCES cvs(id) ON DELETE CASCADE,
            nom TEXT NOT NULL,
            PRIMARY KEY (cv_id, nom)
        );
        CREATE TABLE IF NOT EXISTS experiences (
            id INTEGER PRIMARY KEY,
            cv_id INTEGER NOT NULL REFERENCES cvs(id) ON DELETE CASCADE,
            poste TEXT NOT NULL,
            entreprise TEXT NOT NULL,
            lieu TEXT,
            periode TEXT
        );
        CREATE TABLE IF NOT EXISTS formations (
            id INTEGER PRIMARY KEY,
            cv_id INTEGER NOT NULL REFERENCES cvs(id) ON DELETE CASCADE,
            diplome TEXT NOT NULL,
            etablissement TEXT NOT NULL,
            annee TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_experiences_entreprise
            ON experiences(entreprise);
        """
    )


def import_resume(connection, data, source_file):
    resume = validate_resume(data)
    source_file = _required_string(source_file, "source_file")

    with connection:
        connection.execute(
            """
            INSERT INTO cvs (source_file, nom, email, telephone)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(source_file) DO UPDATE SET
                nom = excluded.nom,
                email = excluded.email,
                telephone = excluded.telephone
            """,
            (
                source_file,
                resume["nom"],
                resume["email"],
                resume["telephone"],
            ),
        )
        cv_id = connection.execute(
            "SELECT id FROM cvs WHERE source_file = ?", (source_file,)
        ).fetchone()[0]
        for table in ("competences", "experiences", "formations"):
            connection.execute(f"DELETE FROM {table} WHERE cv_id = ?", (cv_id,))

        connection.executemany(
            "INSERT INTO competences (cv_id, nom) VALUES (?, ?)",
            [(cv_id, skill) for skill in resume["competences"]],
        )
        connection.executemany(
            """
            INSERT INTO experiences (cv_id, poste, entreprise, lieu, periode)
            VALUES (?, ?, ?, ?, ?)
            """,
            [(cv_id, *experience) for experience in resume["experiences"]],
        )
        connection.executemany(
            """
            INSERT INTO formations (cv_id, diplome, etablissement, annee)
            VALUES (?, ?, ?, ?)
            """,
            [(cv_id, *education) for education in resume["formations"]],
        )
    return cv_id


def show_queries(connection):
    print("\nCompétences par CV :")
    for name, count in connection.execute(
        """
        SELECT cvs.nom, COUNT(competences.nom)
        FROM cvs
        LEFT JOIN competences ON competences.cv_id = cvs.id
        GROUP BY cvs.id
        ORDER BY cvs.nom
        """
    ):
        print(f"- {name or '(nom absent)'} : {count}")

    print("\nExpériences et employeurs :")
    for title, employer, period in connection.execute(
        """
        SELECT experiences.poste, experiences.entreprise, experiences.periode
        FROM experiences
        JOIN cvs ON cvs.id = experiences.cv_id
        ORDER BY cvs.nom, experiences.id
        """
    ):
        suffix = f" ({period})" if period else ""
        print(f"- {title} — {employer}{suffix}")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Importe le CV fictif de référence dans une base SQLite locale."
    )
    parser.add_argument(
        "--database",
        type=Path,
        default=DEFAULT_DATABASE,
        help="Fichier SQLite de sortie (défaut : data/processed/cv.sqlite3)",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    data = json.loads(DEFAULT_INPUT.read_text(encoding="utf-8"))
    database_path = args.database
    if not database_path.is_absolute():
        database_path = PROJECT_DIR / database_path
    database_path.parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(database_path)) as connection:
        initialize_database(connection)
        cv_id = import_resume(
            connection,
            data,
            "data/expected/cv-exemple-data-analyst.json",
        )
        print(f"CV importé (id={cv_id}) depuis {DEFAULT_INPUT.relative_to(PROJECT_DIR)}")
        print(f"Base SQLite : {database_path}")
        show_queries(connection)


if __name__ == "__main__":
    main()
