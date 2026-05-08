from langgraph.graph import StateGraph
from langgraph.graph.message import BaseMessage, add_messages
from typing import Annotated, List, Optional, TypedDict



class AgentState(TypedDict):
    user_query: str
    messages: Annotated[List[BaseMessage], add_messages]
    country: str
    fields: list[str]
    api_response: dict
    extracted_data: dict
    final_answer: str
    error: str