import asyncio
import uuid
import json
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse

from models.review import ReviewRequest, ReviewResult
from models.events import EventType, TraceEvent
from services.event_bus import create_session, get_session, remove_session, EventBus
from agents.graph import review_graph

router = APIRouter()

# Store review results
_review_results: dict[str, ReviewResult] = {}


async def run_review(review_id: str, pr_url: str, bus: EventBus):
    """Background task that runs the LangGraph review pipeline."""
    try:
        initial_state = {
            "pr_url": pr_url,
            "review_id": review_id,
            "pr_metadata": None,
            "diff_chunks": [],
            "bug_findings": [],
            "security_findings": [],
            "style_findings": [],
            "all_findings": [],
            "summary": None,
            "github_comment_url": None,
            "error": None,
        }

        final_state = await review_graph.ainvoke(initial_state)

        # Store result
        _review_results[review_id] = ReviewResult(
            review_id=review_id,
            pr_url=pr_url,
            pr_metadata=final_state.get("pr_metadata"),
            findings=final_state.get("all_findings", []),
            summary=final_state.get("summary"),
            github_comment_url=final_state.get("github_comment_url"),
            status="complete" if not final_state.get("error") else "error",
            error=final_state.get("error"),
        )

    except Exception as e:
        await bus.emit(EventType.ERROR, f"Review failed: {str(e)}", agent="orchestrator")
        _review_results[review_id] = ReviewResult(
            review_id=review_id,
            pr_url=pr_url,
            status="error",
            error=str(e),
        )
    finally:
        await bus.close()


@router.post("/review")
async def start_review(request: ReviewRequest, background_tasks: BackgroundTasks):
    review_id = str(uuid.uuid4())
    bus = create_session(review_id)

    _review_results[review_id] = ReviewResult(
        review_id=review_id,
        pr_url=request.pr_url,
        status="running",
    )

    background_tasks.add_task(run_review, review_id, request.pr_url, bus)

    return {"review_id": review_id}


@router.get("/review/{review_id}/stream")
async def stream_review(review_id: str):
    bus = get_session(review_id)
    if not bus:
        # Check if review is already complete
        result = _review_results.get(review_id)
        if result:
            # Return a single event with results
            async def single_event():
                event = TraceEvent.create(
                    EventType.REVIEW_COMPLETE,
                    "Review already complete",
                    data=result.model_dump()
                )
                yield f"event: {event.event_type}\ndata: {event.model_dump_json()}\n\n"
            return StreamingResponse(single_event(), media_type="text/event-stream")
        raise HTTPException(status_code=404, detail="Review session not found")

    async def event_generator():
        try:
            async for event in bus.drain():
                yield f"event: {event.event_type}\ndata: {event.model_dump_json()}\n\n"
        finally:
            remove_session(review_id)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        }
    )


@router.get("/review/{review_id}")
async def get_review(review_id: str):
    result = _review_results.get(review_id)
    if not result:
        raise HTTPException(status_code=404, detail="Review not found")
    return result
