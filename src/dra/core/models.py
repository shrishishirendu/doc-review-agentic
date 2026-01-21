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
