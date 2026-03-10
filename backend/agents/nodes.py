import json
import asyncio
import re
from typing import Any, Optional
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from agents.state import ReviewState
from agents.prompts import BUGS_SYSTEM_PROMPT, SECURITY_SYSTEM_PROMPT, STYLE_SYSTEM_PROMPT, SYNTHESIZE_SYSTEM_PROMPT
from models.review import Finding, ReviewSummary
from models.events import EventType
from services.event_bus import get_session
from services import github_service
from core.chunker import chunk_diff
from core.config import get_settings


def get_llm() -> ChatAnthropic:
    settings = get_settings()
    return ChatAnthropic(
        model=settings.anthropic_model,
        api_key=settings.anthropic_api_key,
        max_tokens=4096,
    )


async def emit(review_id: str, event_type: EventType, message: str, agent: Optional[str] = None, data=None):
    bus = get_session(review_id)
    if bus:
        await bus.emit(event_type, message, agent=agent, data=data)


async def fetch_pr_node(state: ReviewState) -> dict:
    review_id = state["review_id"]
    pr_url = state["pr_url"]

    await emit(review_id, EventType.FETCHING_PR, f"Fetching PR from {pr_url}", agent="orchestrator")

    try:
        settings = get_settings()
        pr_metadata = await github_service.fetch_pr(pr_url, settings.github_token)

        await emit(
            review_id, EventType.PR_FETCHED,
            f"Fetched PR #{pr_metadata.pr_number}: {pr_metadata.title}",
            agent="orchestrator",
            data={"pr_number": pr_metadata.pr_number, "title": pr_metadata.title, "files": pr_metadata.files_changed}
        )

        return {"pr_metadata": pr_metadata}
    except Exception as e:
        await emit(review_id, EventType.ERROR, f"Failed to fetch PR: {str(e)}", agent="orchestrator")
        return {"error": str(e)}


async def chunk_diff_node(state: ReviewState) -> dict:
    review_id = state["review_id"]
    pr_metadata = state["pr_metadata"]

    if not pr_metadata:
        return {"diff_chunks": []}

    await emit(review_id, EventType.CHUNKING_DIFF, "Splitting diff into reviewable chunks", agent="orchestrator")

    chunks = chunk_diff(pr_metadata.diff)

    await emit(
        review_id, EventType.DIFF_CHUNKED,
        f"Split diff into {len(chunks)} chunks across {len(pr_metadata.files_changed)} files",
        agent="orchestrator",
        data={"chunk_count": len(chunks)}
    )

    return {"diff_chunks": chunks}


async def run_agent(state: ReviewState, agent_name: str, system_prompt: str, category: str) -> list[Finding]:
    review_id = state["review_id"]
    diff_chunks = state.get("diff_chunks", [])
    pr_metadata = state.get("pr_metadata")

    await emit(review_id, EventType.AGENT_STARTED, f"Starting {agent_name} analysis", agent=agent_name)

    if not diff_chunks and not (pr_metadata and pr_metadata.diff):
        await emit(review_id, EventType.AGENT_COMPLETE, f"{agent_name} found no content to analyze", agent=agent_name)
        return []

    # Build context from diff chunks
    if diff_chunks:
        diff_content = "\n\n".join([
            f"### File: {chunk.file_path}\n```{chunk.language}\n{chunk.content}\n```"
            for chunk in diff_chunks[:10]  # Limit to first 10 chunks
        ])
    else:
        diff_content = pr_metadata.diff[:8000] if pr_metadata else ""

    pr_context = ""
    if pr_metadata:
        pr_context = f"PR: {pr_metadata.title}\nAuthor: {pr_metadata.author}\nDescription: {pr_metadata.description or 'N/A'}\n\n"

    await emit(review_id, EventType.AGENT_THINKING, f"{agent_name} is analyzing {len(diff_chunks)} chunks...", agent=agent_name)

    llm = get_llm()
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"{pr_context}Please review the following code diff:\n\n{diff_content}")
    ]

    try:
        response = await llm.ainvoke(messages)
        content = response.content

        # Extract JSON from response
        content = content.strip()
        if content.startswith("```"):
            # Remove markdown code blocks
            content = re.sub(r'^```(?:json)?\n?', '', content)
            content = re.sub(r'\n?```$', '', content)

        findings_data = json.loads(content)
        findings = [Finding(**f) for f in findings_data]

        await emit(
            review_id, EventType.AGENT_COMPLETE,
            f"{agent_name} found {len(findings)} {category} issues",
            agent=agent_name,
            data={"count": len(findings), "findings": [f.model_dump() for f in findings]}
        )

        return findings
    except json.JSONDecodeError as e:
        await emit(review_id, EventType.AGENT_COMPLETE, f"{agent_name} completed (parse error: {str(e)})", agent=agent_name)
        return []
    except Exception as e:
        await emit(review_id, EventType.AGENT_COMPLETE, f"{agent_name} failed: {str(e)}", agent=agent_name)
        return []


async def bugs_agent_node(state: ReviewState) -> dict:
    findings = await run_agent(state, "bugs", BUGS_SYSTEM_PROMPT, "bug")
    return {"bug_findings": findings}


async def security_agent_node(state: ReviewState) -> dict:
    findings = await run_agent(state, "security", SECURITY_SYSTEM_PROMPT, "security")
    return {"security_findings": findings}


async def style_agent_node(state: ReviewState) -> dict:
    findings = await run_agent(state, "style", STYLE_SYSTEM_PROMPT, "style")
    return {"style_findings": findings}


