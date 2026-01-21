from datetime import datetime, timezone

from dra.agents.base import BaseAgent
from dra.core.models import ContextPack, ContextSource
from dra.core.state import ReviewState


class ContextBuilderAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(name="ContextBuilderAgent")

    def run(self, state: ReviewState) -> ReviewState:
        started_at = self._log_started(state)

        profile = state.profile or {}
        required_clauses = profile.get("required_clauses", {}) or {}
        applicable_rules: list[str] = []
        if isinstance(required_clauses, dict):
            for section, items in required_clauses.items():
                for item in items or []:
                    applicable_rules.append(f"{section}: {item}")

        sources = [
            ContextSource(
                source_id=f"PROFILE:{state.profile_name}.yaml",
                title=f"Profile {state.profile_name}",
                excerpt=profile.get("description", "") or "",
                priority=1,
                tags=[],
            )
        ]

        context_pack = ContextPack(
            run_id=state.run_id,
            profile=state.profile_name,
            created_at=datetime.now(timezone.utc).isoformat(),
            assumptions=["Deterministic stub mode (no LLM)"],
            applicable_rules=applicable_rules,
            sources=sources,
        )
        state.context_pack = ContextPack.model_validate(context_pack.model_dump())

        self._log_finished(state, started_at, {"source_count": len(sources)})
        return state
