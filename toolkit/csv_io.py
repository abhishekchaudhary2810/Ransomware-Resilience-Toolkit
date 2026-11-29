"""CSV import, export and sample-profile loading."""

import csv
import io
from pathlib import Path

from .questions import QUESTIONS


QUESTION_IDS = {question["id"] for question in QUESTIONS}
DEFAULT_SAMPLE_PATH = Path(__file__).resolve().parents[1] / "data" / "sample_case_studies.csv"


def assessment_to_csv(organisation, answers):
    output = io.StringIO()
    fields = [
        "organisation",
        "sector",
        "assessor",
        "assessment_date",
        "question_id",
        "maturity",
        "evidence",
        "evidence_note",
        "action_note",
    ]
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    for question in QUESTIONS:
        answer = answers.get(question["id"], {})
        writer.writerow(
            {
                "organisation": organisation.get("name", ""),
                "sector": organisation.get("sector", ""),
                "assessor": organisation.get("assessor", ""),
                "assessment_date": organisation.get("date", ""),
                "question_id": question["id"],
                "maturity": answer.get("maturity", 0),
                "evidence": answer.get("evidence", 0),
                "evidence_note": answer.get("evidence_note", ""),
                "action_note": answer.get("action_note", ""),
            }
        )
    return output.getvalue()


def _read_text(source):
    if hasattr(source, "read"):
        value = source.read()
        return value.decode("utf-8-sig") if isinstance(value, bytes) else value
    return str(source)


def parse_assessment_csv(source):
    reader = csv.DictReader(io.StringIO(_read_text(source)))
    required = {"question_id", "maturity", "evidence"}
    if not reader.fieldnames or not required.issubset(reader.fieldnames):
        raise ValueError("CSV must contain question_id, maturity and evidence columns")

    answers = {}
    organisation = {"name": "", "sector": "", "assessor": "", "date": ""}
    for row_number, row in enumerate(reader, start=2):
        question_id = (row.get("question_id") or "").strip()
        if question_id not in QUESTION_IDS:
            raise ValueError(f"Row {row_number}: unknown question_id '{question_id}'")
        try:
            maturity = int(row["maturity"])
            evidence = int(row["evidence"])
        except (TypeError, ValueError) as error:
            raise ValueError(f"Row {row_number}: maturity and evidence must be integers") from error
        if maturity not in range(5) or evidence not in range(4):
            raise ValueError(f"Row {row_number}: maturity must be 0-4 and evidence 0-3")
        if question_id in answers:
            raise ValueError(f"Row {row_number}: duplicate question_id '{question_id}'")
        answers[question_id] = {
            "maturity": maturity,
            "evidence": evidence,
            "evidence_note": (row.get("evidence_note") or "").strip(),
            "action_note": (row.get("action_note") or "").strip(),
        }
        if not organisation["name"]:
            organisation = {
                "name": (row.get("organisation") or "Imported assessment").strip(),
                "sector": (row.get("sector") or "").strip(),
                "assessor": (row.get("assessor") or "").strip(),
                "date": (row.get("assessment_date") or "").strip(),
            }
    if not answers:
        raise ValueError("CSV contains no assessment rows")
    return organisation, answers


def load_sample_profiles(path=DEFAULT_SAMPLE_PATH):
    profiles = {}
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            profile_id = row["profile_id"]
            profile = profiles.setdefault(
                profile_id,
                {
                    "label": row["profile_name"],
                    "organisation": {
                        "name": row["profile_name"],
                        "sector": row["sector"],
                        "assessor": "Demonstration dataset",
                        "date": row["assessment_date"],
                    },
                    "expected_band": row["expected_band"],
                    "answers": {},
                },
            )
            profile["answers"][row["question_id"]] = {
                "maturity": int(row["maturity"]),
                "evidence": int(row["evidence"]),
                "evidence_note": row["evidence_note"],
                "action_note": row["action_note"],
            }
    return profiles
