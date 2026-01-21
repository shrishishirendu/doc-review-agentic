from dra.core.models import FullReport


def render_report_markdown(report: FullReport) -> str:
    lines: list[str] = []
    lines.append(f"# Review Report: {report.run_id}")
    lines.append(f"Profile: {report.profile}")
    lines.append("")
    lines.append("## Executive Summary")
    for bullet in report.executive_summary.bullets:
        lines.append(f"- {bullet}")
    lines.append("")
    lines.append("## Risk Matrix")
    lines.append("| Category | Severity | Count | Top Segments |")
    lines.append("| --- | --- | --- | --- |")
    for item in report.risk_matrix:
        top_segments = ", ".join(item.top_segments)
        lines.append(f"| {item.category} | {item.severity} | {item.count} | {top_segments} |")
    lines.append("")
    lines.append("## Top Findings")
    findings = [
        finding
        for clause_review in report.clause_reviews
        for finding in clause_review.findings
    ]
    for finding in findings[:10]:
        lines.append(
            f"- {finding.finding_id} ({finding.category}, {finding.severity}) "
            f"in {finding.segment_id}: {finding.issue}"
        )
    if not findings:
        lines.append("- No findings generated.")
    lines.append("")
    lines.append("## Open Questions")
    if report.open_questions:
        for question in report.open_questions:
            lines.append(f"- {question}")
    else:
        lines.append("- None.")
    lines.append("")
    return "\n".join(lines)
