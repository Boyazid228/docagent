import pytest

from app.chunking import clean_page, split_by_articles, split_text, chunk_pages


def test_empty_text_returns_no_chunks():
    assert split_text("   ") == []


def test_short_text_is_one_chunk():
    assert split_text("hi") == ["hi"]


def test_short_text_is_five_k_chunks():
    assert len(split_text("x" * 500)) == 1


def test_long_text_chunk_lengths():
    chunks = split_text("x" * 1200)
    assert [len(c) for c in chunks] == [500, 500, 400]


def test_long_text_chunk_overlap():
    text = "".join(str(i % 10) for i in range(1200))
    chunks = split_text(text)
    assert chunks[0][-100:] == chunks[1][:100]


def test_overlap_must_be_smaller():
    with pytest.raises(ValueError):
        split_text("abc", chunk_size=500, overlap=500)


def test_clean_page_removes_header():
    text = "법제처   5   국가법령정보센터\n제1조(목적) 이 법은..."
    assert "법제처" not in clean_page(text)


def test_split_by_articles_three_articles():
    text = "제1조(목적) aaa\n제2조(정의) bbb\n제3조의2(기타) ccc"
    chunks = split_by_articles(text)
    assert len(chunks) == 3
    assert chunks[2].startswith("제3조의2")


def test_reference_inside_text_does_not_split():
    chunks = split_by_articles("제1조(목적) 제56조제1항에 따른 수당")
    assert len(chunks) == 1


def test_plain_text_falls_back_to_split_text():
    text = "x" * 1200
    assert split_by_articles(text) == split_text(text)


def test_few_articles_falls_back_to_split_text():
    text = "회사 소개\n제1조(목적) aaa"
    assert split_by_articles(text) == split_text(text)


def test_chunk_pages_keeps_page_numbers():
    pages = [(1, "제1조(a) aaa\n제2조(b) bbb"), (2, "제3조(c) ccc")]
    rows = chunk_pages(pages)
    assert [p for p, _ in rows] == [1, 1, 2]