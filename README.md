# Cloudeagle Country Info Agent

A LangGraph-powered, streaming country information assistant with a lightweight web UI.

It extracts intent from natural language, fetches country data from `restcountries.com`, extracts requested fields, and streams both progress + final response to the frontend in real time.

## Highlights

- LangGraph orchestration with explicit nodes and conditional edges
- Streaming responses to frontend using SSE (`EventSourceResponse`)
- Live stage updates (`status` events) to keep users engaged
- Structured extracted-data preview in expandable UI cards
- Session-based multi-turn memory using LangGraph checkpoints (`thread_id`)
- Deploy-ready for Render (single service for frontend + backend)

## LangGraph Flow

Excalidraw flow (provided):
- https://excalidraw.com/#json=xSNjvZRvHg-YOX7gRfFg0,Z3SzeBJDKiH8W2DfG4jwOQ

Mermaid representation of the implemented graph:

```mermaid
flowchart TD
    A["intent_extraction"] --> B["validation"]
    B -->|"continue"| C["tool_call"]
    B -->|"error"| F["error_handler"]
    C -->|"continue"| D["data_extraction"]
    C -->|"error"| F
    D --> E["answer_generation"]
    E --> G["END"]
    F --> G
```

## Architecture

```mermaid
flowchart LR
    UI["index.html"] -->|"SSE: /chat/stream?query&session_id"| API["FastAPI main.py"]
    API --> LG["LangGraph"]
    LG --> IE["intent_extraction"]
    LG --> VL["validation"]
    LG --> TC["tool_call"]
    TC --> RC["REST Countries API"]
    LG --> DE["data_extraction"]
    LG --> AG["answer_generation"]
    API -->|"token/status/extracted_json"| UI
```

## Streaming Events Sent to Frontend

The backend streams custom SSE events:

- `session`: current conversation session/thread ID
- `status`: current LangGraph stage (validating, tool call, etc.)
- `extracted_json`: extracted structured fields preview
- `token`: streamed final answer chunks
- `app_error`: safe backend error message
- `end`: stream completion marker

## Multi-Turn Memory

Memory is enabled via LangGraph checkpointer:

- `MemorySaver` is attached at graph compile time
- Frontend persists `session_id` in `localStorage`
- Backend maps `session_id -> configurable.thread_id`

Current behavior:

- Follow-up queries like `and population?` work in the same session
- Memory is in-process (resets on server restart/redeploy)

For production persistence across restarts:

- Replace `MemorySaver` with a DB-backed checkpointer (for example Postgres/Redis-backed strategy)

## Project Structure

```text
.
├── app
│   ├── graph
│   │   ├── builder.py
│   │   ├── nodes.py
│   │   └── state.py
│   ├── services
│   │   └── parser.py
│   ├── prompts.py
│   └── tools.py
├── index.html
├── main.py
├── render.yaml
├── requirements.txt
└── pyproject.toml
```

## Local Setup

### 1) Prerequisites

- Python 3.12+
- OpenAI API key

### 2) Install dependencies

```bash
pip install -r requirements.txt
```

### 3) Configure environment

Create `.env` in project root:

```env
OPENAI_API_KEY=your_openai_api_key
```

### 4) Run server

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

### 5) Open app

- http://127.0.0.1:8000

Note:

- If you open `index.html` via `file://`, the page auto-redirects to `http://127.0.0.1:8000/`.

## API

### Health

```http
GET /health
```

Response:

```json
{"status":"ok"}
```

### Stream Chat

```http
GET /chat/stream?query=<text>&session_id=<id>
```

- `query` (required): user query
- `session_id` (optional): conversation ID for memory

## Render Deployment

This repo includes `render.yaml` for one-service deployment.

### Blueprint (recommended)

1. Render -> `New +` -> `Blueprint`
2. Select this GitHub repository
3. Add env var `OPENAI_API_KEY`
4. Deploy

### Manual settings

- Environment: `Python`
- Build command:

```bash
pip install -r requirements.txt
```

- Start command:

```bash
uvicorn main:app --host 0.0.0.0 --port $PORT
```

- Health check path: `/health`

## Example Multi-Turn Test

1. Ask: `capital of japan`
2. Ask follow-up: `and population?`
3. You should see:
   - stage progress updates
   - extracted data card
   - final streamed answer

## Tech Stack

- FastAPI
- LangGraph
- LangChain OpenAI
- SSE Starlette
- Vanilla HTML/CSS/JS frontend
- Requests (REST Countries integration)

## License

This project currently has no explicit OSS license file. Add one if you plan to distribute publicly.
