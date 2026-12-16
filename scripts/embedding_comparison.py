"""Compare multilingual embedding models on Korean sentences.

Goal: pick the model that best separates sentences with similar meaning
from unrelated ones, and use its dimension for the pgvector column.
"""

from sentence_transformers import SentenceTransformer

sentences = [
    "연차휴가는 며칠인가요?",  # 0: How many days of annual leave do I get?
    "휴가 일수가 궁금합니다",  # 1: I'd like to know the number of vacation days
    "오늘 점심 메뉴",  # 2: Today's lunch menu (unrelated)
]

models = [
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    "BAAI/bge-m3",
    "intfloat/multilingual-e5-base",
]

print(
    f"{'Model':<58} | {'Dim':<5} | {'Leave-Leave':<13} | {'Leave-Lunch':<11}"
    f" | {'Gap':<12}"
)
print("-" * 110)

best_model = None
best_gap = -1.0
best_dim = 0

for model_name in models:
    model = SentenceTransformer(model_name)

    # e5 models require a "query: " prefix on every input
    if "e5" in model_name.lower():
        inputs = [f"query: {s}" for s in sentences]
    else:
        inputs = sentences

    # Normalized vectors: the dot product equals cosine similarity
    embeddings = model.encode(inputs, normalize_embeddings=True)
    sim_matrix = embeddings @ embeddings.T

    # Similarity of the two vacation questions [0] and [1]
    sim_same = float(sim_matrix[0][1])
    # Average similarity of each vacation question with the lunch sentence [2]
    sim_diff = float((sim_matrix[0][2] + sim_matrix[1][2]) / 2)
    # A bigger gap means the model separates meaning better
    gap = sim_same - sim_diff
    dim = embeddings.shape[1]

    if gap > best_gap:
        best_gap = gap
        best_model = model_name
        best_dim = dim

    print(
        f"{model_name:<58} | {dim:<5} | {sim_same:<13.4f} | {sim_diff:<11.4f} |"
        f" {gap:<12.4f}"
    )

print("\n" + "=" * 110)
print(f"Best: {best_model} (gap = {best_gap:.4f})")
print(f"pgvector column: vector({best_dim})")
