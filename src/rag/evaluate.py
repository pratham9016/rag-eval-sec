import csv
import json
import re
from rerank import rerank_search
from hybrid import hybrid_search

import re

NAMES = {"NVDA": ["NVIDIA"], "AAPL": ["Apple"], "MSFT": ["Microsoft"],
         "GOOGL": ["Google", "Alphabet"], "META": ["Meta"], "TSLA": ["Tesla"],
         "AMD": ["AMD"], "SMCI": ["Super Micro", "SMCI"],
         "HOOD": ["Robinhood", "HOOD"], "PLTR": ["Palantir", "PLTR"]}

def strip_name(q, ticker):
    for n in NAMES[ticker]:
        q = re.sub(rf"\b{re.escape(n)}(?:'s)?\b", "the company", q, flags=re.I)
    return q

from pathlib import Path

from retrieve import search

QUESTIONS = Path("eval/questions.jsonl")
RESULTS = Path("eval/results")
KS = [1, 3, 5, 10]


def norm(s):
    """Lowercase, fix curly quotes, collapse whitespace so matching is fair."""
    s = s.replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", s).strip().lower()


def first_hit_rank(snippet, results):
    """Position (1 = best) of the first retrieved chunk containing the snippet, else None."""
    target = norm(snippet)
    for rank, r in enumerate(results, 1):
        if target in norm(r["text"]):
            return rank
    return None


def run(pipeline, questions):
    rows = []
    for q in questions:
        res = rerank_search(strip_name(q["question"], q["ticker"]), pipeline, k=max(KS), ticker=q["ticker"], year=q["year"])
        rows.append({"id": q["id"], "type": q["type"], "pipeline": pipeline,
                     "rank": first_hit_rank(q["gold_snippet"], res)})
    return rows


def summarize(rows):
    n = len(rows)
    out = {f"Hit@{k}": sum(1 for r in rows if r["rank"] and r["rank"] <= k) / n for k in KS}
    out["MRR"] = sum(1 / r["rank"] for r in rows if r["rank"]) / n
    return out


def main():
    allq = [json.loads(line) for line in open(QUESTIONS) if line.strip()]
    questions = [q for q in allq if q["gold_snippet"] and q["gold_snippet"] != "FILL_IN"]
    print(f"{len(questions)} answerable questions "
          f"({len(allq) - len(questions)} skipped: unanswerable or not filled in)\n")
    RESULTS.mkdir(parents=True, exist_ok=True)
    everything = []
    for p in ["A", "B", "C"]:
        rows = run(p, questions)
        everything += rows
        print(f"Pipeline {p}: " + "  ".join(f"{k}={v:.2f}" for k, v in summarize(rows).items()))
        print("  rank of right chunk per question:", {r["id"]: r["rank"] for r in rows}, "\n")
    with open(RESULTS / "retrieval_results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "type", "pipeline", "rank"])
        w.writeheader()
        w.writerows(everything)
    print("saved eval/results/retrieval_results.csv")


if __name__ == "__main__":
    main()

