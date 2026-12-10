import copy
from dataclasses import replace

import pytest

from school_lab.analyzers import (
    AnalysisService,
    Analyzer,
    AnalyzerRegistry,
    LengthAnalyzer,
    TemplateAnalyzer,
    nonempty_line_numbers,
    template_ranges,
    validate_report,
)
from school_lab.errors import AnalysisFailure
from school_lab.hashing import stable_hash, submission_hash
from school_lab.models import (
    AnalysisContext,
    AnalysisReport,
    Assignment,
    Evidence,
    Finding,
    Submission,
)
from school_lab.parsing import parse_submission
from school_lab.repositories import InMemorySubmissionRepository
from school_lab.services import SubmissionService

RAW = {
    "schema_version": 1,
    "submission_id": "sub-001",
    "student_id": "student-001",
    "assignment_id": "assignment-01",
    "submitted_at": "2026-09-01T10:01:00+03:00",
    "text": "Первая строка\n\nТретья строка\n",
    "code": "from typing import Iterable\n\ndef solve(items: Iterable[int]) -> int:\n    return sum(items)\n",
    "template_id": None,
    "ai_declaration": {"used": False, "tool": None, "purpose": None, "verified_by_student": True},
}

TEMPLATE = "from typing import Iterable\n\ndef solve(items: Iterable[int]) -> int:\n    return sum(items)\n"


def make_submission() -> Submission:
    return parse_submission(copy.deepcopy(RAW))


def make_context(template: str = TEMPLATE) -> AnalysisContext:
    return AnalysisContext(Assignment("assignment-01", template, ("Наличие функции solve",)))


def make_service() -> AnalysisService:
    repository = InMemorySubmissionRepository()
    SubmissionService(repository).accept(copy.deepcopy(RAW))
    registry = AnalyzerRegistry()
    registry.register("length", LengthAnalyzer)
    registry.register("template", TemplateAnalyzer)
    return AnalysisService(repository, registry)


class BrokenAnalyzer:
    analyzer_id = "broken"
    analyzer_version = "1.0"

    def analyze(self, submission: Submission, context: AnalysisContext) -> AnalysisReport:
        good = LengthAnalyzer().analyze(submission, context)
        return replace(good, submission_hash="incorrect")


def test_nonempty_line_numbers() -> None:
    assert nonempty_line_numbers("\n a \n\n b\n") == (2, 4)


def test_length_analyzer_reports_rubric_feedback_without_score() -> None:
    submission = make_submission()
    context = make_context()

    report = LengthAnalyzer().analyze(submission, context)

    validate_report(report, submission, context)
    finding = report.findings[0]
    assert report.analyzer_id == "length"
    assert report.analyzer_version == "1.0"
    assert finding.kind == "rubric_feedback"
    assert finding.score is None
    assert "text=2" in finding.explanation
    assert "code=3" in finding.explanation


def test_template_analyzer_finds_exact_ranges() -> None:
    submission = make_submission()
    context = make_context()

    report = TemplateAnalyzer().analyze(submission, context)

    validate_report(report, submission, context)
    finding = report.findings[0]
    assert report.analyzer_id == "template"
    assert finding.kind == "similarity"
    assert finding.score is None
    assert [(evidence.start_line, evidence.end_line) for evidence in finding.evidence] == [(1, 4)]
    assert "допустимое совпадение" in finding.explanation


def test_template_ranges_policies() -> None:
    assert template_ranges("a\nb\na\nb\n", "a\nb\n") == ((1, 2), (3, 4))
    assert template_ranges("a\n", " \n") == ()
    assert template_ranges("x\ny\n", "a\nb\n") == ()


def test_template_analyzer_rejects_other_assignment() -> None:
    submission = make_submission()
    context = AnalysisContext(Assignment("assignment-99", TEMPLATE, ()))

    with pytest.raises(AnalysisFailure):
        TemplateAnalyzer().analyze(submission, context)


