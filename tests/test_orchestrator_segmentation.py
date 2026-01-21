import json

from dra.core.models import SegmentIndex
from dra.core.orchestrator import run_ingestion, run_segmentation


def test_orchestrator_segmentation(tmp_path) -> None:
    source = tmp_path / "source.txt"
    source.write_text("TITLE\n\n1. Clause\nText\n", encoding="utf-8")

    run_id = run_ingestion(profile="generic", input_path=str(source), runs_dir=tmp_path)
    run_segmentation(run_id, runs_dir=tmp_path)

    run_dir = tmp_path / run_id
    segments_path = run_dir / "segments.json"
    audit_path = run_dir / "audit.jsonl"

    assert segments_path.exists()

    segment_payload = json.loads(segments_path.read_text(encoding="utf-8"))
    segment_index = SegmentIndex.model_validate(segment_payload)
    assert segment_index.segment_count == len(segment_index.segments)

    audit_lines = audit_path.read_text(encoding="utf-8").splitlines()
    assert audit_lines[-1]
    assert json.loads(audit_lines[-1])["event"] == "SEGMENTS_WRITTEN"
