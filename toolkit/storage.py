"""SQLite persistence for completed and in-progress assessments."""

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


DEFAULT_DB_PATH = Path(__file__).resolve().parents[1] / "data" / "assessments.db"


def _connect(db_path=DEFAULT_DB_PATH):
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    return connection


def initialise_database(db_path=DEFAULT_DB_PATH):
    with closing(_connect(db_path)) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS assessments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                organisation_name TEXT NOT NULL,
                sector TEXT,
                assessor TEXT,
                assessment_date TEXT,
                created_at TEXT NOT NULL,
                answers_json TEXT NOT NULL,
                results_json TEXT NOT NULL
            )
            """
        )
        connection.commit()


def save_assessment(organisation, answers, results, db_path=DEFAULT_DB_PATH):
    initialise_database(db_path)
    created_at = datetime.now(timezone.utc).isoformat()
    with closing(_connect(db_path)) as connection:
        cursor = connection.execute(
            """
            INSERT INTO assessments (
                organisation_name, sector, assessor, assessment_date,
                created_at, answers_json, results_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                organisation.get("name", "").strip() or "Unnamed organisation",
                organisation.get("sector", "").strip(),
                organisation.get("assessor", "").strip(),
                organisation.get("date", ""),
                created_at,
                json.dumps(answers, ensure_ascii=False),
                json.dumps(results, ensure_ascii=False),
            ),
        )
        connection.commit()
        assessment_id = cursor.lastrowid
    return assessment_id


def list_assessments(db_path=DEFAULT_DB_PATH):
    initialise_database(db_path)
    with closing(_connect(db_path)) as connection:
        rows = connection.execute(
            """
            SELECT id, organisation_name, sector, assessor, assessment_date,
                   created_at,
                   json_extract(results_json, '$.overall_score') AS overall_score
            FROM assessments
            ORDER BY id DESC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def load_assessment(assessment_id, db_path=DEFAULT_DB_PATH):
    initialise_database(db_path)
    with closing(_connect(db_path)) as connection:
        row = connection.execute(
            "SELECT * FROM assessments WHERE id = ?", (int(assessment_id),)
        ).fetchone()
    if row is None:
        raise KeyError(f"Assessment {assessment_id} does not exist")
    return {
        "id": row["id"],
        "organisation": {
            "name": row["organisation_name"],
            "sector": row["sector"],
            "assessor": row["assessor"],
            "date": row["assessment_date"],
        },
        "created_at": row["created_at"],
        "answers": json.loads(row["answers_json"]),
        "results": json.loads(row["results_json"]),
    }


def assessment_count(db_path=DEFAULT_DB_PATH):
    initialise_database(db_path)
    with closing(_connect(db_path)) as connection:
        return connection.execute("SELECT COUNT(*) FROM assessments").fetchone()[0]
