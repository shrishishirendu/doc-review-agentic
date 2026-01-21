from pathlib import Path
from pydantic import BaseModel

from dra.core.storage import append_jsonl


class AuditEvent(BaseModel):
    ts: str
    run_id: str
    event: str
    data: dict


def log_event(audit_path: Path, event: AuditEvent) -> None:
    append_jsonl(audit_path, event.model_dump())
