import argparse

import numpy as np
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

from db import connect

MODEL = "BAAI/bge-small-en-v1.5"
# bge models work better when the question gets this prefix (the chunks don't)
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

_model = None


def get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(MODEL)
    return _model


def search(question, pipeline="B", k=5, ticker=None, year=None, section=None):
    """Return the k closest chunks, with optional metadata filters."""
    vec = get_model().encode(QUERY_PREFIX + question, normalize_embeddings=True)
    where, params = ["pipeline = %s"], [pipeline]
    if ticker:
        where.append("ticker = %s")
        params.append(ticker.upper())
    if year:
        where.append("filing_year = %s")
        params.append(year)
    if section:
        where.append("section = %s")
        params.append(section)
    sql = f"""SELECT chunk_id, ticker, filing_year, section, text,
                     1 - (embedding <=> %s) AS score
              FROM chunks WHERE {' AND '.join(where)}
              ORDER BY embedding <=> %s LIMIT %s"""
    q = np.array(vec)
    with connect() as conn:
        register_vector(conn)
        rows = conn.execute(sql, [q] + params + [q, k]).fetchall()
    keys = ["chunk_id", "ticker", "year", "section", "text", "score"]
    return [dict(zip(keys, r)) for r in rows]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("question")
    ap.add_argument("--pipeline", default="B")
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--ticker")
    ap.add_argument("--year", type=int)
    ap.add_argument("--section")
    a = ap.parse_args()
    for r in search(a.question, a.pipeline, a.k, a.ticker, a.year, a.section):
        print(f"[{r['ticker']}, {r['year']}, {r['section']}] {r['chunk_id']} score={r['score']:.3f}")
        print(r["text"][:300].replace("\n", " "))
        print()

