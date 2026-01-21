import json
from pathlib import Path
from typing import Any, Union


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def write_text(path: Path, text: str) -> None:
    ensure_dir(path.parent)
    path.write_text(text, encoding="utf-8")


def write_json(path: Path, obj: Any) -> None:
    ensure_dir(path.parent)
    payload = json.dumps(obj, indent=2, ensure_ascii=False)
    path.write_text(payload, encoding="utf-8")


def append_jsonl(path: Path, obj: Any) -> None:
    ensure_dir(path.parent)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(obj, ensure_ascii=False))
        handle.write("\n")


def create_run_dir(base_dir: Union[str, Path], run_id: str) -> Path:
    base_path = Path(base_dir)
    run_path = base_path / run_id
    ensure_dir(run_path)
    return run_path
