import copy
import json
from dataclasses import replace

import pytest

from school_lab.cli import main
from school_lab.errors import SubmissionError
from school_lab.hashing import submission_hash
from school_lab.models import AIDeclaration, Submission
from school_lab.parsing import parse_submission
from school_lab.repositories import InMemorySubmissionRepository
from school_lab.services import SubmissionService

RAW = {
    "schema_version": 1,
    "submission_id": "sub-001",
    "student_id": "student-001",
    "assignment_id": "assignment-01",
    "submitted_at": "2026-09-01T10:01:00+03:00",
    "text": "Решение с пояснением.",
    "code": "print(1)",
    "template_id": None,
    "ai_declaration": {"used": False, "tool": None, "purpose": None, "verified_by_student": True},
}


def test_parse_valid_submission_keeps_input() -> None:
    before = copy.deepcopy(RAW)

    value = parse_submission(RAW)

    assert RAW == before
    assert isinstance(value, Submission)
    assert value.submission_id == "sub-001"
    assert value.ai_declaration == AIDeclaration(False, None, None, True)


def test_strict_validation_rules() -> None:
    cases = [
        ({**RAW, "schema_version": True}, "schema_error", "schema_version"),
        ({**RAW, "schema_version": 2}, "unsupported_version", "schema_version"),
        ({**RAW, "submitted_at": "2026-09-01T10:00:00"}, "schema_error", "submitted_at"),
        ({**RAW, "student_id": "   "}, "schema_error", "student_id"),
        ({**RAW, "text": " ", "code": ""}, "schema_error", "text/code"),
        ({**RAW, "unknown": 1}, "schema_error", "unknown"),
    ]

    for raw, code, field in cases:
        with pytest.raises(SubmissionError) as caught:
            parse_submission(raw)
        assert caught.value.code == code
        assert caught.value.field == field


def test_submission_hash_is_stable_and_content_sensitive() -> None:
    value = parse_submission(RAW)
    reordered = dict(reversed(list(RAW.items())))

    assert submission_hash(parse_submission(reordered)) == submission_hash(value)
    assert submission_hash(replace(value, code=value.code + "\n")) != submission_hash(value)
    assert len(submission_hash(value)) == 64


def test_service_accepted_duplicate_and_conflict() -> None:
    repository = InMemorySubmissionRepository()
    service = SubmissionService(repository)

    assert service.accept(copy.deepcopy(RAW)).status == "accepted"
    assert service.accept(copy.deepcopy(RAW)).status == "duplicate"
    assert len(repository) == 1

    with pytest.raises(SubmissionError) as caught:
        service.accept({**copy.deepcopy(RAW), "code": "print(2)"})

    assert caught.value.code == "conflict"
    assert len(repository) == 1
    assert repository.get("sub-001").code == RAW["code"]


def test_cli_reports_partial_import_with_line_numbers(tmp_path, capsys) -> None:
    path = tmp_path / "mixed.jsonl"
    lines = [
        json.dumps(RAW),
        "{broken",
        json.dumps({**RAW, "submission_id": "sub-002"}),
        json.dumps(RAW),
        json.dumps({**RAW, "submission_id": "sub-003", "student_id": ""}),
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    exit_code = main(["import", str(path)])
    output = json.loads(capsys.readouterr().out)

    assert exit_code == 1
    assert output["accepted"] == ["sub-001", "sub-002"]
    assert output["duplicate"] == ["sub-001"]
    assert [error["line_no"] for error in output["errors"]] == [2, 5]
