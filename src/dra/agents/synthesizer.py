from datetime import datetime, timezone

from dra.agents.base import BaseAgent
from dra.core.models import ExecutiveSummary, FullReport, RiskItem
from dra.core.state import ReviewState


_SEVERITY_ORDER = {"high": 3, "medium": 2, "low": 1}


def _dedupe(items: list[str]) -> list[str]:
    seen = set()
    result: list[str] = []
    for item in items:
        if item and item not in seen:
            result.append(item)
            seen.add(item)
    return result


class SynthesizerAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(name="SynthesizerAgent")

    def run(self, state: ReviewState) -> ReviewState:
        started_at = self._log_started(state)

        if state.review is None or state.context_pack is None:
            raise ValueError("ReviewBundle or ContextPack missing before SynthesizerAgent.")

        findings = []
        for clause_review in state.review.clause_reviews:
            for finding in clause_review.findings:
                findings.append(finding)

        overall_risk = "low"
        if any(f.severity == "high" and f.confidence >= 0.6 for f in findings):
            overall_risk = "high"
        elif any(f.severity == "medium" for f in findings):
            overall_risk = "medium"

        sorted_findings = sorted(
            findings,
            key=lambda f: (-_SEVERITY_ORDER.get(f.severity, 0), f.segment_id, f.finding_id),
        )
        bullets = [
            f"{f.category} risk noted in {f.segment_id} (severity {f.severity})."
            for f in sorted_findings[:8]
        ]
        while len(bullets) < 3:
            bullets.append("No additional material risks detected beyond documented findings.")
        bullets = bullets[:8]

        risk_matrix_map: dict[str, dict[str, object]] = {}
        for finding in findings:
            entry = risk_matrix_map.setdefault(
                finding.category,
                {"count": 0, "severity": "low", "segments": []},
            )
            entry["count"] = entry["count"] + 1
            if _SEVERITY_ORDER.get(finding.severity, 0) > _SEVERITY_ORDER.get(entry["severity"], 0):
                entry["severity"] = finding.severity
            entry["segments"].append(finding.segment_id)

        risk_matrix: list[RiskItem] = []
        for category in sorted(risk_matrix_map.keys()):
            entry = risk_matrix_map[category]
            segments = _dedupe(entry["segments"])[:5]
            risk_matrix.append(
                RiskItem(
                    category=category,
                    severity=entry["severity"],
                    count=entry["count"],
                    top_segments=segments,
                )
            )

        traceability: dict[str, list[str]] = {}
        for finding in findings:
            traceability.setdefault(finding.category, [])
            if finding.segment_id not in traceability[finding.category]:
                traceability[finding.category].append(finding.segment_id)

        clarification_questions = _dedupe(
            [f.clarification_question for f in findings if f.clarification_question]
        )
        open_questions = _dedupe(state.review.global_open_questions + clarification_questions[:5])

        report = FullReport(
            run_id=state.run_id,
            profile=state.profile_name,
            created_at=datetime.now(timezone.utc).isoformat(),
            executive_summary=ExecutiveSummary(bullets=bullets, overall_risk=overall_risk),
            risk_matrix=risk_matrix,
            clause_reviews=state.review.clause_reviews,
            open_questions=open_questions,
            traceability=traceability,
        )
        state.report = FullReport.model_validate(report.model_dump())

        self._log_finished(state, started_at, {"finding_count": len(findings)})
        return state
