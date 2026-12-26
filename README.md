# DocAgent

Q&A over internal company documents. An employee asks a question in Korean or English,
DocAgent finds the relevant parts of the company's regulations and manuals
(PDF, DOCX) and answers with citations to the source document.

> 🚧 Work in progress. Done: upload (PDF/DOCX), article-aware chunking, vector search,
> `/ask` with citations (local LLM), load testing, retrieval eval. Next: answer eval, reranker.

## Tech stack

- **API:** FastAPI
- **Database:** PostgreSQL + pgvector (HNSW index, cosine distance)
- **Embeddings:** BAAI/bge-m3 (local, multilingual)
- **LLM:** EXAONE 3.5 2.4B via Ollama (local)
- **Infrastructure:** Docker Compose

## Why bge-m3

Most documents are in Korean, so the embedding model must understand Korean well.
I compared three multilingual models on two sentences with the same meaning
(questions about vacation days) and one unrelated sentence (lunch menu).
The metric is the **gap**: how much more similar the related pair is than the unrelated one.

| Model | Dim | Related pair | Unrelated | Gap |
|---|---|---|---|---|
| **BAAI/bge-m3** | 1024 | 0.74 | 0.44 | **0.30** |
| intfloat/multilingual-e5-base | 768 | 0.91 | 0.81 | 0.10 |
| paraphrase-multilingual-MiniLM-L12-v2 | 384 | 0.45 | 0.38 | 0.07 |

bge-m3 separates meaning 3–4× better, so I chose it despite its larger size (~2.3 GB).
Absolute scores are not comparable across models (e5 rates even unrelated text at 0.81),
which is why the gap is used. A larger evaluation set is planned.

Script: [`scripts/embedding_comparison.py`](scripts/embedding_comparison.py)

![Embedding model comparison](docs/images/embedding_comparison.png)


## How it works

1. **Upload** — `POST /documents` accepts PDF/DOCX, extracts text per page
   (pypdf, python-docx), strips the law.go.kr (법제처) page header and splits
   legal-style documents by article (`제N조`); other documents fall back to
   500-char chunks with 100-char overlap. Embeddings (bge-m3) are stored in
   PostgreSQL + pgvector.
2. **Retrieve** — `POST /ask` embeds the question (dynamic batching), takes the
   top-5 chunks by cosine similarity and drops those below `min_score`.
3. **Answer** — if nothing relevant is found, returns
   "문서에서 답을 찾을 수 없습니다." without calling the LLM. Otherwise a local
   LLM (EXAONE 3.5 2.4B via Ollama, runs on a 4 GB GPU) answers **only** from
   the numbered sources and cites them as `[1]`, `[2]`.

Example:
> **Q:** 연차휴가는 며칠이에요?
> **A:** 연차휴가는 15일입니다 [1].  — sources: `sample.pdf, p.1`

Without RAG the same model answered from general knowledge
("최대 20일에서 25일까지"), with no source.

> EXAONE 3.5 is licensed for non-commercial use only.


## Performance

Load test of `GET /search` with [k6](https://k6.io): 20 virtual users, 30 s,
1 uvicorn worker, bge-m3 on CPU (12 cores), mean of 3 runs.

| Step | RPS | p95 latency |
|---|---|---|
| Baseline | 11.0 | 1.95 s |
| + psycopg connection pool | 11.6 | 1.89 s |
| + dynamic batching of query embeddings | **31.3** | **0.83 s** |

**Finding the bottleneck.** Per-stage timing showed that ~95% of request time
was spent computing the query embedding: 20 threads called the model at the
same time and competed for CPU cores (85 ms alone → ~1.6 s under load).
The connection pool removed DB overhead (163 ms → 27 ms) but barely changed RPS.

**Fix.** A background worker collects queries for up to 10 ms (max 32) and
embeds them in one model call. Under load, 2,859 requests were served with
213 model calls (avg batch 13.4).

Reproduce: `docker run --rm -i --network host grafana/k6 run - < loadtest/search.js`

## Retrieval quality

Evaluated on 40 Korean questions over the Labor Standards Act
(근로기준법, 32 pages): 36 answerable (direct, colloquial, paraphrase) and
4 with no answer in the document. Metric: **hit@5**, i.e. whether the correct
page is among the top 5 search results (`eval/run_eval.py`).

| Chunking | hit@5 |
|---|---|
| Fixed 500 chars, overlap 100 | 92% (33/36) |
| By article (`제N조`) + page-header cleanup | 100% (36/36) |

Fixed-size chunks cut articles in half and mixed them with neighbours: e.g.
제50조 (40-hour week) sat at the end of a chunk full of unrelated wage rules,
so the search missed it. Korean internal regulations (취업규칙, 인사규정) use the
same `제N조(제목)` structure, so splitting by article generalizes beyond this
document. Documents without articles fall back to per-page fixed-size chunking.

**Limitations.** The test set is small and written for this one document, so
100% does not mean retrieval is perfect. Similarity scores of answerable and
unanswerable questions overlap (0.48–0.76 vs 0.41–0.61), so a single
`min_score` threshold cannot reliably detect "no answer". A reranker is the
next step.


## Answer quality

`eval/run_answer_eval.py` sends every question to `/ask` and checks the answer
for the expected fact (equivalent formats accepted, e.g. "70%" = "100분의 70");
no-answer questions must return the exact refusal phrase. Mean of 3 runs, because
answers vary slightly between runs even at temperature 0.

| System prompt (EXAONE 3.5 2.4B) | Accuracy |
|---|---|
| Base rules (sources only, cite, refuse) | **90%** (90 / 90 / 90) |
| + 3 rules (exact numbers, general rule first, user's situation) | 87% (85 / 88 / 88) |
| + only "apply the user's situation" rule | 89% (88 / 90 / 90) |

Extra rules fixed one question (minors' working hours) but broke refusals:
the 2.4B model started refusing in its own words or inventing answers.
Kept the base prompt. Remaining errors are reasoning errors with the correct
article already in context (retrieval is at 100%), so generation is now the
bottleneck.

| Model (base prompt) | Accuracy | Latency (warm, avg) |
|---|---|---|
| EXAONE 3.5 2.4B (100% GPU) | ~89% | ~2.5 s |
| EXAONE 3.5 7.8B (5.5 GB, 51% CPU / 49% GPU on a 4 GB GPU) | 82% | ~7 s |

7.8B hallucinated less and refused correctly in meaning, but not with the exact
refusal phrase, and mixed up adult/minor working-hour limits. Kept 2.4B as the
default for latency. Relying on the LLM to output an exact refusal string is
fragile; detecting "no answer" in code (reranker score) is the next step.


## Run locally

```bash
cp .env.example .env
docker compose up --build
curl http://localhost:8000/health   # {"status": "ok", "db": "ok"}
```

API docs: http://localhost:8000/docs

## Tests

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
docker compose up -d db
pytest -q
```
