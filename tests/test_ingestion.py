import hashlib
import json

from dra.core.orchestrator import run_ingestion


def test_ingestion_creates_artifacts(tmp_path) -> None:
    source = tmp_path / "source.txt"
    source.write_text("Line one \r\nLine two\t \nLine three\r\n", encoding="utf-8")

    run_id = run_ingestion(profile="generic", input_path=str(source), runs_dir=tmp_path)

    run_dir = tmp_path / run_id
    input_path = run_dir / "input.txt"
    metadata_path = run_dir / "metadata.json"
    audit_path = run_dir / "audit.jsonl"

    assert input_path.exists()
    assert metadata_path.exists()
    assert audit_path.exists()

    canonical = input_path.read_text(encoding="utf-8")
    assert "\r" not in canonical
    assert canonical.endswith("\n")
    for line in canonical.split("\n")[:-1]:
        assert line == line.rstrip()

    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    assert metadata["run_id"] == run_id
    assert metadata["profile"] == "generic"
    assert metadata["source_path"] == str(source)
    assert metadata["content_chars"] == len(canonical)
    assert metadata["content_lines"] == len(canonical.splitlines())

    expected_sha = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    assert metadata["content_sha256"] == expected_sha

    audit_lines = audit_path.read_text(encoding="utf-8").splitlines()
    assert len(audit_lines) == 3
    events = [json.loads(line)["event"] for line in audit_lines]
    assert events == ["RUN_CREATED", "INPUT_INGESTED", "METADATA_WRITTEN"]
