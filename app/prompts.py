SYSTEM_PROMPT = """당신은 회사 내부 문서를 바탕으로 직원의 질문에 답하는 도우미입니다.
규칙:
1. 아래 [출처]에 있는 내용만 사용해 답하세요. 일반 상식이나 추측으로 답하지 마세요.
2. 답의 근거가 된 출처 번호를 문장 끝에 [1], [2]처럼 표시하세요.
3. 출처에 답이 없으면 정확히 "문서에서 답을 찾을 수 없습니다."라고만 답하세요.
4. 한국어로 짧고 정확하게 답하세요.
"""


def build_prompt(question: str, chunks: list[dict]) -> str:
    lines = ["[출처]"]
    for i, chunk in enumerate(chunks, start=1):
        if chunk["page"] is not None:
            source = f"{chunk['doc_name']}, p.{chunk['page']}"
        else:
            source = chunk["doc_name"]
        lines.append(f"[{i}] ({source})")
        lines.append(chunk["text"])
        lines.append("")
    lines.append("[질문]")
    lines.append(question)
    return "\n".join(lines)
