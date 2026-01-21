from dra.ingestion.loader import canonicalize_text
from dra.segmentation.segmenter import assign_stable_ids, segment_text


def test_segmenter_deterministic_ids() -> None:
    sample = """TITLE
1. First clause
Continued line

APPENDIX:
Final paragraph line one.
Final paragraph line two.
"""
    canonical = canonicalize_text(sample)
    drafts_a = segment_text(canonical)
    drafts_b = segment_text(canonical)
    segments_a = assign_stable_ids(drafts_a)
    segments_b = assign_stable_ids(drafts_b)

    ids_a = [segment.segment_id for segment in segments_a]
    ids_b = [segment.segment_id for segment in segments_b]
    texts_a = [segment.text for segment in segments_a]
    texts_b = [segment.text for segment in segments_b]
    assert ids_a == ids_b
    assert texts_a == texts_b


def test_numbered_clause_detection() -> None:
    sample = """1. First
1.1 Second
(a) Third
b) Fourth
"""
    segments = assign_stable_ids(segment_text(canonicalize_text(sample)))
    anchors = [segment.anchors.get("numbering") for segment in segments]
    kinds = [segment.kind for segment in segments]
    assert kinds == ["clause", "clause", "clause", "clause"]
    assert anchors == ["1.", "1.1", "(a)", "b)"]


def test_line_ranges() -> None:
    sample = """TITLE

1. First clause
continues line

Paragraph one.
Paragraph two.

APPENDIX:
More info
"""
    segments = assign_stable_ids(segment_text(canonicalize_text(sample)))
    assert segments[0].start_line == 1
    assert segments[0].end_line == 1
    assert segments[1].start_line == 3
    assert segments[1].end_line == 4
    assert segments[2].start_line == 6
    assert segments[2].end_line == 7
    assert segments[3].start_line == 9
    assert segments[3].end_line == 9
    assert segments[4].start_line == 10
    assert segments[4].end_line == 10


def test_segment_text_canonicalization() -> None:
    sample = "HEADING  \r\nLine with space   \r\n\r\n1. Clause line  \r\ncontinued   \r\n"
    segments = assign_stable_ids(segment_text(sample))
    for segment in segments:
        assert segment.text.endswith("\n")
        assert "\r" not in segment.text
        for line in segment.text.split("\n")[:-1]:
            assert line == line.rstrip()
