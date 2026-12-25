#DEV log 
#15 Dec 2026 - Started the project over SEC filings and the set up is ready so we gonna get right into it. 

#16 Dec 2026 - 
--I started today downloading 10 companies SEC filings and 10K's, each file is about 2 MB and the raw HTML is kind of messy which is why I am doing this haha. I only kept 5 sections of each(Business, Risk Factors, MD&A, Market Risk, Financial Statements) because I think this is what matters and what people actually care about. Then I found a bug, MSFT's filing only parsed about 5k while the others had normally 50K. So, I found out that script was treating each page header as a new section and  I fixed it by ignoring headings that repeat more than three times.Now I will commit to git. Wait before that I had to figure this out:
--NVDA's Item 8 was only 206 characters. Turns out it just points to the statements after Item 15, so I added a rule to pull that text in (now ~109k, "Total assets" shows up). Then I built two chunkers: A cuts every 500 tokens, B keeps whole lines together. Got 3,308 vs 3,303 chunks. Citing by filing year for now, even though fiscal years don't line up across companies.
--Now git commit. 
-- Started with Postgres(yayy) with pgvector in docker and created 2 tables(filings and chunk)
-- Now the pipelines are loaded and Database A has 3,308 chunks and B has 3303 chunks. 

#18 Dec 2026 - 
--I started today by doing the retrieval method and I asked for NVDA's supply chain risk and the top 2 results were just intro MD&A, because only the words matched not the real info. Now I will limit the search and see what happens. 
--Then the top 3 were export controls and demand, not supply chain, and the scores were almost the same (0.758 vs 0.750). With k=10 the real answer ("We depend on foundries to manufacture our wafers") showed up at rank 9, even though "supply chain" appears 25 times in the filing. So the info is there but the ranking is weak. Might try adding keyword search later.
--Switched to a free local model (llama3.2 through Ollama) for answer generation since I want the whole project at $0. Wrote generate.py to send the retrieved chunks to it and cite sources, still waiting on the model download (hotspot is slow lol).

#19 Dec 2026 
-- Got generation working with llama3.2 locally. It answered the NVIDIA supply chain question from 5 chunks but only cited once at the top, and a couple of the points (product defects, customer demand) aren't really supply chain. Garbage in, garbage out from the weak retrieval ranking.
--Retrieval works well on specific questions (asking about foundries gave the right chunk at 0.727 vs 0.570 for the next one) but badly on broad ones ("supply chain risks" gave scores that were all about the same). So how the question is worded matters a lot.
--Tested generation 3 ways. With the filing chunks it answered with some off-topic points and one citation at the top. With no documents it gave a confident, generic answer (mentions TSMC and gallium nitride) that I can't verify from the filings. On the Apple Mars question it correctly said it couldn't find it. Need many more test questions to know how often that holds.

#21 Dec 2026 
-- Ran my first retrieval eval on 5 NVDA questions. A got Hit@3 of 0.60 and B got 0.40, but both missed the workforce and stock options questions in the top 10. Need to figure out if it's the chunking or my wording. Too few questions to say which pipeline is better.
--Found my first real failure mode. My workforce question missed in the top 10 even when I reworded it. The chunk with "42,000 employees" is mostly about export controls and regulation, and the employee sentence is at the very end after a "Human Capital Management" heading. So the chunk's meaning is "regulation", not "employees". Chunking doesn't respect topic changes. Ideas to try: smaller chunks, or starting a new chunk at each heading, and adding keyword search.
--Added 51 more test questions, 57 total. First real eval: A gets Hit@10 of 0.48 and B gets 0.43. Both are bad, and over half the questions find nothing in the top 10, so next I'm figuring out why.
--Noticed SMCI questions all returned the same junk table chunk because the company name in the question matched footer text. Already filtering by ticker, so I strip the company name from the query. A Hit@10 went from 0.48 to 0.65.

#22 Dec 2026 
-- Still trying to figure out what the problem is but tried hybrid BM25 + vector search. No real gain as such(A Hit@10 0.65 to 0.65, MRR 0.39 to 0.36), so I'm not using it. Keyword matching wasn't the problem.
--Tried 200-token chunks (pipeline C). No clear win over A and B (Hit@10 0.61 vs 0.65, MRR 0.38 vs 0.39). Eight questions fail on all three pipelines, so I'm going to look at those by hand.
-- Oh my! It is taking forever to find that. Went through the 8 questions that fail on all pipelines by hand. 3 were fine retrievals where my gold snippet was too narrow, 1 was a bad broad question, and 4 were real misses on generic questions like 'who are the customers'. Next I'm trying a reranker.
--Finally! Added a cross-encoder reranker (rerank top 30). Hit@3 on A went from 0.41 to 0.50 and on B from 0.37 to 0.52. Hit@1 didn't change. All three chunk sizes now score about the same, so I'm going with A. 
-- Fixed my scoring so a question can accept more than one valid passage (9 questions got alternates). Final: pipeline A + stripped names + reranker gets Hit@10 0.76, MRR 0.43. Baseline was 0.48 and 0.27.