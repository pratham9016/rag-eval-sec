import json
from pathlib import Path

import numpy as np
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

from db import connect

PROCESSED = Path("data/processed")
MODEL = "BAAI/bge-small-en-v1.5"
BATCH = 64


def load_pipeline(name, model, conn):
    rows = [json.loads(line) for line in open(PROCESSED / f"chunks_{name}.jsonl")]
    print(f"Pipeline {name}: embedding {len(rows)} chunks...")
    texts = [r["text"] for r in rows]
    vecs = model.encode(texts, batch_size=BATCH, normalize_embeddings=True,
                        show_progress_bar=True)
    with conn.cursor() as cur:
        cur.execute("DELETE FROM chunks WHERE pipeline = %s", (name,))
        for r, v in zip(rows, vecs):
            cur.execute(
                """INSERT INTO chunks (chunk_id, pipeline, ticker, form, filing_date,
                   filing_year, item, section, source_url, text, embedding)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (r["chunk_id"], name, r["ticker"], r["form"], r["filing_date"],
                 r["filing_year"], r["item"], r["section"], r["source_url"],
                 r["text"], np.array(v)),
            )
    conn.commit()
    print(f"Pipeline {name}: saved.")


def main():
    model = SentenceTransformer(MODEL)
    with connect() as conn:
        register_vector(conn)
        for name in ["A", "B"]:
            load_pipeline(name, model, conn)
        n = conn.execute("SELECT pipeline, count(*) FROM chunks GROUP BY pipeline ORDER BY 1").fetchall()
    print("rows in database:", n)


if __name__ == "__main__":
    main()

