import json
from collections import defaultdict

import httpx

API = "http://localhost:8000"
K = 5


def main():
    with open("eval/questions.jsonl", encoding="utf-8") as f:
        questions = [json.loads(line) for line in f if line.strip()]

    hits = defaultdict(int)
    totals = defaultdict(int)
    answer_scores = []
    no_answer_scores = []

    for q in questions:
        r = httpx.get(f"{API}/search", params={"q": q["question"], "k": K}, timeout=60)
        results = r.json()["results"]

        if q["type"] == "no_answer":
            no_answer_scores.append(results[0]["score"])
            continue

        answer_scores.append(results[0]["score"])
        found_pages = [res["page"] for res in results]

        hit = any(p in q["pages"] for p in found_pages)
        if hit:
            hits[q["type"]] += 1
        else:
            print("MISS", q["id"], q["question"], found_pages)
        totals[q["type"]] += 1

    for t in totals:
        print(f"{t}: {hits[t]}/{totals[t]} = {hits[t] / totals[t]:.0%}")
    total = sum(hits.values()) / sum(totals.values())
    print(f"TOTAL hit@{K}: {total:.0%}")

    print(f"answerable top-1: min={min(answer_scores)} max={max(answer_scores)}")
    print(f"no_answer  top-1: min={min(no_answer_scores)} max={max(no_answer_scores)}")


if __name__ == "__main__":
    main()
