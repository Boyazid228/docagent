import json
from collections import defaultdict

import httpx

API = "http://localhost:8000"


def norm(s):
    return s.replace(" ", "")


def main():
    with open("eval/questions.jsonl", encoding="utf-8") as f:
        questions = [json.loads(line) for line in f if line.strip()]

    hits = defaultdict(int)
    totals = defaultdict(int)

    for q in questions:
        r = httpx.post(f"{API}/ask", json={"question": q["question"]}, timeout=120)
        answer = r.json()["answer"]

        if q["type"] == "no_answer":
            correct = "찾을 수 없습니다" in answer
        else:
            variants = q["answer_contains"]
            if isinstance(variants, str):
                variants = [variants]
            correct = any(norm(a) in norm(answer) for a in variants)

        totals[q["type"]] += 1
        if correct:
            hits[q["type"]] += 1
        else:
            print("WRONG", q["id"], q["question"], "→", answer)

    for t in totals:
        print(f"{t}: {hits[t]}/{totals[t]} = {hits[t] / totals[t]:.0%}")
    total = sum(hits.values()) / sum(totals.values())
    print(f"TOTAL accuracy: {total:.0%}")


if __name__ == "__main__":
    main()