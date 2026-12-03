# HOLT-style CFROI pipeline on Nifty 50 companies

A small, production-style valuation pipeline in Python. It takes vendor financial
statements and prices for 20 non-financial Nifty 50 companies (FY2022 to FY2026), checks them, and
computes each company's **CFROI** (Cash Flow Return on Investment, the metric at the
heart of the UBS HOLT framework). It then compares CFROI with how the market values
each firm (**EV / Gross Investment**).

It is built the way a production team would run it:

| Step | File | What it does |
|---|---|---|
| 1. Security master | `src/security_master.py` | One row per security (ID, NSE symbol, ISIN, sector, fiscal year-end, currency). Validates ISIN check digits, duplicates, missing fields, coverage. |
| 2. Corporate actions | `src/corporate_actions.py` | Splits and bonus issues: ratio to factor, back-adjusts prices and share counts, reconciles vendor events with our own list. |
| 3. Data quality | `src/quality_checks.py` | 8 checks per firm-year (balance sheet identity, currency, fiscal-year change, stub rows, tax outliers, share-count jumps...). Writes a QA report with HIGH / MEDIUM / LOW severity. |
| 4. CFROI model | `src/cfroi.py` | Gross investment, gross cash flow, asset life, non-depreciating assets, then the IRR. Adds EV / Gross investment. |
| 5. Production run | `src/run_pipeline.py` | Runs 1 to 4 in order, blocks rows with HIGH issues, writes outputs and an audit log with a SHA-256 fingerprint of every input file. |

## Results (data pulled 3 Dec 2026)

- 82 firm-years in, **21 data issues** found: 4 HIGH (blocked), 12 MEDIUM, 5 LOW. 78 firm-years got a CFROI.
- Real issues the checks caught in vendor data:
  - **Infosys** financials come in **USD** while every other company is in INR. CFROI is a ratio, so it still works; EV/GI would mix INR prices with USD assets, so it is skipped.
  - **Nestle India** changed its fiscal year from December to March: the FY2025 period is **15 months** long, so its flows are not comparable and the row is blocked.
  - **Titan and Maruti** FY2022 rows are empty vendor placeholders; **Nestle FY2026** is half filled.
  - Tax rates of 2.4% (Bharti FY25), 9% (Sun Pharma FY23) and 40% (NTPC, Power Grid FY26) are flagged and replaced by the 25.17% statutory rate.
  - **M&M** share count moves -10% then +8% with no corporate action (treasury shares in the consolidated count): flagged for a human.
- Corporate actions: all 23 Yahoo "split" events (2013 to 2025) reconcile with the curated list, which also records what Yahoo cannot: whether each event was a **split** (face value change, e.g. Tata Steel Rs 10 to Re 1) or a **bonus** (e.g. Reliance 1:1, 2017 and 2024).
- Latest CFROI ranges from **6.5% (NTPC, Tata Steel)** to **58% (HUL)**; median about 17% across the 20 firms.
- Higher CFROI goes with a higher EV / Gross investment: **Spearman rank correlation 0.84** across 19 firms. This is HOLT's core idea: the market pays for cash returns on capital.
- TCS: CFROI steady at 39 to 42% (FY23 to FY26) while EV/GI fell from 11.3 to 6.4. Returns did not fall, the price the market pays for them did.

![CFROI vs EV/GI](outputs/cfroi_vs_ev_gi.png)

## Run it

```bash
pip install pandas matplotlib pytest
python src/run_pipeline.py      # writes outputs/qa_report.csv, cfroi_results.csv, the chart, run_log.csv
python -m pytest -q             # 5 tests you can check on paper
```

## Data

- `data/raw/fundamentals_yahoo.csv`: annual statements from Yahoo Finance's fundamentals endpoint, values in **millions of reporting currency**, shares in millions. Pulled 3 Dec 2026; the file's SHA-256 is logged in every run.
- `data/raw/prices_splits_yahoo.json`: monthly split-adjusted closes at each fiscal year-end and the split/bonus events Yahoo has.
- `data/reference/`: the hand-maintained reference data, the part a production team owns: security master, ISIN history (old to new ISIN after a split), corporate actions.

## Simplifications versus real HOLT

1. HOLT inflates gross plant to current money and reports a **real** CFROI. This version is nominal.
2. Operating leases and R&D are not capitalised.
3. Goodwill is excluded (organic returns).
4. Banks and insurers are left out; CFROI does not suit balance-sheet businesses.
5. One year of financials per CFROI; HOLT also fades CFROI toward the average to value the firm. That is the natural next step.

## Learning notes

See `notes/`: a 5-day plan, the CFROI maths with TCS worked by hand, corporate actions and the security master, and interview questions.
