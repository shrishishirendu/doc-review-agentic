import json
from pathlib import Path

from dra.agents.base import BaseAgent
from dra.core.logging import AuditEvent, log_event
from dra.core.state import ReviewState


class AuditAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(name="AuditAgent")

    def run(self, state: ReviewState) -> ReviewState:
        started_at = self._log_started(state)

        if state.report is None or state.review is None:
            raise ValueError("Report missing before AuditAgent.")

        segment_ids = {segment.segment_id for segment in state.segments}
        findings = [
            finding
            for clause_review in state.review.clause_reviews
            for finding in clause_review.findings
        ]
        for finding in findings:
            if finding.segment_id not in segment_ids:
                raise ValueError(f"Finding references unknown segment_id {finding.segment_id}")

        audit_path = Path(state.runs_dir) / state.run_id / "audit.jsonl"
        lines = audit_path.read_text(encoding="utf-8").splitlines()
        events = [json.loads(line) for line in lines if line.strip()]

        required_agents = {
            "ContextBuilderAgent",
            "ReviewerAgent",
            "CriticAgent",
            "SynthesizerAgent",
            "AuditAgent",
        }
        seen_agents = {
            event.get("data", {}).get("agent")
            for event in events
            if event.get("event") in {"AGENT_STARTED", "AGENT_FINISHED"}
        }
        missing = required_agents - seen_agents
        if missing:
            raise ValueError(f"Missing audit events for agents: {sorted(missing)}")

        high_count = sum(1 for finding in findings if finding.severity == "high")
        log_event(
            audit_path,
            AuditEvent(
                ts=started_at,
                run_id=state.run_id,
                event="REPORT_READY",
                data={
                    "segment_count": len(state.segments),
                    "finding_count": len(findings),
                    "high_count": high_count,
                },
            ),
        )

        self._log_finished(state, started_at, {"finding_count": len(findings)})
        return state
