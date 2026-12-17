import psycopg


def init_db(database_url: str, embedding_dim: int) -> None:
    dim = int(embedding_dim)  # only a number can get into the SQL
    with psycopg.connect(database_url, connect_timeout=3) as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        conn.execute(
            f"""
            CREATE TABLE IF NOT EXISTS chunks (
                id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                doc_name TEXT NOT NULL,
                text TEXT NOT NULL,
                embedding vector({dim}) NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS chunks_embedding_idx
            ON chunks USING hnsw (embedding vector_cosine_ops)
            """
        )
