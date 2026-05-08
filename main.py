
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from sse_starlette.sse import EventSourceResponse

from langchain_core.messages import HumanMessage
from app.graph.builder import graph

app = FastAPI()
from fastapi.middleware.cors import CORSMiddleware
BASE_DIR = Path(__file__).resolve().parent
INDEX_FILE = BASE_DIR / "index.html"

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
async def stream_chat(query: str):
    async def event_generator():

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

        try:
            async for event in graph.astream_events(state, version="v2"):
                if event.get("event") == "on_chat_model_stream":
                    metadata = event.get("metadata", {})
                    if metadata.get("langgraph_node") != "answer_generation":
                        continue
                    token = _chunk_to_text(event.get("data", {}).get("chunk"))
                    if token:
                        yield {
                            "event": "token",
                            "data": token
                        }
        except Exception as exc:
            yield {
                "event": "app_error",
                "data": str(exc)
            }

        yield {
            "event": "end",
            "data": "done"
        }

    return EventSourceResponse(event_generator())
