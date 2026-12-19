import json
import sys
from pathlib import Path

ticker, year, word = sys.argv[1].upper(), sys.argv[2], sys.argv[3]
for p in Path("data/processed", ticker).glob(f"*_{year}-*.json"):
    doc = json.loads(p.read_text())
    for sec in doc["sections"].values():
        text = sec["text"].replace("\n", " ")
        i, n = 0, 0
        while n < 5:
            i = text.lower().find(word.lower(), i)
            if i < 0:
                break
            print(f"[{ticker} {year} {sec['title']}] ...{text[max(0, i - 150):i + 250]}...\n")
            i += len(word)
            n += 1