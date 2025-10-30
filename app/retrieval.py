from typing import List, Dict
from .db import list_tables, table_schema, table_exists

def build_schema_context(conn) -> str:
    """Create a compact, readable schema summary for prompts."""
    tables = list_tables(conn)
    lines = ["Database Schema (public):", ""]
    lines.append('NOTE: Column names may be case-sensitive; use exact names.')
    lines.append("")
    for t in tables:
        cols = table_schema(conn, t)
        lines.append(f"Table: {t}")
        lines.append("Columns:")
        for c in cols:
            lines.append(f'  - "{c["column_name"]}" ({c["data_type"]}) nullable={c["is_nullable"]}')
        lines.append("")
    return "\n".join(lines) if tables else "No tables found."

def fetch_context_rows(conn, user_query: str, limit: int = 5) -> List[Dict]:
    """
    Try to fetch relevant text rows via full-text search if a 'documents' table exists
    with title/content columns. Otherwise returns [] (chat still works without it).
    """
    if not user_query or not user_query.strip():
        return []
    if not table_exists(conn, "documents"):
        return []

    sql = """
      SELECT id, title, content,
             ts_rank_cd(
               to_tsvector('english', coalesce(title,'') || ' ' || coalesce(content,'')),
               plainto_tsquery('english', %s)
             ) as rank
      FROM documents
      WHERE to_tsvector('english', coalesce(title,'') || ' ' || coalesce(content,'')) @@ plainto_tsquery('english', %s)
      ORDER BY rank DESC
      LIMIT %s;
    """
    with conn.cursor() as cur:
        cur.execute(sql, (user_query, user_query, limit))
        return cur.fetchall()
