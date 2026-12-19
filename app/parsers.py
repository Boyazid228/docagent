import io

from docx import Document
from pypdf import PdfReader


def parse_pdf(data: bytes) -> list[tuple[int, str]]:
    reader = PdfReader(io.BytesIO(data))     
    pages = []
    for i, page in enumerate(reader.pages, start=1): 
        text = page.extract_text() or ""    
        if text.strip():                    
            pages.append((i, text))
    return pages


def parse_docx(data: bytes) -> list[tuple[int | None, str]]:
    doc = Document(io.BytesIO(data))
    texts = []
    for paragraph in doc.paragraphs:
        if paragraph.text.strip():
            texts.append(paragraph.text)
    text = "\n".join(texts)
    if not text:
        return []
    return [(None, text)]