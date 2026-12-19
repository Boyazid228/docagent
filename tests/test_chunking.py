import pytest

from app.chunking import split_text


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
