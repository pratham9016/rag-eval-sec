from collections import Counter

import warnings
from bs4 import XMLParsedAsHTMLWarning
warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

import json
import re
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup

RAW = Path("data/raw")
OUT = Path("data/processed")
KEEP = {
    "1": "Business",
    "1A": "Risk Factors",
    "7": "MD&A",
    "7A": "Market Risk",
    "8": "Financial Statements",
}
HEADING = re.compile(r"^item\s+(\d{1,2}[ab]?)\b", re.IGNORECASE)


def html_to_lines(path):
    """HTML -> list of clean, non-empty text lines."""
    soup = BeautifulSoup(path.read_text(errors="ignore"), "lxml")
    for tag in soup(["script", "style", "ix:header"]):
        tag.decompose()  # remove code and hidden XBRL metadata
    text = soup.get_text("\n").replace("\xa0", " ")
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in text.split("\n")]
    return [ln for ln in lines if ln]

def find_sections(lines):
    """For each 'Item X' heading, keep the occurrence with the most text after it."""
    cands = []
    for i, ln in enumerate(lines):
        m = HEADING.match(ln)
        if m and len(ln) < 120:
            cands.append((i, ln, m.group(1).upper()))
    # page running headers repeat the same text on every page, so drop them
    counts = Counter(ln.lower() for _, ln, _ in cands)
    heads = [(i, item) for i, ln, item in cands if counts[ln.lower()] <= 3]
    best = {}
    for k, (start, item) in enumerate(heads):
        end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        size = sum(len(x) for x in lines[start:end])
        if item not in best or size > best[item][2]:
            best[item] = (start, end, size)
    return best


def main():
    index = pd.read_csv(RAW / "filings_index.csv")
    for row in index.itertuples():
        lines = html_to_lines(Path(row.path))
        best = find_sections(lines)
        sections = {}
        for item, title in KEEP.items():
            if item in best:
                        s, e, _ = best[item]
                        sections[item] = {"title": title, "text": "\n".join(lines[s:e])}
        # some filings (e.g. NVDA) keep the statements after Item 15, not in Item 8
        if "8" in sections and len(sections["8"]["text"]) < 5000 and "15" in best:
            s15 = best["15"][0]
            sections["8"]["text"] += "\n" + "\n".join(lines[s15:])
       
        doc = {
            "ticker": row.ticker,
            "form": row.form,
            "filing_date": row.filing_date,
            "source_url": row.url,
            "sections": sections,
        }
        out = OUT / row.ticker / (Path(row.path).stem + ".json")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(doc, indent=1))
        sizes = {k: len(v["text"]) for k, v in sections.items()}
        print(row.ticker, row.filing_date, sizes)


if __name__ == "__main__":
    main()

