import re

HEADER_RE = re.compile(r"(?m)^법제처\s+\d+\s+국가법령정보센터.*$")
ARTICLE_RE = re.compile(r"(?m)^(?=제\d+조(?:의\d+)?\()")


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


def clean_page(text: str) -> str:
    return HEADER_RE.sub("", text).strip()


def split_by_articles(text: str, max_size: int = 1000) -> list[str]:

    if len(ARTICLE_RE.findall(text)) < 3:
        return split_text(text)

    sp = ARTICLE_RE.split(text)

    sres = []

    for i in sp:
        chunk = i.strip()
        chunk_len = len(chunk)
        if chunk_len > max_size:
            sres.extend(split_text(chunk))
        elif chunk_len > 0:
            sres.append(chunk)

    return sres


def chunk_pages(pages: list[tuple[int | None, str]]) -> list[tuple[int | None, str]]:
    full = ""
    starts = []
    for page, text in pages:
        starts.append((len(full), page))
        full += clean_page(text) + "\n"

    if len(ARTICLE_RE.findall(full)) < 3:
        return [
            (page, chunk)
            for page, text in pages
            for chunk in split_text(clean_page(text))
        ]
    rows = []
    pos = 0
    for chunk in split_by_articles(full):
        idx = full.find(chunk, pos)  # где этот чанк лежит в full
        for offset, p in starts:
            if offset <= idx:
                page = p
        rows.append((page, chunk))
        pos = idx + 1
    return rows
