# RAG With Evaluations: Q&A over SEC 10-K filings

Ask plain-English questions about 10 public companies' annual reports and get answers with citations like `[NVDA, 2026, Risk Factors]`. The main goal of this project is not the chatbot. It is **measuring** how well retrieval works and testing which changes actually help.

I always wanted to learn how RAG works so I picked up a project where I picked 10 companies 10-k filings and measured how the search works.

## Demo

[![Demo screenshot](docs/demo.png)](docs/demo.mp4)

Click the image to watch a short screen recording (`docs/demo.mp4`) of the app answering questions, with the source passages shown under each answer.

## Data

- 10 companies: NVDA, AAPL, MSFT, GOOGL, META, TSLA, AMD, SMCI, HOOD, PLTR
- Latest 2 annual reports (10-K) each, 20 filings in total, downloaded from SEC EDGAR
- Parsed sections: Item 1 (Business), 1A (Risk Factors), 7 (MD&A), 7A (Market Risk), 8 (Financial Statements)
- Not included: the cover page (so questions like "where is Tesla's headquarters?" can't be answered from some filings)

## How it works

1. `download.py`: fetches filings from EDGAR
2. `parse.py`: turns HTML into clean text split by Item
3. `chunk.py`: cuts text into chunks (three strategies, see below)
4. `load.py`: embeds chunks with `BAAI/bge-small-en-v1.5` and stores them in Postgres + pgvector
5. `retrieve.py`: cosine-similarity search, with optional filters (ticker, year, section)
6. `rerank.py`: re-scores the top 30 results with a cross-encoder
7. `generate.py`: sends the top chunks to a local model (Ollama, llama3.2) that must cite sources or say "I can't find this in the provided filings."
8. `evaluate.py`: scores retrieval against a hand-checked question set

Everything runs locally at no cost.

## Chunking strategies compared

| Pipeline | Method | Chunks | Avg tokens |
|---|---|---|---|
| A | Fixed 500-token window, 50 overlap | 3,308 | 493 |
| B | Whole lines packed up to ~500 tokens | 3,303 | 446 |
| C | Fixed 200-token window, 30 overlap | 8,694 | 198 |

## How I evaluated it

- 57 questions I wrote (46 answerable, 11 unanswerable) across the 10 companies
- Each answerable question has a `gold_snippet`: an exact passage from the filing that answers it. I checked that every snippet exists in the chunk files.
- A retrieval counts as a **hit** if a retrieved chunk contains the gold snippet. Metrics: Hit@1/3/5/10 and MRR (mean reciprocal rank).
- Unanswerable questions (for example "Does Apple make cars?") test that the system refuses instead of making something up.
- **Strict vs lenient scoring:** at first each question had one accepted snippet. When I inspected misses by hand, I found cases where the retrieved chunk answered the question correctly but did not contain my one snippet. For 9 questions I added alternate accepted snippets (`gold_alt`). Earlier experiments below use strict scoring. The final row uses lenient scoring.

## Results

Hit@10 / MRR, 46 answerable questions. Higher is better.

| Experiment | A | B | C |
|---|---|---|---|
| Baseline (strict) | 0.48 / 0.27 | 0.43 / 0.22 | not built yet |
| 1. Strip company name from query (strict) | 0.65 / 0.39 | 0.59 / 0.35 | 0.61 / 0.38 |
| 2. Hybrid BM25 + vector (strict) | 0.65 / 0.36 | 0.61 / 0.36 | 0.43 / 0.25 |
| 3. Smaller chunks (pipeline C, strict) | see experiment 1 | | |
| 4. Reranker on top of experiment 1 (strict) | 0.70 / 0.40 | 0.65 / 0.39 | 0.67 / 0.39 |
| **Final: experiment 4, lenient scoring** | **0.76 / 0.43** | 0.67 / 0.41 | 0.70 / 0.42 |

Final setup: pipeline A, company name stripped from the query, cross-encoder reranker.

### What worked and what didn't

**Stripping the company name (worked, biggest win).** This was one line of code. I noticed all the SMCI questions kept returning the same junk table chunk, because "Super Micro" in my question matched the footer text that repeats on every page. I was already filtering by ticker, so the name wasn't helping anyway. After I stripped it, A's Hit@10 went from 0.48 to 0.65.

**Reranker (worked, but not how I expected).** Hit@3 went up a lot (A 0.41 to 0.50, B 0.37 to 0.52) but Hit@1 barely moved. So the right chunk shows up higher in the list, just not always first.

**Hybrid search (didn't help).** I thought keyword search would fix the weak ranking, since "supply chain" shows up 25 times in the NVDA filing and the right chunk still came 9th. It did nothing for A (Hit@10 stayed at 0.65), so keyword matching wasn't the problem.

**Smaller chunks (didn't clearly help).** My theory was that a short chunk wouldn't bury a sentence like "42,000 employees" at the end of a long export-controls chunk. Pipeline C did fix that workforce question, but it lost a couple of others (q01 and q03), so it came out about even (Hit@10 0.61 vs 0.65 for A).

**Chunking after the reranker.** Once the reranker was on, A, B and C all landed about the same (MRR 0.39 to 0.40), so chunk size didn't matter much anymore. I picked A because it has the best Hit@10, but the gap is only a few questions out of 46.

## Failure analysis

I went through the questions that failed on all three pipelines by hand.

- **Test-set problems (my fault):** some questions had a gold snippet that was too narrow (for example "What services does Google offer?"). The retrieved chunk answered correctly but did not contain my snippet.
- **Real retrieval failures:** short, generic questions ("Who are Palantir's customers?", "What does Super Micro sell?") matched boilerplate chunks (trademarks, balance sheets) instead of the Business section. Another failed because the question said "measure customers" while the filing uses the term "Funded Customers".

**What I'd try next.** Short, generic questions like "Who are Palantir's customers?" still fail because they match boilerplate instead of the right section. I want to try searching only the most relevant sections and rewriting questions to be more specific before searching. I'm also going to add more test questions, since 46 is small, so the Hit@ and MRR numbers are more reliable.

## Limitations

- 10 companies and 2 filings each; 46 answerable test questions. Differences of 1 to 2 questions are noise.
- I chose some fixes after looking at the same questions I measure on, so the gains are probably a bit optimistic.
- Fiscal years don't line up across companies, so the citation year is the filing year.
- The cover page and exhibits are not indexed.
- Answer quality (generation) was only spot-checked on a few questions, not measured. The local model is small and sometimes gives incomplete answers.

## Run it yourself

```
conda activate rag
docker start rag-pg
python src/rag/download.py
python src/rag/parse.py
python src/rag/chunk.py
python src/rag/load.py
python src/rag/evaluate.py

# optional demo app (needs the database and Ollama running)
streamlit run src/rag/app.py
```

Needs a `.env` file with `SEC_USER_AGENT` (your name and email, required by the SEC) and `DATABASE_URL`. Use `python src/rag/generate.py --help` for asking questions.

## Project structure

```
src/rag/      download, parse, chunk, load, retrieve, rerank, hybrid, generate, evaluate, demo app
eval/         questions.jsonl (test set), results/ (scores), misses.py (failure inspection)
tests/        pytest checks for the chunkers and the question file
docs/         demo recording and screenshot
DEVLOG.md     my day-by-day notes
```

## Tests

```
pip install pytest
pytest
```

## Built with AI assistance

I built this with help from an AI assistant for explanations, code suggestions and debugging. I wrote and ran the code, wrote the test questions, and checked the results. My notes are in `DEVLOG.md`.