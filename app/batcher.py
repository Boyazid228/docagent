import queue
import threading
import time
from concurrent.futures import Future


class EmbeddingBatcher:
    def __init__(self, embed_fn, max_batch_size=32, max_wait_ms=10):
        self.embed_fn = embed_fn
        self.max_batch_size = max_batch_size
        self.max_wait = max_wait_ms / 1000
        self.queue = queue.Queue()
        self.thread = threading.Thread(target=self._worker, daemon=True)

    def start(self):
        self.thread.start()

    def stop(self):
        self.queue.put(None) 
        self.thread.join(timeout=5)

    def embed_one(self, text):
        future = Future()
        self.queue.put((text, future))
        return future.result(timeout=30)


    def _worker(self):
        while True:
            item = self.queue.get()
            if item is None:
                return
            batch = [item]

            deadline = time.perf_counter() + self.max_wait
            while len(batch) < self.max_batch_size:
                remaining = deadline - time.perf_counter()
                if remaining <= 0:
                    break
                try:
                    item = self.queue.get(timeout=remaining)
                except queue.Empty:
                    break
                if item is None:
                    self.queue.put(None)
                    break
                batch.append(item)

            texts = [text for text, _ in batch]
            try:
                vectors = self.embed_fn(texts)
                for (_, future), vector in zip(batch, vectors):
                    future.set_result(vector)
            except Exception as e:
                for _, future in batch:
                    future.set_exception(e)