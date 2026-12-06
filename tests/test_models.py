
from datetime import datetime

from online_school.models import Submission, AIDeclaration
import pytest
from dataclasses import FrozenInstanceError

def test_ai_declaration_creation():
    declaration = AIDeclaration(
        used=False,
        tool=None,
        purpose=None,
        verified_by_student=True
    )

    assert declaration.used is False
    assert declaration.tool is None
    assert declaration.purpose is None
    assert declaration.verified_by_student is True


def test_submission_creation():
    declaration = AIDeclaration(
        used=False,
        tool=None,
        purpose=None,
        verified_by_student=True
    )

    submission = Submission(
        schema_version=1,
        submission_id="sub-001",
        student_id="student-001",
        assignment_id="assignment-01",
        submitted_at=datetime.fromisoformat(
            "2026-09-01T10:01:00+03:00"
        ),
        text="Учебное решение с пояснением алгоритма.",
        code="print('Hello')",
        template_id="template-01",
        ai_declaration=declaration,
        content_hash="abc123"
    )

    assert submission.submission_id == "sub-001"
    assert submission.student_id == "student-001"
    assert submission.assignment_id == "assignment-01"
    assert submission.schema_version == 1
    assert submission.ai_declaration.used is False

def test_submission_timezone():
    timestamp = datetime.fromisoformat(
        "2026-09-01T10:01:00+03:00"
    )

    assert timestamp.tzinfo is not None
    assert timestamp.utcoffset() is not None

def test_submission_is_immutable():
    submission = Submission(
        schema_version=1,
        submission_id="sub-001",
        student_id="student-001",
        assignment_id="assignment-01",
        submitted_at=datetime.fromisoformat(
            "2026-09-01T10:01:00+03:00"
        ),
        text="Test",
        code="print(1)",
        template_id="template-01",
        ai_declaration=AIDeclaration(
            used=False,
            tool=None,
            purpose=None,
            verified_by_student=True
        ),
        content_hash="abc123"
    )

    with pytest.raises(FrozenInstanceError):
        submission.student_id = "student-002"

def test_ai_declaration_is_immutable():
    declaration = AIDeclaration(
        used=False,
        tool=None,
        purpose=None,
        verified_by_student=True
    )

    with pytest.raises(FrozenInstanceError):
        declaration.used = True            