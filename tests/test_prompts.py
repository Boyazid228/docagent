from app.prompts import build_prompt


def test_build_prompt_numbers_sources_and_adds_question():
    chunks = [
        {"doc_name": "rules.pdf", "page": 1, "text": "제1조 연차휴가는 15일입니다."},
        {"doc_name": "guide.docx", "page": None, "text": "점심시간은 12시부터입니다."},
    ]
    result = build_prompt("연차는 며칠이에요?", chunks)
    assert "[1] (rules.pdf, p.1)" in result
    assert "[2] (guide.docx)" in result
    assert result.endswith("[질문]\n연차는 며칠이에요?")
