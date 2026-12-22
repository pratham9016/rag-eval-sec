import json, sys
sys.path.insert(0, "src/rag")
from retrieve import search

IDS = {"q16", "q19", "q36", "q41", "q43", "q45", "q49", "q52"}

for line in open("eval/questions.jsonl"):
    if not line.strip():
        continue
    q = json.loads(line)
    if q["id"] not in IDS:
        continue
    print(q["id"], q["ticker"], q["question"])
    print("  WANT:", q["gold_snippet"])
    res = search(q["question"], pipeline="A", k=3, ticker=q["ticker"], year=q["year"])
    for r in res:
        print("  GOT :", r["section"], "|", r["text"][:200].replace("\n", " "))

