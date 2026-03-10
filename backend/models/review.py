from __future__ import annotations
from pydantic import BaseModel
from typing import Literal, Optional, Any, Tuple, List

class Finding(BaseModel):
    category: Literal["bug", "security", "style"]
    severity: Literal["critical", "high", "medium", "low", "info"]
    file_path: str
    line_range: Optional[Tuple[int, int]] = None
    title: str
    description: str
    suggestion: str
    code_snippet: Optional[str] = None

class ReviewSummary(BaseModel):
    overall_score: int  # 1-10
    total_findings: int
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    info_count: int
    summary_text: str
    recommendation: Literal["approve", "request_changes", "comment"]

class ReviewResult(BaseModel):
    review_id: str
    pr_url: str
    pr_metadata: Optional[Any] = None
    findings: List[Finding] = []
    summary: Optional[ReviewSummary] = None
    github_comment_url: Optional[str] = None
    status: Literal["pending", "running", "complete", "error"] = "pending"
    error: Optional[str] = None

class ReviewRequest(BaseModel):
    pr_url: str
