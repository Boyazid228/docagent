from pathlib import Path

import psycopg

from tests.conftest import TEST_DB_URL


def test_upload_pdf_creates_chunks_with_pages(db_client):
    data = Path("tests/fixtures/sample.pdf").read_bytes()
    r = db_client.post(
        "/documents", files={"file": ("rules.pdf", data, "application/pdf")}
    )
    assert r.status_code == 201
    assert r.json() == {"doc_name": "rules.pdf", "chunks": 2}
    with psycopg.connect(TEST_DB_URL) as conn:
        pages = conn.execute("SELECT page FROM chunks ORDER BY page").fetchall()
    assert [p for (p,) in pages] == [1, 2]


def test_upload_unsupported_type_returns_415(db_client):
    r = db_client.post(
        "/documents", files={"file": ("notes.txt", b"hello", "text/plain")}
    )
    assert r.status_code == 415
