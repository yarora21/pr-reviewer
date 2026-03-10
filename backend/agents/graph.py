from langgraph.graph import StateGraph, START, END
from langgraph.types import Send

from agents.state import ReviewState
from agents.nodes import (
    fetch_pr_node,
    chunk_diff_node,
    bugs_agent_node,
    security_agent_node,
    style_agent_node,
    synthesize_node,
    post_comment_node,
)


def route_to_agents(state: ReviewState):
    if state.get("error"):
        return END
    return [
        Send("bugs_agent", state),
        Send("security_agent", state),
        Send("style_agent", state),
    ]


def build_graph():
    builder = StateGraph(ReviewState)

    builder.add_node("fetch_pr", fetch_pr_node)
    builder.add_node("chunk_diff", chunk_diff_node)
    builder.add_node("bugs_agent", bugs_agent_node)
    builder.add_node("security_agent", security_agent_node)
    builder.add_node("style_agent", style_agent_node)
    builder.add_node("synthesize", synthesize_node)
    builder.add_node("post_comment", post_comment_node)

    builder.add_edge(START, "fetch_pr")
    builder.add_edge("fetch_pr", "chunk_diff")
    builder.add_conditional_edges("chunk_diff", route_to_agents)
    builder.add_edge(["bugs_agent", "security_agent", "style_agent"], "synthesize")
    builder.add_edge("synthesize", "post_comment")
    builder.add_edge("post_comment", END)

    return builder.compile()


# Compiled graph instance
review_graph = build_graph()
