def test_ask_answers_from_relevant_chunks(db_client, monkeypatch):
    calls = []

    def fake_generate(system, prompt):
        calls.append(prompt)
        return "15일입니다 [1]"

    monkeypatch.setattr("app.main.generate", fake_generate)
    db_client.post("/chunks", json={"doc_name": "rules.pdf", "text": "vacation"})
    db_client.post("/chunks", json={"doc_name": "rules.pdf", "text": "salary"})

    r = db_client.post("/ask", json={"question": "vacation"})

    assert r.status_code == 200
    assert r.json()["answer"] == "15일입니다 [1]"
    assert [s["doc_name"] for s in r.json()["sources"]] == ["rules.pdf"]
    assert "salary" not in calls[0]


def test_ask_without_relevant_chunks_skips_llm(db_client, monkeypatch):
    def fail_generate(system, prompt):
        raise AssertionError("LLM must not be called")

    monkeypatch.setattr("app.main.generate", fail_generate)
    db_client.post("/chunks", json={"doc_name": "rules.pdf", "text": "vacation"})

    r = db_client.post("/ask", json={"question": "parking"})

    assert r.json() == {"answer": "문서에서 답을 찾을 수 없습니다.", "sources": []}
