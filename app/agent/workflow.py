"""LangGraph Workflow Definition."""

from typing import Dict, Any, Literal

from langgraph.graph import StateGraph, END

from app.agent.nodes import (
    classify_intent,
    booking_handler,
    maintenance_handler,
    ordering_handler,
    unknown_handler,
    error_handler
)
from app.agent.state import AgentState


def route_by_intent(state: Dict[str, Any]) -> Literal["booking_handler", "maintenance_handler", "ordering_handler", "unknown_handler"]:
    """
    Route to appropriate handler based on intent.
    
    Args:
        state: Current agent state
        
    Returns:
        Next node name based on intent
    """
    agent_state = AgentState(**state)
    intent = agent_state.intent
    
    routing_map = {
        "booking": "booking_handler",
        "maintenance": "maintenance_handler",
        "ordering": "ordering_handler",
        "unknown": "unknown_handler"
    }
    
    return routing_map.get(intent, "unknown_handler")


def should_retry(state: Dict[str, Any]) -> Literal["error_handler", "end"]:
    """
    Determine if we should retry or end.
    
    Args:
        state: Current agent state
        
    Returns:
        "error_handler" if retry needed, "end" otherwise
    """
    agent_state = AgentState(**state)
    
    # Check if there's an error and we haven't exceeded max retries
    if agent_state.error and agent_state.retry_count < 3:
        return "error_handler"
    
    return "end"


def create_workflow() -> StateGraph:
    """
    Create and configure the LangGraph workflow.
    
    Returns:
        Configured StateGraph
    """
    # Create graph
    workflow = StateGraph(Dict[str, Any])
    
    # Add nodes
    workflow.add_node("classify_intent", classify_intent)
    workflow.add_node("booking_handler", booking_handler)
    workflow.add_node("maintenance_handler", maintenance_handler)
    workflow.add_node("ordering_handler", ordering_handler)
    workflow.add_node("unknown_handler", unknown_handler)
    workflow.add_node("error_handler", error_handler)
    
    # Set entry point
    workflow.set_entry_point("classify_intent")
    
    # Add conditional routing from classify_intent
    workflow.add_conditional_edges(
        "classify_intent",
        route_by_intent,
        {
            "booking_handler": "booking_handler",
            "maintenance_handler": "maintenance_handler",
            "ordering_handler": "ordering_handler",
            "unknown_handler": "unknown_handler"
        }
    )
    
    # Add conditional edges from handlers to error_handler or end
    for handler in ["booking_handler", "maintenance_handler", "ordering_handler", "unknown_handler"]:
        workflow.add_conditional_edges(
            handler,
            should_retry,
            {
                "error_handler": "error_handler",
                "end": END
            }
        )
    
    # Error handler goes to end
    workflow.add_edge("error_handler", END)
    
    return workflow.compile()


async def run_workflow(message: str) -> Dict[str, Any]:
    """
    Run the agent workflow with a tenant message.
    
    Args:
        message: Tenant message to process
        
    Returns:
        Final agent state
    """
    # Initialize state
    initial_state = {
        "message": message,
        "intent": "unknown",
        "current_node": "start",
        "output": None,
        "history": [],
        "retry_count": 0,
        "error": None,
        "metadata": {}
    }
    
    # Create and run workflow
    workflow = create_workflow()
    
    # Execute workflow - astream yields state after each node
    # We need to collect the final state
    final_state = initial_state
    async for state_update in workflow.astream(initial_state):
        # state_update is a dict: {node_name: partial_state_update}
        # LangGraph merges partial updates, so we accumulate the state
        for node_name, partial_state in state_update.items():
            if isinstance(partial_state, dict):
                # Merge partial state updates into final state
                final_state = {**final_state, **partial_state}
    
    return final_state

