import hashlib
import uuid
from datetime import datetime, timezone
from pathlib import Path

from dra.core.logging import AuditEvent, log_event
from dra.core.models import DocumentMetadata, SegmentIndex
from dra.core.storage import create_run_dir, write_json, write_text
from dra.ingestion.loader import canonicalize_text, load_text_file
from dra.segmentation.segmenter import assign_stable_ids, segment_text


def run_ingestion(profile: str, input_path: str, runs_dir: str = "runs") -> str:
    run_id = str(uuid.uuid4())
    run_dir = create_run_dir(runs_dir, run_id)
    audit_path = run_dir / "audit.jsonl"
    input_src = Path(input_path)

    log_event(
        audit_path,
        AuditEvent(
            ts=datetime.now(timezone.utc).isoformat(),
            run_id=run_id,
            event="RUN_CREATED",
            data={"run_dir": str(run_dir)},
        ),
    )

    text = load_text_file(input_src)
    canonical = canonicalize_text(text)
    input_dest = run_dir / "input.txt"
    write_text(input_dest, canonical)

    content_bytes = canonical.encode("utf-8")
    content_sha256 = hashlib.sha256(content_bytes).hexdigest()

    log_event(
        audit_path,
        AuditEvent(
            ts=datetime.now(timezone.utc).isoformat(),
            run_id=run_id,
            event="INPUT_INGESTED",
            data={
                "source_path": str(input_src),
                "output_path": str(input_dest),
                "content_bytes": len(content_bytes),
            },
        ),
    )

    metadata = DocumentMetadata(
        run_id=run_id,
        profile=profile,
        source_path=str(input_src),
        ingested_at=datetime.now(timezone.utc).isoformat(),
        content_sha256=content_sha256,
        content_chars=len(canonical),
        content_lines=len(canonical.splitlines()),
    )
    metadata_path = run_dir / "metadata.json"
    write_json(metadata_path, metadata.model_dump())

    log_event(
        audit_path,
        AuditEvent(
            ts=datetime.now(timezone.utc).isoformat(),
            run_id=run_id,
            event="METADATA_WRITTEN",
            data={"metadata_path": str(metadata_path)},
        ),
    )

    return run_id


def run_segmentation(run_id: str, runs_dir: str = "runs") -> None:
    run_dir = Path(runs_dir) / run_id
    input_path = run_dir / "input.txt"
    audit_path = run_dir / "audit.jsonl"
    segments_path = run_dir / "segments.json"

    text = load_text_file(input_path)
    canonical = canonicalize_text(text)
    drafts = segment_text(canonical)
    segments = assign_stable_ids(drafts)

    segment_index = SegmentIndex(
        run_id=run_id,
        created_at=datetime.now(timezone.utc).isoformat(),
        segment_count=len(segments),
        segments=segments,
    )
    write_json(segments_path, segment_index.model_dump())

    log_event(
        audit_path,
        AuditEvent(
            ts=datetime.now(timezone.utc).isoformat(),
            run_id=run_id,
            event="SEGMENTS_WRITTEN",
            data={"segment_count": len(segments), "path": str(segments_path)},
        ),
    )
