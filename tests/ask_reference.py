NOT_FOUND = "문서에서 답을 찾을 수 없습니다."


class AskIn(BaseModel):
    question: str


@app.post("/ask")
def ask(
    body: AskIn,
    pool: Annotated[ConnectionPool, Depends(get_pool)],
    batcher: Annotated[EmbeddingBatcher, Depends(get_batcher)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    qvec = np.array(batcher.embed_one(body.question))
    chunks = search_chunks(pool, qvec, 5)
    chunks = [c for c in chunks if c["score"] >= settings.min_score]
    if not chunks:
        return {"answer": NOT_FOUND, "sources": []}
    answer = generate(SYSTEM_PROMPT, build_prompt(body.question, chunks))
    sources = [
        {"n": i, "doc_name": c["doc_name"], "page": c["page"], "score": c["score"]}
        for i, c in enumerate(chunks, start=1)
    ]
    return {"answer": answer, "sources": sources}