async def synthesize_node(state: ReviewState) -> dict:
    review_id = state["review_id"]

    await emit(review_id, EventType.SYNTHESIZING, "Synthesizing all findings...", agent="orchestrator")

    bug_findings = state.get("bug_findings", [])
    security_findings = state.get("security_findings", [])
    style_findings = state.get("style_findings", [])

    all_findings = bug_findings + security_findings + style_findings

    # Count by severity
    severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}
    for f in all_findings:
        severity_counts[f.severity] = severity_counts.get(f.severity, 0) + 1

    # Generate summary with LLM
    findings_summary = "\n".join([
        f"- [{f.severity.upper()}] {f.category}: {f.title} in {f.file_path}"
        for f in all_findings
    ])

    llm = get_llm()
    messages = [
        SystemMessage(content=SYNTHESIZE_SYSTEM_PROMPT),
        HumanMessage(content=f"PR: {state.get('pr_metadata').title if state.get('pr_metadata') else 'Unknown'}\n\nFindings ({len(all_findings)} total):\n{findings_summary or 'No findings'}")
    ]

    try:
        response = await llm.ainvoke(messages)
        content = response.content.strip()
        if content.startswith("```"):
            content = re.sub(r'^```(?:json)?\n?', '', content)
            content = re.sub(r'\n?```$', '', content)

        summary_data = json.loads(content)
        summary = ReviewSummary(
            overall_score=summary_data.get("overall_score", 5),
            total_findings=len(all_findings),
            critical_count=severity_counts["critical"],
            high_count=severity_counts["high"],
            medium_count=severity_counts["medium"],
            low_count=severity_counts["low"],
            info_count=severity_counts["info"],
            summary_text=summary_data.get("summary_text", "Review complete."),
            recommendation=summary_data.get("recommendation", "comment")
        )
    except Exception:
        summary = ReviewSummary(
            overall_score=5,
            total_findings=len(all_findings),
            critical_count=severity_counts["critical"],
            high_count=severity_counts["high"],
            medium_count=severity_counts["medium"],
            low_count=severity_counts["low"],
            info_count=severity_counts["info"],
            summary_text=f"Review complete. Found {len(all_findings)} issues.",
            recommendation="comment"
        )

    return {"all_findings": all_findings, "summary": summary}


def format_comment(state: ReviewState) -> str:
    summary = state.get("summary")
    all_findings = state.get("all_findings", [])
    pr_metadata = state.get("pr_metadata")

    rec_emoji = {"approve": "✅", "request_changes": "🔴", "comment": "💬"}.get(
        summary.recommendation if summary else "comment", "💬"
    )

    lines = [
        f"# PR Review by AI Agent {rec_emoji}",
        "",
        f"**Overall Score:** {summary.overall_score if summary else 'N/A'}/10",
        f"**Recommendation:** {summary.recommendation.replace('_', ' ').title() if summary else 'Comment'}",
        "",
        f"> {summary.summary_text if summary else 'Review complete.'}",
        "",
        "## Summary",
        f"| Critical | High | Medium | Low | Info |",
        f"|----------|------|--------|-----|------|",
        f"| {summary.critical_count if summary else 0} | {summary.high_count if summary else 0} | {summary.medium_count if summary else 0} | {summary.low_count if summary else 0} | {summary.info_count if summary else 0} |",
        "",
    ]

    if all_findings:
        # Group by category
        for category in ["bug", "security", "style"]:
            cat_findings = [f for f in all_findings if f.category == category]
            if cat_findings:
                emoji = {"bug": "🐛", "security": "🔒", "style": "✨"}.get(category, "📝")
                lines.append(f"## {emoji} {category.title()} Issues ({len(cat_findings)})")
                lines.append("")
                for f in cat_findings:
                    sev_emoji = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🔵", "info": "⚪"}.get(f.severity, "⚪")
                    lines.append(f"### {sev_emoji} {f.title}")
                    lines.append(f"**File:** `{f.file_path}`" + (f" (lines {f.line_range[0]}-{f.line_range[1]})" if f.line_range else ""))
                    lines.append(f"**Severity:** {f.severity}")
                    lines.append("")
                    lines.append(f.description)
                    lines.append("")
                    lines.append(f"**Suggestion:** {f.suggestion}")
                    if f.code_snippet:
                        lines.append(f"\n```\n{f.code_snippet}\n```")
                    lines.append("")
    else:
        lines.append("No issues found! The code looks good.")

    lines.append("---")
    lines.append("*Generated by AI PR Reviewer*")

    return "\n".join(lines)


async def post_comment_node(state: ReviewState) -> dict:
    review_id = state["review_id"]
    pr_url = state["pr_url"]

    await emit(review_id, EventType.POSTING_COMMENT, "Posting review comment to GitHub...", agent="orchestrator")

    try:
        settings = get_settings()
        comment_body = format_comment(state)
        comment_url = await github_service.post_review_comment(pr_url, comment_body, settings.github_token)

        summary = state.get("summary")
        all_findings = state.get("all_findings", [])

        await emit(
            review_id, EventType.REVIEW_COMPLETE,
            "Review complete! Comment posted to GitHub.",
            agent="orchestrator",
            data={
                "comment_url": comment_url,
                "summary": summary.model_dump() if summary else None,
                "findings": [f.model_dump() for f in all_findings]
            }
        )

        return {"github_comment_url": comment_url}
    except Exception as e:
        await emit(review_id, EventType.ERROR, f"Failed to post comment: {str(e)}", agent="orchestrator")

        summary = state.get("summary")
        all_findings = state.get("all_findings", [])

        # Still emit REVIEW_COMPLETE with findings even if posting failed
        await emit(
            review_id, EventType.REVIEW_COMPLETE,
            f"Review complete (comment posting failed: {str(e)})",
            agent="orchestrator",
            data={
                "comment_url": None,
                "summary": summary.model_dump() if summary else None,
                "findings": [f.model_dump() for f in all_findings]
            }
        )

        return {"error": str(e)}
