import json
from pathlib import Path

import tiktoken

PROCESSED = Path("data/processed")
ENC = tiktoken.get_encoding("cl100k_base")
SIZE = 500
OVERLAP = 50


def n_tokens(text):
    return len(ENC.encode(text))


def chunk_fixed(text, size=SIZE, overlap=OVERLAP):
    """Pipeline A: slide a window forward (size - overlap) tokens at a time."""
    ids = ENC.encode(text)
    step = size - overlap
    chunks, i = [], 0
    while i < len(ids):
        chunks.append(ENC.decode(ids[i:i + size]))
        if i + size >= len(ids):
            break
        i += step
    return chunks


def chunk_small(text):
    """Pipeline C: same as A but 200-token windows with 30 overlap."""
    return chunk_fixed(text, size=200, overlap=30)

def chunk_paragraphs(text):
    """Pipeline B: pack whole lines together until ~500 tokens, never cut inside one."""
    chunks, current, size = [], [], 0
    for line in text.split("\n"):
        t = n_tokens(line)
        if t > SIZE:  # a single huge line: fall back to windows
            if current:
                chunks.append("\n".join(current))
                current, size = [], 0
            chunks.extend(chunk_fixed(line))
            continue
        if size + t > SIZE and current:
            chunks.append("\n".join(current))
            current, size = [], 0
        current.append(line)
        size += t
    if current:
        chunks.append("\n".join(current))
    return chunks


def main():
    for name, fn in [("A", chunk_fixed), ("B", chunk_paragraphs), ("C", chunk_small)]:
        out = PROCESSED / f"chunks_{name}.jsonl"
        total, tokens = 0, 0
        with out.open("w") as f:
            for path in sorted(PROCESSED.glob("*/*.json")):
                doc = json.loads(path.read_text())
                for item, sec in doc["sections"].items():
                    for k, text in enumerate(fn(sec["text"])):
                        rec = {
                            "chunk_id": f"{doc['ticker']}_{doc['filing_date']}_{item}_{name}_{k:04d}",
                            "ticker": doc["ticker"],
                            "form": doc["form"],
                            "filing_date": doc["filing_date"],
                            "filing_year": int(doc["filing_date"][:4]),
                            "item": item,
                            "section": sec["title"],
                            "source_url": doc["source_url"],
                            "text": text,
                        }
                        f.write(json.dumps(rec) + "\n")
                        total += 1
                        tokens += n_tokens(text)
        print(f"Pipeline {name}: {total} chunks, avg {tokens // total} tokens -> {out}")


if __name__ == "__main__":
    main()

