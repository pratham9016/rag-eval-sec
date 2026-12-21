import json, sys, re
sys.path.insert(0, "src/rag")
from retrieve import search

def norm(s):
    s = s.replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", s).strip().lower()

for line in open("eval/questions.jsonl"):
    if not line.strip():
        continue
    q = json.loads(line)
    if not q["gold_snippet"]:
        continue
    res = search(q["question"], pipeline="A", k=10, ticker=q["ticker"], year=q["year"])
    if any(norm(q["gold_snippet"]) in norm(r["text"]) for r in res):
        continue
    print(q["id"], q["ticker"], q["question"])
    print("  WANT:", q["gold_snippet"][:90])
    print("  GOT :", res[0]["section"], "|", res[0]["text"][:150].replace("\n", " "))