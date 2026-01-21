import re
from datetime import datetime, timezone
from typing import Iterable, Optional, Tuple

from dra.agents.base import BaseAgent
from dra.core.models import ClauseReview, Finding, ReviewBundle
from dra.core.state import ReviewState


_RULES = [
    {"category": "Indemnity", "severity": "high", "keywords": ["indemn"]},
    {"category": "Liability", "severity": "high", "keywords": ["liabil"]},
    {"category": "Termination", "severity": "medium", "keywords": ["terminate"]},
    {"category": "Jurisdiction", "severity": "medium", "keywords": ["governing law", "jurisdiction"]},
    {"category": "Confidentiality", "severity": "low", "keywords": ["confidential"]},
    {"category": "DataPrivacy", "severity": "high", "keywords": ["privacy", "personal data"]},
    {"category": "IP", "severity": "medium", "keywords": ["intellectual property", "ip"]},
]


def _find_keyword(text_lower: str, keywords: Iterable[str]) -> Optional[Tuple[str, int, int]]:
    for keyword in keywords:
        if keyword == "ip":
            match = re.search(r"\bip\b", text_lower)
            if match:
                return keyword, match.start(), match.end()
            continue
        index = text_lower.find(keyword)
        if index != -1:
            return keyword, index, index + len(keyword)
    return None


def _excerpt(text: str, start: int, end: int, limit: int = 160) -> str:
    window = limit // 2
    left = max(0, start - window)
    right = min(len(text), end + window)
    snippet = text[left:right].strip()
    if len(snippet) > limit:
        snippet = snippet[:limit].rstrip()
    return snippet


class ReviewerAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(name="ReviewerAgent")

    def run(self, state: ReviewState) -> ReviewState:
        started_at = self._log_started(state)

        clause_reviews: list[ClauseReview] = []
        total_findings = 0
        high_found = False

        for segment in state.segments:
            findings: list[Finding] = []
            if segment.kind in {"clause", "paragraph"}:
                text_lower = segment.text.lower()
                for rule in _RULES:
                    match = _find_keyword(text_lower, rule["keywords"])
                    if not match:
                        continue
                    keyword, start, end = match
                    evidence = _excerpt(segment.text, start, end)
                    index = len(findings) + 1
                    finding = Finding(
                        finding_id=f"F-{segment.segment_id}-{index:02d}",
                        segment_id=segment.segment_id,
                        category=rule["category"],
                        severity=rule["severity"],
                        confidence=0.75,
                        issue=f"Potential {rule['category']} issue detected.",
                        evidence=evidence,
                        clarification_question="",
                    )
                    findings.append(finding)
                    if rule["severity"] == "high":
                        high_found = True

            clause_reviews.append(ClauseReview(segment_id=segment.segment_id, findings=findings))
            total_findings += len(findings)

        global_open_questions: list[str] = []
        if high_found:
            global_open_questions = [
                "Are there any missing high-risk clauses that should be included?",
                "Are the high-risk terms acceptable as written for this transaction?",
                "Do any high-risk terms require additional approvals or negotiation?",
            ]

        review = ReviewBundle(
            run_id=state.run_id,
            created_at=datetime.now(timezone.utc).isoformat(),
            clause_reviews=clause_reviews,
            global_open_questions=global_open_questions,
        )
        state.review = ReviewBundle.model_validate(review.model_dump())

        self._log_finished(state, started_at, {"finding_count": total_findings})
        return state
