"""Basic checks: the chunkers behave, and the evaluation question file is well formed.
Run from the project root:  pytest"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src" / "rag"))

from chunk import chunk_fixed, chunk_paragraphs, n_tokens  # noqa: E402

QUESTIONS = ROOT / "eval" / "questions.jsonl"
TICKERS = {"NVDA", "AAPL", "MSFT", "GOOGL", "META", "TSLA", "AMD", "SMCI", "HOOD", "PLTR"}
TYPES = {"fact", "numeric", "unanswerable"}


def load_questions():
    return [json.loads(line) for line in QUESTIONS.read_text().splitlines() if line.strip()]


# ---------- chunkers ----------

def test_fixed_chunks_are_not_too_long():
    text = "alpha beta gamma delta " * 600
    chunks = chunk_fixed(text)
    assert len(chunks) > 1
    assert all(n_tokens(c) <= 510 for c in chunks)


def test_fixed_chunks_cover_start_and_end():
    text = "alpha beta gamma delta " * 600
    chunks = chunk_fixed(text)
    assert chunks[0].startswith("alpha")
    assert "delta" in chunks[-1]


def test_short_text_is_one_chunk():
    assert chunk_fixed("hello world") == ["hello world"]


def test_paragraph_chunks_never_cut_a_line():
    lines = [f"Line number {i} " + "word " * 40 for i in range(100)]
    chunks = chunk_paragraphs("\n".join(lines))
    for line in lines:
        assert any(line in c for c in chunks)


def test_paragraph_chunks_stay_near_target_size():
    lines = [f"Line number {i} " + "word " * 40 for i in range(100)]
    chunks = chunk_paragraphs("\n".join(lines))
    assert all(n_tokens(c) <= 520 for c in chunks)


# ---------- evaluation questions ----------

def test_enough_questions_and_unique_ids():
    qs = load_questions()
    assert len(qs) >= 50
    ids = [q["id"] for q in qs]
    assert len(ids) == len(set(ids))


def test_every_question_has_required_fields():
    for q in load_questions():
        for key in ("id", "type", "question", "ticker", "year", "gold_snippet", "gold_answer"):
            assert key in q, f"{q.get('id')} is missing {key}"
        assert q["ticker"] in TICKERS, q["id"]
        assert q["type"] in TYPES, q["id"]
        assert isinstance(q["year"], int), q["id"]
        assert q["question"].strip(), q["id"]


def test_answerable_questions_have_a_snippet_and_unanswerable_do_not():
    for q in load_questions():
        if q["type"] == "unanswerable":
            assert q["gold_snippet"] == "", q["id"]
        else:
            assert q["gold_snippet"].strip(), q["id"]


def test_alternate_snippets_are_non_empty_strings():
    for q in load_questions():
        for alt in q.get("gold_alt", []):
            assert isinstance(alt, str) and alt.strip(), q["id"]
