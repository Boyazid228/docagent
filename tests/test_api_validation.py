def test_add_chunk_requires_text(client):
    response = client.post("/chunks", json={"doc_name": "a"})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "text"]


def test_search_requires_q(client):
    response = client.get("/search")

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", "q"]
