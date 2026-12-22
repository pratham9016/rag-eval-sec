"""Adds extra valid snippets (gold_alt) to some questions in eval/questions.jsonl.
Run from the project root:  python eval/add_alts.py
Safe to run twice."""
import json

ALTS = {
 "q15": ["Google Services generates revenues primarily by delivering both performance and brand advertising"],
 "q16": ["Google Search helps people find information and make sense of the world", "YouTube provides people with entertainment, information, and opportunities to learn", "Google Cloud helps customers build for the future"],
 "q19": ["compliance of our \"subscription for no ads\" consent model with requirements under the GDPR"],
 "q36": ["we offer an extensive portfolio of server and storage solutions for enterprise data centers", "high-performance, application-optimized server, storage and networking solutions"],
 "q41": ["We offer a tailored, expert-managed wealth management service", "Robinhood Gold Card is offered under a program agreement", "Our subscription service grants subscribers access to a number of premium features"],
 "q43": ["Gold Subscribers can also extend certain Robinhood Gold benefits to a joint account at no additional cost", "Subscribers can immediately access instant deposit of $5,000"],
 "q45": ["metrics such as Funded Customers, Total Platform Assets, Net Deposits, and Robinhood Gold Subscribers"],
 "q49": ["we had 954 customers", "government and commercial institutions", "46% came from customers in the commercial segment"],
 "q52": ["54% came from customers in the government segment", "government and commercial institutions"],
}

rows = []
for line in open("eval/questions.jsonl"):
    if not line.strip():
        continue
    q = json.loads(line)
    if q["id"] in ALTS:
        q["gold_alt"] = ALTS[q["id"]]
    rows.append(q)

with open("eval/questions.jsonl", "w") as f:
    for q in rows:
        f.write(json.dumps(q, ensure_ascii=False) + "\n")

print("added gold_alt to", sum(1 for q in rows if "gold_alt" in q), "questions")
