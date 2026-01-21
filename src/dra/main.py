import argparse
from pathlib import Path

from dra.core.orchestrator import run_ingestion, run_review_pipeline, run_segmentation
from dra.core.profile import load_profile


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Document review ingestion CLI")
    parser.add_argument("--profile", default="generic")
    parser.add_argument("--input", required=True)
    parser.add_argument("--runs-dir", default="runs")
    parser.add_argument("--segment", action="store_true")
    parser.add_argument("--review", action="store_true")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    load_profile(args.profile)
    run_id = run_ingestion(args.profile, args.input, args.runs_dir)
    output_dir = Path(args.runs_dir) / run_id
    if args.review:
        run_segmentation(run_id, args.runs_dir)
        run_review_pipeline(run_id, args.profile, args.runs_dir)
        report_json = output_dir / "report.json"
        report_md = output_dir / "report.md"
        print(f"OK run_id={run_id} output={output_dir} report={report_json} markdown={report_md}")
    elif args.segment:
        run_segmentation(run_id, args.runs_dir)
        print(f"OK run_id={run_id} output={output_dir}")
    else:
        print(f"OK run_id={run_id} output={output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
