import os, psycopg, httpx
from psycopg.rows import dict_row
from pgvector.psycopg import register_vector

EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIM", "384"))
TEI_URL = os.getenv("EMBEDDING_URL", "http://tei:80")

def _conn():
    return psycopg.connect(
        host=os.getenv("PGHOST","postgres"),
        port=os.getenv("PGPORT","5432"),
        dbname=os.getenv("PGDATABASE","agentdb"),
        user=os.getenv("PGUSER","agent"),
        password=os.getenv("PGPASSWORD","agentpwd"),
        row_factory=dict_row,
    )

def init():
    with _conn() as con:
        register_vector(con)
        with con.cursor() as cur:
            cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
            cur.execute(f"""
              CREATE TABLE IF NOT EXISTS documents (
                id SERIAL PRIMARY KEY,
                title   TEXT,
                snippet TEXT,
                embedding vector({EMBEDDING_DIM}),
                created_at TIMESTAMPTZ DEFAULT now()
              );
            """)
            cur.execute("""
              CREATE INDEX IF NOT EXISTS idx_documents_embedding
              ON documents USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);
            """)
            cur.execute("""
              DO $$
              BEGIN
                IF NOT EXISTS (
                  SELECT 1 FROM pg_indexes
                  WHERE schemaname = 'public' AND indexname = 'uniq_documents_title_snippet'
                ) THEN
                  CREATE UNIQUE INDEX uniq_documents_title_snippet ON documents (title, snippet);
                END IF;
              END$$;
            """)

def _embed(text: str):
    text = text[:8000]
    try:
        r = httpx.post(f"{TEI_URL}/embed", json={"inputs": text}, timeout=60)
        r.raise_for_status()
        data = r.json()
        if isinstance(data, list):
            return data[0]
        if isinstance(data, dict):
            if "data" in data and data["data"]:
                return data["data"][0].get("embedding")
            if "embeddings" in data and data["embeddings"]:
                return data["embeddings"][0]
    except Exception:
        return None
    return None

def insert_kb(title: str, snippet: str):
    init()
    emb = _embed(f"{title}\n{snippet}")
    with _conn() as con:
        register_vector(con)
        with con.cursor() as cur:
            cur.execute(
                """
                INSERT INTO documents (title, snippet, embedding)
                VALUES (%s, %s, %s)
                ON CONFLICT (title, snippet)
                DO UPDATE SET embedding = COALESCE(EXCLUDED.embedding, documents.embedding)
                """,
                (title, snippet, emb)
            )

def retrieve_knowledge(query: str, k: int = 3):
    init()
    q_emb = _embed(query)
    with _conn() as con:
        register_vector(con)
        with con.cursor() as cur:
            if q_emb:
                cur.execute(
                    "SELECT id, title, snippet FROM documents ORDER BY embedding <=> %s::vector LIMIT %s;",
                    (q_emb, k)
                )
            else:
                cur.execute(
                    "SELECT id, title, snippet FROM documents ORDER BY created_at DESC LIMIT %s;",
                    (k,)
                )
            return cur.fetchall()

def backfill_missing_embeddings(limit: int = 1000):
    init()
    updated = 0
    with _conn() as con:
        register_vector(con)
        with con.cursor() as cur:
            cur.execute("SELECT id, title, snippet FROM documents WHERE embedding IS NULL LIMIT %s;", (limit,))
            rows = cur.fetchall()
            for r in rows:
                emb = _embed(f"{r['title']}\n{r['snippet']}")
                if emb:
                    cur.execute("UPDATE documents SET embedding=%s WHERE id=%s;", (emb, r["id"]))
                    updated += 1
    return updated

