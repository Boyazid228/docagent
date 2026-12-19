def split_text(text: str, chunk_size: int = 500, overlap: int = 100) -> list[str]:
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")
    text = text.strip()
    if text == "":
        return []

    start = 0
    max_len = len(text)
    chunks = []

    while start < max_len:
        chunks.append(text[start : start + chunk_size])

        if start + chunk_size >= max_len:
            break

        start = start + chunk_size - overlap

    return chunks
