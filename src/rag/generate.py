import argparse
import re

import requests

from retrieve import search

MODEL = "llama3.2"  # free, runs locally through Ollama
URL = "http://localhost:11434/api/chat"

SYSTEM = (
    "You answer questions about SEC 10-K filings using ONLY the numbered sources provided. "
    "After each claim, cite the source number in brackets, like [1] or [2][3]. "
    "If the sources do not contain the answer, reply exactly: "
    "I can't find this in the provided filings. "
    "Do not use outside knowledge."
)


def build_prompt(question, chunks):
    blocks = [
        f"[{i}] ({c['ticker']}, {c['year']}, {c['section']})\n{c['text']}"
        for i, c in enumerate(chunks, 1)
    ]
    return "Sources:\n\n" + "\n\n".join(blocks) + f"\n\nQuestion: {question}"


def answer(question, pipeline="B", k=5, ticker=None, year=None, section=None, use_retrieval=True):
    """Returns (answer_text, chunks, tokens). use_retrieval=False is the no-documents baseline."""
    if use_retrieval:
        chunks = search(question, pipeline, k, ticker, year, section)
        system, prompt = SYSTEM, build_prompt(question, chunks)
    else:
        chunks = []
        system, prompt = "Answer the question briefly.", question
    resp = requests.post(URL, json={
        "model": MODEL,
        "stream": False,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": prompt}],
        # Ollama's default window is 4096 tokens, too small for 5 chunks of ~500 tokens
        "options": {"temperature": 0, "num_ctx": 8192},
    }, timeout=300)
    resp.raise_for_status()
    data = resp.json()
    tokens = (data.get("prompt_eval_count", 0), data.get("eval_count", 0))
    return data["message"]["content"], chunks, tokens


def pretty(text, chunks):
    """Turn [1] into [NVDA, 2026, Risk Factors]."""
    def sub(m):
        i = int(m.group(1))
        if 1 <= i <= len(chunks):
            c = chunks[i - 1]
            return f"[{c['ticker']}, {c['year']}, {c['section']}]"
        return m.group(0)
    return re.sub(r"\[(\d+)\]", sub, text)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("question")
    ap.add_argument("--pipeline", default="B")
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--ticker")
    ap.add_argument("--year", type=int)
    ap.add_argument("--section")
    ap.add_argument("--no-retrieval", action="store_true")
    a = ap.parse_args()
    text, chunks, tokens = answer(a.question, a.pipeline, a.k, a.ticker, a.year,
                                  a.section, use_retrieval=not a.no_retrieval)
    print(pretty(text, chunks))
    print(f"\n(tokens in/out: {tokens[0]}/{tokens[1]})")

    print("\nSources used:")
    for i, c in enumerate(chunks, 1):
        print(f"[{i}] {c['chunk_id']}")

