# app/graph/builder.py

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from app.graph.state import AgentState

from app.graph.nodes import (
    intent_extraction_node,
    validation_node,
    tool_node,
    extraction_node,
    answer_node,
    error_node
)


def should_continue(state: AgentState):

    if state.get("error"):
        return "error"

    return "continue"


builder = StateGraph(AgentState)

builder.add_node(
    "intent_extraction",
    intent_extraction_node
)

builder.add_node(
    "validation",
    validation_node
)

builder.add_node(
    "tool_call",
    tool_node
)

builder.add_node(
    "data_extraction",
    extraction_node
)

builder.add_node(
    "answer_generation",
    answer_node
)

builder.add_node(
    "error_handler",
    error_node
)


builder.set_entry_point("intent_extraction")

builder.add_edge(
    "intent_extraction",
    "validation"
)

builder.add_conditional_edges(
    "validation",
    should_continue,
    {
        "continue": "tool_call",
        "error": "error_handler"
    }
)

builder.add_conditional_edges(
    "tool_call",
    should_continue,
    {
        "continue": "data_extraction",
        "error": "error_handler"
    }
)

builder.add_edge(
    "data_extraction",
    "answer_generation"
)

builder.add_edge(
    "answer_generation",
    END
)

builder.add_edge(
    "error_handler",
    END
)

checkpointer = MemorySaver()
graph = builder.compile(checkpointer=checkpointer)
