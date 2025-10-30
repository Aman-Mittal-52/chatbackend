import os
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from .db import connect, list_tables, table_schema, safe_preview
from .models import HealthOut, TablesOut, SchemaOut, SchemaColumn, PreviewOut, ChatIn, ChatOut
from .retrieval import build_schema_context, fetch_context_rows
from .openai_client import build_prompt_with_context, chat_completion

load_dotenv()

app = FastAPI(title="AI Chat + Postgres Backend", version="1.0.0")

# CORS: allow local dev origins; restrict in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173", "http://127.0.0.1:5173",  # Vite
        "http://localhost:3000", "http://127.0.0.1:3000",  # CRA/Next
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/health", response_model=HealthOut)
def health():
    try:
        with connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1;")
                cur.fetchone()
        return HealthOut(ok=True, db=True)
    except Exception:
        return HealthOut(ok=True, db=False)

@app.get("/api/tables", response_model=TablesOut)
def api_tables():
    try:
        with connect() as conn:
            tables = list_tables(conn)
        return TablesOut(tables=tables)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"DB error: {e}")

@app.get("/api/schema/{table_name}", response_model=SchemaOut)
def api_schema(table_name: str):
    try:
        with connect() as conn:
            cols = table_schema(conn, table_name)
        return SchemaOut(table=table_name, columns=[SchemaColumn(**c) for c in cols])
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"DB error: {e}")

@app.get("/api/preview/{table_name}", response_model=PreviewOut)
def api_preview(table_name: str, limit: int = Query(5, ge=1, le=100)):
    try:
        with connect() as conn:
            rows = safe_preview(conn, table_name, limit=limit)
        return PreviewOut(table=table_name, rows=rows)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"DB error: {e}")

@app.post("/api/chat", response_model=ChatOut)
def api_chat(body: ChatIn):
    """
    Accepts chat history, retrieves schema + optional RAG rows, calls Azure OpenAI, returns the reply.
    """
    try:
        messages = body.messages or []
        with connect() as conn:
            schema_text = build_schema_context(conn)
            # use the last user message text for lightweight retrieval
            last_user = next((m for m in reversed(messages) if m.get("role") == "user"), None)
            user_query_text = last_user.get("content") if last_user else ""
            context_rows = fetch_context_rows(conn, user_query_text, limit=5)

        composed = build_prompt_with_context(messages, schema_text, context_rows)
        content = chat_completion(composed)
        return ChatOut(content=content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat error: {e}")
