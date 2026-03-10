import httpx
import re
from typing import Optional
from models.github import PRMetadata

EXTENSION_LANGUAGE_MAP = {
    ".py": "python", ".js": "javascript", ".ts": "typescript",
    ".tsx": "tsx", ".jsx": "jsx", ".go": "go", ".rs": "rust",
    ".java": "java", ".kt": "kotlin", ".rb": "ruby", ".php": "php",
    ".cs": "csharp", ".cpp": "cpp", ".c": "c", ".h": "c",
    ".swift": "swift", ".sh": "bash", ".yaml": "yaml", ".yml": "yaml",
    ".json": "json", ".md": "markdown", ".html": "html", ".css": "css",
    ".sql": "sql", ".tf": "terraform"
}

def parse_pr_url(url: str) -> tuple[str, str, int]:
    """Returns (owner, repo, pr_number)"""
    pattern = r"github\.com/([^/]+)/([^/]+)/pull/(\d+)"
    match = re.search(pattern, url)
    if not match:
        raise ValueError(f"Invalid GitHub PR URL: {url}")
    return match.group(1), match.group(2), int(match.group(3))

async def fetch_pr(url: str, github_token: str) -> PRMetadata:
    owner, repo, pr_number = parse_pr_url(url)

    headers = {
        "Authorization": f"token {github_token}",
        "Accept": "application/vnd.github.v3+json",
    }

    async with httpx.AsyncClient() as client:
        # Fetch PR metadata
        pr_response = await client.get(
            f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}",
            headers=headers
        )
        pr_response.raise_for_status()
        pr_data = pr_response.json()

        # Fetch PR diff
        diff_headers = {**headers, "Accept": "application/vnd.github.v3.diff"}
        diff_response = await client.get(
            f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}",
            headers=diff_headers
        )
        diff_response.raise_for_status()
        diff_text = diff_response.text

        # Fetch changed files
        files_response = await client.get(
            f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/files",
            headers=headers
        )
        files_response.raise_for_status()
        files_data = files_response.json()

        return PRMetadata(
            pr_number=pr_number,
            title=pr_data["title"],
            author=pr_data["user"]["login"],
            repo=f"{owner}/{repo}",
            base_branch=pr_data["base"]["ref"],
            head_branch=pr_data["head"]["ref"],
            description=pr_data.get("body", ""),
            diff=diff_text,
            files_changed=[f["filename"] for f in files_data],
            additions=pr_data.get("additions", 0),
            deletions=pr_data.get("deletions", 0),
        )

async def post_review_comment(
    url: str,
    comment_body: str,
    github_token: str
) -> str:
    owner, repo, pr_number = parse_pr_url(url)

    headers = {
        "Authorization": f"token {github_token}",
        "Accept": "application/vnd.github.v3+json",
    }

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"https://api.github.com/repos/{owner}/{repo}/issues/{pr_number}/comments",
            headers=headers,
            json={"body": comment_body}
        )
        response.raise_for_status()
        return response.json()["html_url"]
