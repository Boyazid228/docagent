import logging
from contextlib import asynccontextmanager
from typing import Annotated
import time

import numpy as np
import psycopg
from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse
from pgvector.psycopg import register_vector
from pydantic import BaseModel

from app.config import Settings, get_settings
from app.db import init_db
from app.embeddings import embed

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    init_db(settings.database_url, settings.embedding_dim)
    yield


app = FastAPI(lifespan=lifespan)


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
def add_chunk(chunk: ChunkIn, settings: Annotated[Settings, Depends(get_settings)]):
    [vector] = embed([chunk.text])  # embed takes a list and returns a list
    with psycopg.connect(settings.database_url) as conn:
        register_vector(conn)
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
        settings: Annotated[Settings, Depends(get_settings)],
        k: int = 3,
    ):

    t0 = time.perf_counter()

    [vector] = embed([q])

    t1 = time.perf_counter()

    qvec = np.array(vector)

    with psycopg.connect(settings.database_url) as conn:
        t_conn = time.perf_counter()
        register_vector(conn)
        rows = conn.execute(
            """
            SELECT id, doc_name, text, 1 - (embedding <=> %s) AS score
            FROM chunks
            ORDER BY embedding <=> %s
            LIMIT %s
            """,
            (qvec, qvec, k)
        ).fetchall()
        results = [
            {"id": row[0], "doc_name": row[1], "text": row[2], "score": round(float(row[3]), 4)}
            for row in rows
        ]

    t2 = time.perf_counter()

    print(f"embed={(t1-t0)*1000:.1f}ms db={(t2-t1)*1000:.1f}ms connect={(t_conn-t1)*1000:.1f}ms")
    return {"results": results}