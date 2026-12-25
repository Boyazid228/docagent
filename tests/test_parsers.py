from pathlib import Path

from app.parsers import parse_docx, parse_pdf

FIXTURES = Path("tests/fixtures")


def test_parse_pdf_returns_pages():
    pages = parse_pdf((FIXTURES / "sample.pdf").read_bytes())
    assert [p for p, _ in pages] == [1, 2]
    assert "연차휴가" in pages[0][1]


def test_parse_docx_joins_paragraphs():
    pages = parse_docx((FIXTURES / "sample.docx").read_bytes())
    assert len(pages) == 1
    assert pages[0][0] is None
    assert "제2조" in pages[0][1]
    assert "\n\n" not in pages[0][1]
