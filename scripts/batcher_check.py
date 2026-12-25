import time
from concurrent.futures import ThreadPoolExecutor
from app.batcher import EmbeddingBatcher

sizes = []


def fake(texts):
    sizes.append(len(texts))
    time.sleep(0.05)
    return [[len(t)] for t in texts]


b = EmbeddingBatcher(fake)
b.start()
with ThreadPoolExecutor(20) as ex:
    results = list(ex.map(b.embed_one, [f"q{i}" for i in range(200)]))
print("batch sizes:", sizes[:10], "calls:", len(sizes))
print("check:", results[0] == [2], results[150] == [4])
b.stop()
