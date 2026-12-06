
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class AIDeclaration:
    used: bool
    tool: str | None
    purpose: str | None
    verified_by_student: bool


@dataclass(frozen=True)
class Submission:
    schema_version: int
    submission_id: str
    student_id: str
    assignment_id: str
    submitted_at: datetime
    text: str
    code: str
    template_id: str
    ai_declaration: AIDeclaration
    content_hash: str
