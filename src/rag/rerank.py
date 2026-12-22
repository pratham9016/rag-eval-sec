from sentence_transformers import CrossEncoder
from retrieve import search

_ce = None

def rerank_search(question, pipeline="B", k=10, ticker=None, year=None, pool=30):
    global _ce
    if _ce is None:
        _ce = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
    res = search(question, pipeline, k=pool, ticker=ticker, year=year)
    scores = _ce.predict([(question, r["text"]) for r in res])
    ranked = sorted(zip(scores, res), key=lambda x: -x[0])[:k]
    out = []
    for s, r in ranked:
        d = dict(r)
        d["score"] = float(s)
        out.append(d)
    return out

