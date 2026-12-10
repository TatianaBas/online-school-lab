from dataclasses import FrozenInstanceError

import pytest

from school_lab.models import AIDeclaration, Submission


def make_declaration() -> AIDeclaration:
    return AIDeclaration(
        used=False,
        tool=None,
        purpose=None,
        verified_by_student=True,
    )


def make_submission() -> Submission:
    return Submission(
        schema_version=1,
        submission_id="sub-001",
        student_id="student-001",
        assignment_id="assignment-01",
        submitted_at="2026-09-01T10:01:00+03:00",
        text="Учебное решение с пояснением алгоритма.",
        code="print('Hello')",
        template_id="template-01",
        ai_declaration=make_declaration(),
    )


def test_ai_declaration_creation() -> None:
    declaration = make_declaration()

    assert declaration.used is False
    assert declaration.tool is None
    assert declaration.purpose is None
    assert declaration.verified_by_student is True


def test_submission_creation() -> None:
    submission = make_submission()

    assert submission.submission_id == "sub-001"
    assert submission.student_id == "student-001"
    assert submission.assignment_id == "assignment-01"
    assert submission.schema_version == 1
    assert submission.ai_declaration.used is False


def test_submission_timezone() -> None:
    submission = make_submission()

    assert submission.submitted_at.endswith("+03:00")


def test_submission_is_immutable() -> None:
    submission = make_submission()

    with pytest.raises(FrozenInstanceError):
        submission.student_id = "student-002"


def test_ai_declaration_is_immutable() -> None:
    declaration = make_declaration()

    with pytest.raises(FrozenInstanceError):
        declaration.used = True
