import hashlib
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from dra.agents.auditor import AuditAgent
from dra.agents.context_builder import ContextBuilderAgent
from dra.agents.critic import CriticAgent
from dra.agents.reviewer import ReviewerAgent
from dra.agents.synthesizer import SynthesizerAgent
from dra.core.logging import AuditEvent, log_event
from dra.core.models import DocumentMetadata, SegmentIndex
from dra.core.profile import load_profile
from dra.core.state import ReviewState
from dra.core.storage import create_run_dir, write_json, write_text
from dra.ingestion.loader import canonicalize_text, load_text_file
from dra.outputs.renderer import render_report_markdown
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


def run_review_pipeline(run_id: str, profile_name: str, runs_dir: str = "runs") -> None:
    run_dir = Path(runs_dir) / run_id
    audit_path = run_dir / "audit.jsonl"
    metadata_path = run_dir / "metadata.json"
    segments_path = run_dir / "segments.json"

    metadata_payload = json.loads(metadata_path.read_text(encoding="utf-8"))
    metadata = DocumentMetadata.model_validate(metadata_payload)

    segments_payload = json.loads(segments_path.read_text(encoding="utf-8"))
    segment_index = SegmentIndex.model_validate(segments_payload)

    profile = load_profile(profile_name)
    state = ReviewState(
        run_id=run_id,
        profile_name=profile_name,
        runs_dir=str(runs_dir),
        metadata=metadata,
        segments=segment_index.segments,
        profile=profile,
    )

    agents = [
        ContextBuilderAgent(),
        ReviewerAgent(),
        CriticAgent(),
        SynthesizerAgent(),
        AuditAgent(),
    ]
    for agent in agents:
        state = agent.run(state)

    if state.context_pack is None or state.review is None or state.report is None:
        raise ValueError("Pipeline incomplete; missing outputs.")

    write_json(run_dir / "context_pack.json", state.context_pack.model_dump())
    write_json(run_dir / "review.json", state.review.model_dump())
    write_json(run_dir / "report.json", state.report.model_dump())
    report_md = render_report_markdown(state.report)
    write_text(run_dir / "report.md", report_md)

    log_event(
        audit_path,
        AuditEvent(
            ts=datetime.now(timezone.utc).isoformat(),
            run_id=run_id,
            event="PIPELINE_FINISHED",
            data={"report_path": str(run_dir / "report.json")},
        ),
    )
