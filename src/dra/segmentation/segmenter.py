import re
from dataclasses import dataclass
from typing import Optional

from dra.core.models import Segment


@dataclass
class SegmentDraft:
    kind: str
    title: Optional[str]
    text: str
    start_line: int
    end_line: int
    anchors: dict


_NUMBERING_PATTERNS = [
    re.compile(r"^(\d+(?:\.\d+)+)\s*"),
    re.compile(r"^(\d+\.)\s*"),
    re.compile(r"^(\([A-Za-z]\))\s*"),
    re.compile(r"^([A-Za-z]\))\s*"),
]


def _is_heading(line: str) -> bool:
    if not line:
        return False
    if len(line) > 80 or len(line) < 4:
        return False
    if line.endswith(":"):
        return True
    if line == line.upper() and any(char.isalpha() for char in line):
        return True
    return False


def _extract_numbering(line: str) -> Optional[str]:
    for pattern in _NUMBERING_PATTERNS:
        match = pattern.match(line)
        if match:
            return match.group(1)
    return None


def _finalize_segment(
    drafts: list[SegmentDraft],
    kind: Optional[str],
    title: Optional[str],
    lines: list[str],
    start_line: Optional[int],
    end_line: Optional[int],
    anchors: Optional[dict],
) -> None:
    if not kind or not lines or start_line is None or end_line is None:
        return
    text = "\n".join(lines)
    if not text.endswith("\n"):
        text += "\n"
    drafts.append(
        SegmentDraft(
            kind=kind,
            title=title,
            text=text,
            start_line=start_line,
            end_line=end_line,
            anchors=anchors or {},
        )
    )


def segment_text(text: str) -> list[SegmentDraft]:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")

    drafts: list[SegmentDraft] = []
    current_kind: Optional[str] = None
    current_title: Optional[str] = None
    current_lines: list[str] = []
    start_line: Optional[int] = None
    end_line: Optional[int] = None
    current_anchors: Optional[dict] = None

    for index, raw_line in enumerate(lines, start=1):
        line = raw_line.rstrip()
        if line == "":
            _finalize_segment(
                drafts, current_kind, current_title, current_lines, start_line, end_line, current_anchors
            )
            current_kind = None
            current_title = None
            current_lines = []
            start_line = None
            end_line = None
            current_anchors = None
            continue

        if _is_heading(line):
            _finalize_segment(
                drafts, current_kind, current_title, current_lines, start_line, end_line, current_anchors
            )
            drafts.append(
                SegmentDraft(
                    kind="heading",
                    title=line,
                    text=f"{line}\n",
                    start_line=index,
                    end_line=index,
                    anchors={"heading_level": 1},
                )
            )
            current_kind = None
            current_title = None
            current_lines = []
            start_line = None
            end_line = None
            current_anchors = None
            continue

        numbering = _extract_numbering(line)
        if numbering:
            _finalize_segment(
                drafts, current_kind, current_title, current_lines, start_line, end_line, current_anchors
            )
            current_kind = "clause"
            current_title = None
            current_lines = [line]
            start_line = index
            end_line = index
            current_anchors = {"numbering": numbering}
            continue

        if current_kind is None:
            current_kind = "paragraph"
            current_title = None
            current_lines = [line]
            start_line = index
            end_line = index
            current_anchors = {}
        else:
            current_lines.append(line)
            end_line = index

    _finalize_segment(
        drafts, current_kind, current_title, current_lines, start_line, end_line, current_anchors
    )

    return drafts


def assign_stable_ids(drafts: list[SegmentDraft]) -> list[Segment]:
    segments: list[Segment] = []
    for index, draft in enumerate(drafts, start=1):
        segment_id = f"CL-{index:05d}"
        segments.append(
            Segment(
                segment_id=segment_id,
                kind=draft.kind,
                title=draft.title,
                text=draft.text,
                start_line=draft.start_line,
                end_line=draft.end_line,
                tokens_hint=len(draft.text.split()),
                anchors=draft.anchors,
            )
        )
    return segments
