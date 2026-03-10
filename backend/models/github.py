from pydantic import BaseModel
from typing import Optional

class PRMetadata(BaseModel):
    pr_number: int
    title: str
    author: str
    repo: str
    base_branch: str
    head_branch: str
    description: Optional[str] = None
    diff: str = ""
    files_changed: list[str] = []
    additions: int = 0
    deletions: int = 0

class DiffChunk(BaseModel):
    file_path: str
    language: str
    content: str
    start_line: int = 0
    end_line: int = 0
    chunk_index: int = 0
