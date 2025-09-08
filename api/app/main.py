import os, time, uuid
import structlog
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import PlainTextResponse, JSONResponse
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from jose import jwt
from pydantic import BaseModel
from slowapi import Limiter
from slowapi.util import get_remote_address

from .rag import retrieve_knowledge, insert_kb, _embed

JWT_SECRET = os.getenv("JWT_SECRET","change-me")
log = structlog.get_logger()
limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="Agent API — TEI + pgvector")

REQS = Counter("api_requests_total", "total requests", ["path"])
LAT  = Histogram("api_latency_seconds", "latency", ["path"])

class Invoke(BaseModel):
    prompt: str
    client_id: str | None = None

class KBItem(BaseModel):
    title: str
    snippet: str

def _auth(req: Request):
    token = req.headers.get("Authorization","").replace("Bearer ","")
    if not token: raise HTTPException(401, "missing token")
    try:
        jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except Exception:
        raise HTTPException(401, "invalid token")

@app.exception_handler(Exception)
async def _json_errors(request: Request, exc: Exception):
    log.error("unhandled_error", err=str(exc))
    return JSONResponse(status_code=500, content={"error": str(exc)})

@app.middleware("http")
async def add_cid(request: Request, call_next):
    cid = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
    request.state.correlation_id = cid
    start = time.time()
    try:
        response = await call_next(request)
        return response
    finally:
        dur = time.time() - start
        log.info("req", path=str(request.url), cid=cid, dur_ms=int(dur*1000))

@app.get("/health", response_class=PlainTextResponse)
def health(): return "ok"

@app.get("/metrics")
def metrics(): return PlainTextResponse(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.get("/debug/embed")
def debug_embed(q: str, request: Request):
    _auth(request)
    e = _embed(q)
    return {"dim": len(e) if e else None, "sample": e[:8] if e else None}

@app.get("/kb/search")
def kb_search(q: str, request: Request):
    _auth(request)
    res = retrieve_knowledge(q)
    return {"results": [dict(r) for r in res]}

@app.post("/kb/ingest")
def kb_ingest(item: KBItem, request: Request):
    _auth(request)
    insert_kb(item.title, item.snippet)
    return {"status": "ok"}

@app.post("/agent/invoke")
def agent_invoke(req: Invoke, request: Request):
    _auth(request)
    REQS.labels("/agent/invoke").inc()
    t0 = time.time()
    ctx = retrieve_knowledge(req.prompt)
    context_block = "\n".join([f"- {c['title']}: {c['snippet']}" for c in ctx]) if ctx else "(aucun contexte)"
    answer = f"[stub] Contexte:\n{context_block}\n\nQuestion:\n{req.prompt}"
    LAT.labels("/agent/invoke").observe(time.time()-t0)
    return JSONResponse({"answer": answer, "context": ctx})
