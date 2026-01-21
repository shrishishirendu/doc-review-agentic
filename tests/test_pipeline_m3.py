import json

from dra.core.models import FullReport
from dra.core.orchestrator import run_ingestion, run_review_pipeline, run_segmentation


def _strip_report_fields(payload: dict) -> dict:
    payload = dict(payload)
    payload.pop("run_id", None)
    payload.pop("created_at", None)
    return payload


def test_pipeline_end_to_end(tmp_path) -> None:
    source = tmp_path / "source.txt"
    source.write_text(
        "TITLE\n\n1. Liability clause may apply.\nReasonable efforts required.\n\nConfidential info.\n",
        encoding="utf-8",
    )

    run_id = run_ingestion(profile="legal", input_path=str(source), runs_dir=tmp_path)
    run_segmentation(run_id, runs_dir=tmp_path)
    run_review_pipeline(run_id, profile_name="legal", runs_dir=tmp_path)

    run_dir = tmp_path / run_id
    for name in ["context_pack.json", "review.json", "report.json", "report.md"]:
        assert (run_dir / name).exists()

    report_payload = json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
    report = FullReport.model_validate(report_payload)

    segments_payload = json.loads((run_dir / "segments.json").read_text(encoding="utf-8"))
    segment_ids = {segment["segment_id"] for segment in segments_payload["segments"]}

    for clause_review in report.clause_reviews:
        for finding in clause_review.findings:
            assert finding.segment_id in segment_ids

    assert any(
        finding.confidence < 0.75
        for clause_review in report.clause_reviews
        for finding in clause_review.findings
    )


def test_pipeline_determinism(tmp_path) -> None:
    text = "TITLE\n\n1. Liability clause may apply.\nReasonable efforts required.\n"

    run_dir_a = tmp_path / "run_a"
    run_dir_b = tmp_path / "run_b"
    run_dir_a.mkdir()
    run_dir_b.mkdir()

    source_a = run_dir_a / "source.txt"
    source_b = run_dir_b / "source.txt"
    source_a.write_text(text, encoding="utf-8")
    source_b.write_text(text, encoding="utf-8")

    run_id_a = run_ingestion(profile="legal", input_path=str(source_a), runs_dir=run_dir_a)
    run_segmentation(run_id_a, runs_dir=run_dir_a)
    run_review_pipeline(run_id_a, profile_name="legal", runs_dir=run_dir_a)

    run_id_b = run_ingestion(profile="legal", input_path=str(source_b), runs_dir=run_dir_b)
    run_segmentation(run_id_b, runs_dir=run_dir_b)
    run_review_pipeline(run_id_b, profile_name="legal", runs_dir=run_dir_b)

    report_a = json.loads((run_dir_a / run_id_a / "report.json").read_text(encoding="utf-8"))
    report_b = json.loads((run_dir_b / run_id_b / "report.json").read_text(encoding="utf-8"))

    assert _strip_report_fields(report_a) == _strip_report_fields(report_b)
