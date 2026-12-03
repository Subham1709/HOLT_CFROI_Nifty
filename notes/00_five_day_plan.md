# 5-day plan (about 4 hours a day)

Goal: by Day 5 you can rebuild every file from a blank screen and answer any
"why" question about it. Rule for every day: **read the note, do the hand
calculation, then retype the code yourself without looking**, then compare.

## Day 1: Financial statements and CFROI by hand
- Read `01_cfroi_explained.md`.
- Open TCS's FY2026 numbers in `data/raw/fundamentals_yahoo.csv` in Excel.
- In Excel compute GI, GCF, asset life and NDA, then the CFROI with `=RATE(n, GCF, -GI, NDA)`. You should get 39.3%.
- Do the same for NTPC. Explain in one sentence why NTPC is about 6.5% and TCS about 39%.
- Done when: you can write the CFROI equation from memory and say what each term means in plain words.

## Day 2: Security master and ISINs
- Read `02_security_master_and_corporate_actions.md` (part A).
- Compute Reliance's ISIN check digit on paper.
- Retype `src/security_master.py`. Run `python src/security_master.py`.
- Exercise: change one ISIN in a copy of the master and see the check fire.
- Done when: you can explain why every dataset joins on a security ID, not a ticker.

## Day 3: Corporate actions
- Read part B of the same note.
- On paper: Yahoo's (adjusted) price for Reliance in March 2017 is about a quarter of what actually traded on NSE that day. Why a quarter? What would market cap be off by if you multiplied the raw March 2017 price by today's share count?
- Retype `src/corporate_actions.py` and `tests/test_pipeline.py`. Run `python -m pytest -q`.
- Done when: you can explain split vs bonus and why Yahoo can't tell them apart.

## Day 4: Data quality and the production run
- Read `03_production_and_data_quality.md`.
- Retype `src/quality_checks.py`, `src/cfroi.py` and `src/run_pipeline.py`.
- Run the pipeline. Open `outputs/qa_report.csv` and explain every line out loud.
- Exercise: add one new check (e.g. "EBIT negative") as one more function in `CHECKS`.
- Done when: you can say why Nestle FY2025 is blocked but Infosys is not.

## Day 5: Results, story, interview
- Read `04_interview_questions.md`. Answer each one aloud, 60 seconds max.
- Look at the chart. Explain the three outliers (HUL high, Titan above the line, Wipro below).
- Push the repo public on GitHub and check the README renders.
- Done when: you can give the 2-minute project pitch at the end of note 04 without notes.
