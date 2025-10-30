import os
import psycopg
from psycopg.rows import dict_row

DATABASE_URL = os.getenv("DATABASE_URL")

def connect():
    # autocommit=True for simple read endpoints
    # Supabase poolers generally need SSL; your DSN includes sslmode=require
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, autocommit=True)

def list_tables(conn):
    with conn.cursor() as cur:
        cur.execute("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema='public'
            ORDER BY table_name;
        """)
        return [r["table_name"] for r in cur.fetchall()]

def table_schema(conn, table_name: str):
    with conn.cursor() as cur:
        cur.execute("""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_schema='public' AND table_name=%s
            ORDER BY ordinal_position;
        """, (table_name,))
        return cur.fetchall()

def safe_preview(conn, table_name: str, limit: int = 5):
    # prevent SQL injection in identifiers
    if not table_name.isidentifier():
        raise ValueError("Invalid table name.")
    sql = f'SELECT * FROM "{table_name}" LIMIT %s;'
    with conn.cursor() as cur:
        cur.execute(sql, (limit,))
        return cur.fetchall()

def table_exists(conn, table_name: str) -> bool:
    with conn.cursor() as cur:
        cur.execute("""
            SELECT EXISTS (
              SELECT 1 FROM information_schema.tables
              WHERE table_schema='public' AND table_name=%s
            ) AS present;
        """, (table_name,))
        return bool(cur.fetchone()["present"])
