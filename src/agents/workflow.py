from langgraph.graph import StateGraph, END

from .state import AgentState
from .planner import planner_node
from .navigator import navigator_node
from .observer import observer_node
from .analyst import analyst_node


def route_after_observation(state: AgentState) -> str:
    """Route based on observation results."""
    critical = [
        a for a in state.get("anomalies", []) if a.severity in ("critical", "high")
    ]

    if len(critical) > 5:
        return "analyze"

    if state.get("step_failed"):
        if state["retry_count"] < state["max_retries"]:
            return "retry"
        return "analyze"

    if state["current_step_index"] < len(state.get("plan", [])):
        return "continue"

    return "analyze"


async def reflect_node(state: AgentState) -> AgentState:
    """Reflection node for retry logic."""
    return {
        **state,
        "retry_count": state["retry_count"] + 1,
        "step_failed": False,
    }


async def advance_step_node(state: AgentState) -> AgentState:
    """Advance to next step after successful execution."""
    return {
        **state,
        "current_step_index": state["current_step_index"] + 1,
        "retry_count": 0,
    }


async def finalize_node(state: AgentState) -> AgentState:
    """Finalize workflow execution."""
    plan = state.get("plan", [])
    completed = len([s for s in plan if s.status.value == "completed"])

    if completed == len(plan):
        status = "success"
    elif completed > 0:
        status = "partial"
    else:
        status = "failed"

    return {
        **state,
        "final_status": status,
    }


def build_workflow(
    planner_node_func=planner_node,
    navigator_node_func=navigator_node,
    observer_node_func=observer_node,
    analyst_node_func=analyst_node,
) -> StateGraph:
    """Build the multi-agent workflow graph."""
    workflow = StateGraph(AgentState)

    workflow.add_node("plan", planner_node_func)
    workflow.add_node("navigate", navigator_node_func)
    workflow.add_node("observe", observer_node_func)
    workflow.add_node("analyze", analyst_node_func)
    workflow.add_node("reflect", reflect_node)
    workflow.add_node("advance", advance_step_node)
    workflow.add_node("finalize", finalize_node)

    workflow.set_entry_point("plan")

    workflow.add_edge("plan", "navigate")
    workflow.add_edge("navigate", "observe")

    workflow.add_conditional_edges(
        "observe",
        route_after_observation,
        {
            "continue": "advance",
            "retry": "reflect",
            "analyze": "analyze",
        },
    )

    workflow.add_edge("advance", "navigate")
    workflow.add_edge("reflect", "navigate")
    workflow.add_edge("analyze", "finalize")
    workflow.add_edge("finalize", END)

    return workflow.compile()
