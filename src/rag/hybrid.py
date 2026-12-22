import json, re
from collections import defaultdict
from rank_bm25 import BM25Okapi
from retrieve import search

STOP = set("the a an of to in is are was were do does did what who where when which how and or for on at by with its it this that as be".split())

def tok(s):
    return [w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP]

_cache = {}

def _index(pipeline, ticker, year):
    key = (pipeline, ticker, year)
    if key not in _cache:
        rows = []
        for line in open(f"data/processed/chunks_{pipeline}.jsonl"):
            r = json.loads(line)
            if r["ticker"] == ticker and r["filing_year"] == year:
                rows.append(r)
        _cache[key] = (rows, BM25Okapi([tok(r["text"]) for r in rows]))
    return _cache[key]

def hybrid_search(question, pipeline="B", k=10, ticker=None, year=None, pool=50, c=60):
    dense = search(question, pipeline, k=pool, ticker=ticker, year=year)
    rows, bm25 = _index(pipeline, ticker, year)
    scores = bm25.get_scores(tok(question))
    order = sorted(range(len(rows)), key=lambda i: -scores[i])[:pool]

    fused, info = defaultdict(float), {}
    for rank, r in enumerate(dense, 1):
        fused[r["chunk_id"]] += 1 / (c + rank)
        info[r["chunk_id"]] = r
    for rank, i in enumerate(order, 1):
        r = rows[i]
        cid = r["chunk_id"]
        fused[cid] += 1 / (c + rank)
        info.setdefault(cid, {"chunk_id": cid, "ticker": r["ticker"],
                              "year": r["filing_year"], "section": r["section"],
                              "text": r["text"]})

    best = sorted(fused, key=lambda x: -fused[x])[:k]
    out = []
    for cid in best:
        d = dict(info[cid])
        d["score"] = fused[cid]
        out.append(d)
    return out

