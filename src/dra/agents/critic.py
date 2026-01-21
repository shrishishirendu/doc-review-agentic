import re
from typing import Iterable

from dra.agents.base import BaseAgent
from dra.core.models import ClauseReview, Finding
from dra.core.state import ReviewState


_CATEGORY_KEYWORDS = {
    "Indemnity": ["indemn"],
    "Liability": ["liabil"],
    "Termination": ["terminate"],
    "Jurisdiction": ["governing law", "jurisdiction"],
    "Confidentiality": ["confidential"],
    "DataPrivacy": ["privacy", "personal data"],
    "IP": ["intellectual property", "ip"],
}


def _evidence_has_keyword(evidence_lower: str, keywords: Iterable[str]) -> bool:
    for keyword in keywords:
        if keyword == "ip":
            if re.search(r"\bip\b", evidence_lower):
                return True
            continue
        if keyword in evidence_lower:
            return True
    return False


class CriticAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(name="CriticAgent")

    def run(self, state: ReviewState) -> ReviewState:
        started_at = self._log_started(state)

        if state.review is None:
            raise ValueError("ReviewBundle missing before CriticAgent.")

        segment_lookup = {segment.segment_id: segment for segment in state.segments}
        downgraded: list[str] = []

        updated_reviews: list[ClauseReview] = []
        for clause_review in state.review.clause_reviews:
            updated_findings: list[Finding] = []
            segment = segment_lookup.get(clause_review.segment_id)
            segment_text_lower = segment.text.lower() if segment else ""

            for finding in clause_review.findings:
                confidence = finding.confidence
                keywords = _CATEGORY_KEYWORDS.get(finding.category, [])
                evidence_lower = finding.evidence.lower()

                if not _evidence_has_keyword(evidence_lower, keywords):
                    confidence -= 0.25
                if "may" in segment_text_lower or "reasonable" in segment_text_lower:
                    confidence -= 0.10

                confidence = max(0.0, min(1.0, confidence))
                updated = finding.model_copy(update={"confidence": confidence})

                if confidence < finding.confidence:
                    downgraded.append(finding.finding_id)

                if finding.severity == "high" and confidence < 0.6:
                    if not updated.clarification_question:
                        updated = updated.model_copy(
                            update={
                                "clarification_question": "High-risk clause needs human review and clarification."
                            }
                        )

                updated_findings.append(updated)

            updated_reviews.append(
                ClauseReview(segment_id=clause_review.segment_id, findings=updated_findings)
            )

        state.review = state.review.model_copy(update={"clause_reviews": updated_reviews})

        self._log_finished(
            state,
            started_at,
            {"downgrade_count": len(downgraded), "finding_ids": downgraded},
        )
        return state
