from dataclasses import dataclass
from typing import Optional

from dra.core.models import ContextPack, DocumentMetadata, FullReport, ReviewBundle, Segment


@dataclass
class ReviewState:
    run_id: str
    profile_name: str
    runs_dir: str
    metadata: DocumentMetadata
    segments: list[Segment]
    profile: dict
    context_pack: Optional[ContextPack] = None
    review: Optional[ReviewBundle] = None
    report: Optional[FullReport] = None
