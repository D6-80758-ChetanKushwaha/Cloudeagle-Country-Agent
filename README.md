## Deploy On Render

This project serves both frontend (`index.html`) and backend (FastAPI) from one web service.

### Prerequisites

1. Push this repo to GitHub.
2. Ensure your OpenAI key is ready.

### Option 1: Blueprint Deploy (Recommended)

1. In Render, click `New +` -> `Blueprint`.
2. Select this repository.
3. Render will detect `render.yaml` and create one web service.
4. Add environment variable:
   - `OPENAI_API_KEY` = your key
5. Deploy.

### Option 2: Manual Web Service

Use these settings:

1. Environment: `Python`
2. Build Command:
```bash
pip install -r requirements.txt
```
3. Start Command:
```bash
uvicorn main:app --host 0.0.0.0 --port $PORT
```
4. Environment Variable:
   - `OPENAI_API_KEY` = your key
5. Health Check Path: `/health`

### Public URLs After Deploy

1. Frontend: `https://<your-service>.onrender.com/`
2. Streaming API:
   - `https://<your-service>.onrender.com/chat/stream?query=capital%20of%20japan`
