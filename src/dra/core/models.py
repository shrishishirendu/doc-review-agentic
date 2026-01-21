import json
from typing import Optional
from pydantic import BaseModel


class DocumentMetadata(BaseModel):
    run_id: str
    profile: str
    source_path: str
    ingested_at: str
    content_sha256: str
    content_chars: int
    content_lines: int

    def to_json(self) -> str:
        return json.dumps(self.model_dump(), indent=2, ensure_ascii=False)


class Segment(BaseModel):
    segment_id: str
    kind: str
    title: Optional[str]
    text: str
    start_line: int
    end_line: int
    tokens_hint: int
    anchors: dict


class SegmentIndex(BaseModel):
    run_id: str
    created_at: str
    segment_count: int
    segments: list[Segment]


class ContextSource(BaseModel):
    source_id: str
    title: str
    excerpt: str
    priority: int
    tags: list[str] = []


class ContextPack(BaseModel):
    run_id: str
    profile: str
    created_at: str
    assumptions: list[str]
    applicable_rules: list[str]
    sources: list[ContextSource]


class Finding(BaseModel):
    finding_id: str
    segment_id: str
    category: str
    severity: str
    confidence: float
    issue: str
    evidence: str
    clarification_question: str


class ClauseReview(BaseModel):
    segment_id: str
    findings: list[Finding]


class ReviewBundle(BaseModel):
    run_id: str
    created_at: str
    clause_reviews: list[ClauseReview]
    global_open_questions: list[str]


class RiskItem(BaseModel):
    category: str
    severity: str
    count: int
    top_segments: list[str]


class ExecutiveSummary(BaseModel):
    bullets: list[str]
    overall_risk: str


class FullReport(BaseModel):
    run_id: str
    profile: str
    created_at: str
    executive_summary: ExecutiveSummary
    risk_matrix: list[RiskItem]
    clause_reviews: list[ClauseReview]
    open_questions: list[str]
    traceability: dict
