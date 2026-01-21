from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dra.core.logging import AuditEvent, log_event
from dra.core.state import ReviewState


@dataclass
class BaseAgent:
    name: str

    def _audit_path(self, state: ReviewState) -> Path:
        return Path(state.runs_dir) / state.run_id / "audit.jsonl"

    def _log_started(self, state: ReviewState) -> str:
        started_at = datetime.now(timezone.utc).isoformat()
        log_event(
            self._audit_path(state),
            AuditEvent(
                ts=started_at,
                run_id=state.run_id,
                event="AGENT_STARTED",
                data={"agent": self.name, "started_at": started_at},
            ),
        )
        return started_at

    def _log_finished(self, state: ReviewState, started_at: str, extra: dict[str, Any] | None = None) -> None:
        finished_at = datetime.now(timezone.utc).isoformat()
        data = {"agent": self.name, "started_at": started_at, "finished_at": finished_at}
        if extra:
            data.update(extra)
        log_event(
            self._audit_path(state),
            AuditEvent(
                ts=finished_at,
                run_id=state.run_id,
                event="AGENT_FINISHED",
                data=data,
            ),
        )

    def run(self, state: ReviewState) -> ReviewState:
        raise NotImplementedError
