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