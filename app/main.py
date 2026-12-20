import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated
 
import numpy as np
import psycopg
from fastapi import Depends, FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from psycopg_pool import ConnectionPool
from pydantic import BaseModel
 
from app.batcher import EmbeddingBatcher
from app.chunking import split_text
from app.config import Settings, get_settings
from app.db import create_pool, init_db
from app.embeddings import embed
from app.parsers import parse_docx, parse_pdf
 
logger = logging.getLogger(__name__)
 
 
@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    init_db(settings.database_url, settings.embedding_dim)
    app.state.pool = create_pool(settings.database_url)
    app.state.batcher = EmbeddingBatcher(embed)
    app.state.batcher.start()
    yield
    app.state.batcher.stop()
    app.state.pool.close()
 
 
app = FastAPI(lifespan=lifespan)
 

def search_chunks(pool: ConnectionPool, qvec, k: int) -> list[dict]:
    with pool.connection() as conn:
        rows = conn.execute(
            """
            SELECT id, doc_name, page, text, 1 - (embedding <=> %s) AS score
            FROM chunks
            ORDER BY embedding <=> %s
            LIMIT %s
            """,
            (qvec, qvec, k),
        ).fetchall()
    return [
        {
            "id": row[0],
            "doc_name": row[1],
            "page": row[2],
            "text": row[3],
            "score": round(float(row[4]), 4),
        }
        for row in rows
    ]


def get_pool(request: Request) -> ConnectionPool:
    return request.app.state.pool
 
 
def get_batcher(request: Request) -> EmbeddingBatcher:
    return request.app.state.batcher
 
 
@app.get("/health")
def health(settings: Annotated[Settings, Depends(get_settings)]):
    try:
        with psycopg.connect(settings.database_url, connect_timeout=3) as conn:
            conn.execute("SELECT 1")
    except psycopg.Error:
        logger.exception("Database health check failed")
        return JSONResponse(
            status_code=503,
            content={"status": "error", "db": "error"},
        )
    return {"status": "ok", "db": "ok"}
 
 
class ChunkIn(BaseModel):
    doc_name: str
    text: str
 
 
@app.post("/chunks", status_code=201)
def add_chunk(chunk: ChunkIn, pool: Annotated[ConnectionPool, Depends(get_pool)]):
    [vector] = embed([chunk.text])  # embed takes a list and returns a list
    with pool.connection() as conn:
        row = conn.execute(
            """
            INSERT INTO chunks (doc_name, text, embedding)
            VALUES (%s, %s, %s)
            RETURNING id
            """,
            (chunk.doc_name, chunk.text, np.array(vector)),
        ).fetchone()
    return {"id": row[0]}
 
 
@app.get("/search")
def search(
    q: str,
    pool: Annotated[ConnectionPool, Depends(get_pool)],
    batcher: Annotated[EmbeddingBatcher, Depends(get_batcher)],
    k: int = 3,
):
    t0 = time.perf_counter()
    qvec = np.array(batcher.embed_one(q))
    t1 = time.perf_counter()
    results = search_chunks(pool, qvec, k)
    t2 = time.perf_counter()
    logger.info("search embed=%.1fms db=%.1fms", (t1 - t0) * 1000, (t2 - t1) * 1000)
    return {"results": results}
    
 
 
@app.post("/documents", status_code=201)
def upload_document(
    file: UploadFile, pool: Annotated[ConnectionPool, Depends(get_pool)]
):
    name = file.filename or "unnamed"
    data = file.file.read()
 
    ext = Path(name).suffix.lower()
    if ext == ".pdf":
        pages = parse_pdf(data)
    elif ext == ".docx":
        pages = parse_docx(data)
    else:
        raise HTTPException(status_code=415, detail="Only PDF and DOCX are supported")
 
    rows = []
    for page, text in pages:
        for chunk in split_text(text):
            rows.append((page, chunk))
 
    if not rows:
        raise HTTPException(status_code=422, detail="No text found in document")
 
    vectors = embed([chunk for _, chunk in rows])  # one model call for the whole document
 
    with pool.connection() as conn, conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO chunks (doc_name, page, text, embedding) VALUES (%s, %s, %s, %s)",
            [
                (name, page, chunk, np.array(vector))
                for (page, chunk), vector in zip(rows, vectors)
            ],
        )
    return {"doc_name": name, "chunks": len(rows)}
 