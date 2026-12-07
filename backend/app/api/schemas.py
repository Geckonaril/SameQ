"""API yanıt şemaları (Pydantic)."""

from __future__ import annotations

from pydantic import BaseModel


class FileInfo(BaseModel):
    id: str
    name: str
    pages: int
    size: int
    question_count: int | None = None
    ocr_pages: int = 0


class OptionOut(BaseModel):
    label: str
    text: str


class QuestionOut(BaseModel):
    file_id: str
    number: int
    page_start: int
    page_end: int
    stem: str
    options: list[OptionOut]
    options_status: str
    warnings: list[str]
    context: str = ""


class Segment(BaseModel):
    text: str
    changed: bool


class OptionDiff(BaseModel):
    label_a: str
    label_b: str
    score: float
    a: list[Segment]
    b: list[Segment]


class MatchOut(BaseModel):
    id: str
    group_id: int
    level: str
    score: float
    stem_score: float
    options_score: float | None
    option_order_changed: bool
    numeric_mismatch: bool
    numbers_a: list[str]
    numbers_b: list[str]
    notes: list[str]
    question_a: QuestionOut
    question_b: QuestionOut
    diff: dict


class IssueOut(BaseModel):
    file_id: str
    page: int
    message: str
    text: str
    severity: str


class FilePairOut(BaseModel):
    file_a: str
    file_b: str
    match_count: int


class GroupOut(BaseModel):
    id: int
    max_score: float
    match_ids: list[str]
    questions: list[dict]


class ResultOut(BaseModel):
    matches: list[MatchOut]
    issues: list[IssueOut]
    file_pairs: list[FilePairOut]
    groups: list[GroupOut]
    thresholds: dict


class AnalysisOut(BaseModel):
    id: str
    status: str
    stage: str
    stage_label: str
    stage_detail: str = ""
    progress: float
    error: str | None
    files: list[FileInfo]
    result: ResultOut | None = None


class ErrorOut(BaseModel):
    detail: str
    errors: list[dict] = []
