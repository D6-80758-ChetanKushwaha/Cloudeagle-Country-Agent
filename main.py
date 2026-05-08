
import json
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI
from fastapi.responses import FileResponse
from sse_starlette.sse import EventSourceResponse

from langchain_core.messages import HumanMessage
from app.graph.builder import graph

app = FastAPI()
from fastapi.middleware.cors import CORSMiddleware
BASE_DIR = Path(__file__).resolve().parent
INDEX_FILE = BASE_DIR / "index.html"
STAGE_MESSAGES = {
    "intent_extraction": "Understanding your request...",
    "validation": "Validating country and requested fields...",
    "tool_call": "Calling country data API...",
    "data_extraction": "Extracting required information...",
    "answer_generation": "Generating final response...",
    "error_handler": "Handling request issue...",
}

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def home():
    return FileResponse(INDEX_FILE)


@app.get("/health")
async def health():
    return {"status": "ok"}

def _chunk_to_text(chunk) -> str:
    content = getattr(chunk, "content", "")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                parts.append(item.get("text", ""))
        return "".join(parts)
    return ""


@app.get("/chat/stream")
async def stream_chat(query: str, session_id: str | None = None):
    async def event_generator():
        thread_id = (session_id or "").strip() or f"session-{uuid4().hex}"
        run_config = {"configurable": {"thread_id": thread_id}}

        yield {
            "event": "session",
            "data": thread_id
        }

        state = {
            "messages": [HumanMessage(content=query)],
            "user_query": query,
            "country": None,
            "fields": [],
            "api_response": None,
            "extracted_data": {},
            "final_answer": "",
            "error": None
        }
        started_nodes = set()
        emitted_error_answer = False

        try:
            async for event in graph.astream_events(
                state,
                config=run_config,
                version="v2"
            ):
                event_name = event.get("event")
                metadata = event.get("metadata", {})
                node_name = metadata.get("langgraph_node")

                if (
                    event_name == "on_chain_start"
                    and node_name in STAGE_MESSAGES
                    and node_name not in started_nodes
                ):
                    started_nodes.add(node_name)
                    yield {
                        "event": "status",
                        "data": json.dumps(
                            {
                                "stage": node_name,
                                "message": STAGE_MESSAGES[node_name],
                            }
                        ),
                    }

                if event.get("event") == "on_chat_model_stream":
                    if node_name != "answer_generation":
                        continue
                    token = _chunk_to_text(event.get("data", {}).get("chunk"))
                    if token:
                        yield {
                            "event": "token",
                            "data": token
                        }

                if event_name == "on_chain_end" and node_name == "error_handler":
                    output = event.get("data", {}).get("output", {})
                    if isinstance(output, dict):
                        final_answer = output.get("final_answer", "")
                        if final_answer:
                            emitted_error_answer = True
                            yield {
                                "event": "token",
                                "data": final_answer
                            }

                if event_name == "on_chain_end" and node_name == "data_extraction":
                    output = event.get("data", {}).get("output", {})
                    if isinstance(output, dict) and "extracted_data" in output:
                        yield {
                            "event": "extracted_json",
                            "data": json.dumps(output["extracted_data"]),
                        }
        except Exception as exc:
            yield {
                "event": "app_error",
                "data": str(exc)
            }

        if started_nodes and not emitted_error_answer:
            yield {
                "event": "status",
                "data": json.dumps(
                    {
                        "stage": "done",
                        "message": "Completed.",
                    }
                ),
            }

        yield {
            "event": "end",
            "data": "done"
        }

    return EventSourceResponse(event_generator())
