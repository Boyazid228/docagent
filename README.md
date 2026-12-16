# DocAgent

Q&A over internal company documents. An employee asks a question in Korean or English,
DocAgent finds the relevant parts of the company's regulations and manuals
(PDF, DOCX, HWPX) and answers with citations to the source document.

> 🚧 Work in progress. Done so far: API skeleton, Postgres + pgvector, embedding model selection.

## Tech stack

- **API:** FastAPI
- **Database:** PostgreSQL + pgvector (HNSW index, cosine distance)
- **Embeddings:** BAAI/bge-m3 (local, multilingual)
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
pytest -q
```

