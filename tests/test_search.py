def test_search_finds_right_chunk(db_client):
    db_client.post("/chunks", json={"doc_name": "doc1", "text": "vacation"})
    db_client.post("/chunks", json={"doc_name": "doc2", "text": "salary"})

    r = db_client.get("/search", params={"q": "vacation", "k": 1})

    assert r.status_code == 200
    results = r.json()["results"]
    assert len(results) == 1
    assert results[0]["text"] == "vacation"
    assert results[0]["score"] == 1.0
