from typing import TypedDict, Optional, Annotated
import operator
from models.review import Finding, ReviewSummary
from models.github import PRMetadata, DiffChunk

class ReviewState(TypedDict):
    pr_url: str
    review_id: str
    pr_metadata: Optional[PRMetadata]
    diff_chunks: list[DiffChunk]
    bug_findings: Annotated[list[Finding], operator.add]
    security_findings: Annotated[list[Finding], operator.add]
    style_findings: Annotated[list[Finding], operator.add]
    all_findings: list[Finding]
    summary: Optional[ReviewSummary]
    github_comment_url: Optional[str]
    error: Optional[str]