def test_validate_report_rejects_out_of_range_evidence() -> None:
    submission = make_submission()
    context = make_context()
    report = LengthAnalyzer().analyze(submission, context)
    finding = report.findings[0]
    broken = AnalysisReport(
        report_id=report.report_id,
        submission_id=report.submission_id,
        submission_hash=report.submission_hash,
        analyzer_id=report.analyzer_id,
        analyzer_version=report.analyzer_version,
        config_hash=report.config_hash,
        findings=(
            Finding(
                kind=finding.kind,
                score=None,
                evidence=finding.evidence
                + (Evidence(submission.submission_id, "code", 1, 99),),
                explanation=finding.explanation,
            ),
        ),
        created_at=report.created_at,
        review_required=report.review_required,
    )

    with pytest.raises(AnalysisFailure):
        validate_report(broken, submission, context)


@pytest.mark.parametrize(
    "analyzer",
    [LengthAnalyzer(), TemplateAnalyzer()],
    ids=["length", "template"],
)
def test_analyzer_contract(analyzer: Analyzer) -> None:
    submission = make_submission()
    context = make_context()

    first = analyzer.analyze(submission, context)
    second = analyzer.analyze(submission, context)

    validate_report(first, submission, context)
    validate_report(second, submission, context)
    assert first.analyzer_id == analyzer.analyzer_id
    assert first.analyzer_version == analyzer.analyzer_version
    assert first.submission_id == submission.submission_id
    assert first.submission_hash == submission_hash(submission)
    assert first.config_hash == stable_hash(context.config_payload())
    assert first.findings == second.findings
    assert first.report_id != second.report_id
    assert all(finding.explanation.strip() for finding in first.findings)


def test_analyzers_are_structural_protocol_implementations() -> None:
    analyzers: list[Analyzer] = [LengthAnalyzer(), TemplateAnalyzer()]
    assert [analyzer.analyzer_id for analyzer in analyzers] == ["length", "template"]


def test_registry_creates_by_name() -> None:
    registry = AnalyzerRegistry()
    registry.register("length", LengthAnalyzer)
    registry.register("template", TemplateAnalyzer)

    assert registry.create("length").analyzer_id == "length"
    assert registry.create("template").analyzer_id == "template"


def test_registry_rejects_duplicate_empty_and_unknown() -> None:
    registry = AnalyzerRegistry()
    registry.register("length", LengthAnalyzer)

    for name in ("length", "  "):
        with pytest.raises(AnalysisFailure):
            registry.register(name, LengthAnalyzer)
    with pytest.raises(AnalysisFailure):
        registry.create("missing")


def test_registry_rejects_registration_name_mismatch() -> None:
    registry = AnalyzerRegistry()
    registry.register("wrong", LengthAnalyzer)

    with pytest.raises(AnalysisFailure):
        registry.create("wrong")


@pytest.mark.parametrize("name", ["length", "template"])
def test_analysis_service_selects_analyzer_by_name(name: str) -> None:
    service = make_service()

    report = service.run("sub-001", name, make_context())

    assert report.analyzer_id == name
    assert report.analyzer_version == "1.0"


def test_analysis_service_rejects_missing_submission_and_unknown_analyzer() -> None:
    service = make_service()

    with pytest.raises(AnalysisFailure):
        service.run("missing", "length", make_context())
    with pytest.raises(AnalysisFailure):
        service.run("sub-001", "missing", make_context())


def test_analysis_service_rejects_other_assignment() -> None:
    service = make_service()
    wrong = AnalysisContext(Assignment("assignment-99", TEMPLATE, ()))

    with pytest.raises(AnalysisFailure):
        service.run("sub-001", "length", wrong)


def test_analysis_service_validates_report_on_boundary() -> None:
    repository = InMemorySubmissionRepository()
    SubmissionService(repository).accept(copy.deepcopy(RAW))
    registry = AnalyzerRegistry()
    registry.register("broken", BrokenAnalyzer)
    service = AnalysisService(repository, registry)

    with pytest.raises(AnalysisFailure):
        service.run("sub-001", "broken", make_context())
