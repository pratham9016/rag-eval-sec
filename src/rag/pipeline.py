"""The final retrieval setup used in the demo (same as the best run in evaluate.py):
pipeline A chunks, company name stripped from the query, then a cross-encoder reranker."""
import re

from rerank import rerank_search

NAMES = {
    "NVDA": ["NVIDIA"], "AAPL": ["Apple"], "MSFT": ["Microsoft"],
    "GOOGL": ["Google", "Alphabet"], "META": ["Meta"], "TSLA": ["Tesla"],
    "AMD": ["AMD"], "SMCI": ["Super Micro", "SMCI"],
    "HOOD": ["Robinhood", "HOOD"], "PLTR": ["Palantir", "PLTR"],
}


def strip_name(q, ticker):
    """We already filter by ticker, so the company name in the question only
    attracts boilerplate chunks. Replace it with 'the company'."""
    for n in NAMES[ticker]:
        q = re.sub(rf"\b{re.escape(n)}(?:'s)?\b", "the company", q, flags=re.I)
    return q


def retrieve_final(question, ticker, year=None, k=5, pipeline="A"):
    return rerank_search(strip_name(question, ticker), pipeline, k=k, ticker=ticker, year=year)
