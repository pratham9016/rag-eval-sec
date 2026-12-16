import os
import time
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()
HEADERS = {"User-Agent": os.environ["SEC_USER_AGENT"]}
RAW = Path("data/raw")

TICKERS = ["NVDA", "SMCI", "HOOD", "AMD", "MSFT",
           "AAPL", "GOOGL", "META", "TSLA", "PLTR"]
FORM = "10-K"
HOW_MANY = 2  # latest N filings per company


def get(url):
    """One polite request: SEC allows max 10 per second, we do ~5."""
    time.sleep(0.2)
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    return r


def get_cik_map():
    """Every company has a CIK number. This maps ticker -> CIK."""
    data = get("https://www.sec.gov/files/company_tickers.json").json()
    return {row["ticker"]: str(row["cik_str"]).zfill(10) for row in data.values()}


def list_filings(cik):
    """Get the company's filing history as a list of dicts."""
    sub = get(f"https://data.sec.gov/submissions/CIK{cik}.json").json()
    recent = sub["filings"]["recent"]
    rows = zip(recent["form"], recent["filingDate"],
               recent["accessionNumber"], recent["primaryDocument"])
    return [{"form": f, "date": d, "accession": a, "doc": p} for f, d, a, p in rows]


def download(ticker, cik, filing):
    acc = filing["accession"].replace("-", "")
    url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc}/{filing['doc']}"
    out = RAW / ticker / f"{ticker}_{filing['form']}_{filing['date']}.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.exists():  # skip files we already have
        out.write_bytes(get(url).content)
    return {"ticker": ticker, "form": filing["form"], "filing_date": filing["date"],
            "accession": filing["accession"], "url": url, "path": str(out)}


def main():
    cik_map = get_cik_map()
    log = []
    for t in TICKERS:
        if t not in cik_map:
            print(f"!! {t}: ticker not found, skipping")
            continue
        filings = [f for f in list_filings(cik_map[t]) if f["form"] == FORM]
        filings.sort(key=lambda f: f["date"], reverse=True)
        for f in filings[:HOW_MANY]:
            print(f"{t}: downloading {f['form']} from {f['date']}")
            log.append(download(t, cik_map[t], f))
    pd.DataFrame(log).to_csv(RAW / "filings_index.csv", index=False)
    print(f"Done. {len(log)} filings saved.")


if __name__ == "__main__":
    main()