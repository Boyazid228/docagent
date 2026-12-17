from functools import lru_cache

from sentence_transformers import SentenceTransformer

from app.config import get_settings


@lru_cache
def get_model() -> SentenceTransformer:
    model = SentenceTransformer(
        get_settings().embedding_model
    )

    return model

def embed(texts: list[str]) -> list[list[float]]:
    # TODO:
    # 1. get the model via get_model()
    # 2. encode texts with normalize_embeddings=True
    # 3. return a plain Python list (numpy array -> .tolist())
    ...