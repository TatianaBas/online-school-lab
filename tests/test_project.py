import json
from pathlib import Path

from school_lab.parsing import decode_json, parse_submission
from school_lab.repositories import InMemorySubmissionRepository
from school_lab.services import SubmissionService, import_jsonl

DATA_DIR = Path(__file__).resolve().parents[1]


def read_lines(name: str) -> list[str]:
    text = (DATA_DIR / name).read_text(encoding="utf-8")
    return [line for line in text.splitlines() if line.strip()]


def test_valid_submissions_parse() -> None:
    lines = read_lines("submissions.jsonl")

    assert lines
    for line in lines:
        value = parse_submission(decode_json(line))
        assert value.submission_id


def test_valid_submissions_are_accepted() -> None:
    repository = InMemorySubmissionRepository()
    summary = import_jsonl(DATA_DIR / "submissions.jsonl", SubmissionService(repository))

    assert summary.errors == []
    assert summary.accepted
    assert summary.duplicate == []
    assert len(repository) == len(summary.accepted)


def test_invalid_submissions_are_rejected() -> None:
    summary = import_jsonl(
        DATA_DIR / "invalid_submissions.jsonl",
        SubmissionService(InMemorySubmissionRepository()),
    )

    assert summary.accepted == []
    assert summary.errors
    assert all("line_no" in error for error in summary.errors)


def test_assignments_file() -> None:
    data = json.loads((DATA_DIR / "assignments.json").read_text(encoding="utf-8"))

    assert isinstance(data, list)
    assert data
    for item in data:
        assert item["assignment_id"]
        assert "allowed_template" in item
