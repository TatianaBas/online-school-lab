import copy
import json
from pathlib import Path

import pytest

from school_lab.parsing import parse_submission
from school_lab.sources import InMemorySource, JSONLSource, SubmissionSource

PUBLIC = [
    {
        "schema_version": 1,
        "submission_id": "sub-001",
        "student_id": "student-001",
        "assignment_id": "assignment-01",
        "submitted_at": "2026-09-01T10:01:00+03:00",
        "text": "Первое решение",
        "code": "print(1)",
        "template_id": None,
        "ai_declaration": {
            "used": False,
            "tool": None,
            "purpose": None,
            "verified_by_student": True,
        },
    },
    {
        "schema_version": 1,
        "submission_id": "sub-002",
        "student_id": "student-002",
        "assignment_id": "assignment-01",
        "submitted_at": "2026-09-01T10:02:00+03:00",
        "text": "Второе решение",
        "code": "print(2)",
        "template_id": None,
        "ai_declaration": {
            "used": False,
            "tool": None,
            "purpose": None,
            "verified_by_student": True,
        },
    },
]


def write_jsonl(path: Path, values: list[dict[str, object]]) -> None:
    path.write_text(
        "".join(json.dumps(value, ensure_ascii=False) + "\n" for value in values),
        encoding="utf-8",
    )


@pytest.fixture(params=["in_memory", "jsonl"])
def source(request: pytest.FixtureRequest, tmp_path: Path) -> SubmissionSource:
    if request.param == "in_memory":
        return InMemorySource(PUBLIC)
    path = tmp_path / "submissions.jsonl"
    write_jsonl(path, PUBLIC)
    return JSONLSource(path)


def test_source_contract(source: SubmissionSource) -> None:
    with source.open() as records:
        loaded = list(records)

    assert [record.line_no for record in loaded] == [1, 2]
    assert [record.raw for record in loaded] == PUBLIC
    assert all(record.error is None for record in loaded)
    for record in loaded:
        assert parse_submission(record.raw).submission_id


def test_in_memory_source_isolated_from_caller(tmp_path: Path) -> None:
    values = [copy.deepcopy(PUBLIC[0])]
    source = InMemorySource(values)

    values[0]["student_id"] = "mutated"
    with source.open() as records:
        record = next(records)

    assert isinstance(record.raw, dict)
    assert record.raw["student_id"] == "student-001"


def test_jsonl_closes_file_on_early_break(tmp_path: Path) -> None:
    path = tmp_path / "submissions.jsonl"
    write_jsonl(path, PUBLIC)
    source = JSONLSource(path)

    with source.open() as records:
        next(records)

    assert source.last_closed is True


def test_jsonl_closes_file_on_consumer_error(tmp_path: Path) -> None:
    path = tmp_path / "submissions.jsonl"
    write_jsonl(path, PUBLIC)
    source = JSONLSource(path)

    with pytest.raises(RuntimeError):
        with source.open() as records:
            next(records)
            raise RuntimeError("ошибка потребителя")

    assert source.last_closed is True


def test_jsonl_reports_bad_line_and_continues(tmp_path: Path) -> None:
    path = tmp_path / "mixed.jsonl"
    path.write_text(
        json.dumps(PUBLIC[0], ensure_ascii=False) + "\n"
        + "{broken\n"
        + json.dumps(PUBLIC[1], ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    with JSONLSource(path).open() as records:
        loaded = list(records)

    assert [record.line_no for record in loaded] == [1, 2, 3]
    assert loaded[0].error is None
    assert loaded[1].error is not None
    assert loaded[1].error.code == "invalid_json"
    assert loaded[2].error is None
