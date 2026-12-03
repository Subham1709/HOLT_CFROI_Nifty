# Interview questions (answer each aloud in 60 seconds)

## 2-minute pitch
"HOLT values companies on CFROI, so I built a small HOLT-style pipeline for 20
non-financial Nifty 50 companies. It has the same parts as a production
process: a security master with ISIN validation, a corporate actions file that
reconciles the vendor's split and bonus history, eight data-quality checks with
severities, and the CFROI model, which only runs on rows that pass. The checks
caught real vendor problems: Infosys reported in USD, Nestle's 15-month year
after its fiscal-year change, empty placeholder rows, and odd tax rates. On clean
data, CFROI ranged from about 6.5% for NTPC and Tata Steel to 58% for HUL, and
its rank correlation with EV to gross investment was 0.84: the market pays
for cash returns on capital. Every run logs a fingerprint of its inputs, so
any number can be traced back to the data that produced it."

## CFROI and valuation
1. What is CFROI? Why is it better than ROE?
2. Walk me through the four inputs. Why gross plant, not net?
3. Why add back depreciation? Why use EBIT, not net income?
4. What are non-depreciating assets? Why are they "released" at the end of the life?
5. Why subtract payables from gross investment?
6. TCS has a CFROI of 39%, NTPC 6.5%. Is NTPC a bad company?
   (No: regulated utility, earns its allowed return on a huge asset base; EV/GI about 1 says the market agrees.)
7. TCS's CFROI was steady at about 40% but EV/GI fell from 11 to 6. What does that mean?
   (The market now expects those returns to fade faster: AI, slower IT spend. Returns didn't fall, expectations did.)
8. What is "fade" in HOLT? (High CFROIs drift toward the average over time as competitors arrive; the valuation discounts that faded path.)
9. Real vs nominal CFROI. Why does HOLT inflation-adjust gross plant?
10. Why doesn't CFROI work for banks?
11. What is the discount rate in HOLT? (A market-implied real discount rate, backed out from current prices, not CAPM.)
12. Walk through DCF vs P/E vs EV/EBITDA, and where CFROI fits.

## Data, production, corporate actions
13. What is a security master? Why use an internal ID?
14. How does the ISIN check digit work? What errors does it catch? (Single-digit typos and most adjacent swaps.)
15. Split vs bonus: what's the difference? Why does Yahoo show both as splits?
16. Reliance did a 1:1 bonus in Oct 2024. What happens to price, share count, market cap, EPS, and the history in our database?
17. A vendor shows a 2:1 split that our file doesn't have. What do you do? (Check the exchange announcement, then fix the master or raise it with the vendor; don't adjust on one source.)
18. How do you handle a rights issue? (Factor uses the theoretical ex-rights price, not just the ratio.)
19. What about a demerger, like Jio Financial from Reliance?
20. Infosys is in USD. Is its CFROI wrong?
21. Nestle has a 15-month year. What do you do?
22. A daily production run finishes late, and one check fails on 50 companies at once. What do you do first?
    (Probably a vendor-file problem, not 50 company problems: check the feed, escalate, don't publish partial output silently.)
23. What is an audit trail, and how does your project keep one?
24. Write SQL: the latest fiscal year per ticker; tickers whose share count changed more than 5%.

## Behavioural (fit with the JD)
25. Tell me about a time you found an error in data. (The BTP spatial-leakage finding: AUC 0.97 dropped to 0.85 on held-out blocks.)
26. How would you use AI tools responsibly in this role?
27. Why HOLT, why UBS? (Valuation plus data plus process: you like finding why a number is wrong.)

## SQL to practise (Day 5)
```sql
-- latest fiscal year per ticker
SELECT ticker, MAX(fiscal_year_end) AS latest FROM fundamentals GROUP BY ticker;

-- share count change > 5%
SELECT ticker, fiscal_year_end,
       OrdinarySharesNumber / LAG(OrdinarySharesNumber) OVER (PARTITION BY ticker ORDER BY fiscal_year_end) - 1 AS chg
FROM fundamentals;
-- (wrap it in a subquery and filter ABS(chg) > 0.05)
```
