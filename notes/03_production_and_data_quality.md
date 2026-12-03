# Production runs and data quality

The JD's first line is "oversee daily and weekly HOLT production processes, ensuring
accuracy, completeness and timely delivery". This project is a miniature of that.

## The production principles used here
1. **Fixed order.** Reference data first (master, corporate actions), then financials, then model, then outputs. A model never runs on unchecked data.
2. **Severity decides action.** HIGH blocks the row from the model; MEDIUM is used but reviewed; LOW is information. Nothing is silently dropped: blocked rows appear in `cfroi_results.csv` as `BLOCKED_BY_QA`.
3. **Audit trail.** Every run appends to `outputs/run_log.csv`: time, SHA-256 fingerprint of each input file, issue counts, rows computed. If a client asks "why did HUL's CFROI change?", you can prove which data produced which number.
4. **Small, testable checks.** Each check is a plain function. Adding a check = adding a function. Unit tests guard the maths.

## The eight checks and what they found

| Check | Severity | Why it matters | Found |
|---|---|---|---|
| Required fields / stub rows | HIGH | Can't compute anything | Titan, Maruti FY22 placeholders; Nestle FY26 half filled |
| Currency vs master | MEDIUM | Ratios OK, mixing with INR prices is not | Infosys in USD (all 4 years) |
| Assets = Liabilities + Equity | HIGH | The most basic accounting identity | none (good) |
| Gross PPE - Acc. dep. = Net PPE | MEDIUM | Internal consistency | none |
| Fiscal year-end vs master; period length | MEDIUM / HIGH | A 15-month year inflates flows | Nestle Dec to Mar change; FY25 = 821 days since last year-end |
| Tax rate outside 10% to 35% | MEDIUM | Distorts GCF | Bharti FY25 2.4%, Sun Pharma FY23 9%, NTPC and Power Grid FY26 40% |
| Share count moves > 5% | MEDIUM | Buyback, issue or vendor error | M&M -10% then +8% |
| Gross PPE moves > 25% | LOW | Acquisition or reclassification | Asian Paints, Bajaj Auto, Titan, UltraTech, Nestle |

## Talking through each finding (practise these aloud)
- **Infosys in USD:** Infosys also files IFRS statements in USD for its NYSE listing (Form 20-F); the vendor picked those. CFROI is unitless, so it stays. EV/GI would need an FX rate at each year-end, so it's skipped until FX is added. Fix options: map to the INR filing or convert with RBI reference rates.
- **Nestle's 15-month year:** Nestle India moved its year-end from December to March. The transition period is 15 months, so EBIT and depreciation cover 15 months while the balance sheet is a point in time. Cash flows would be about 25% too large, so CFROI would be overstated. Blocked; fix by annualising (x12/15) or using the 12-month trailing figures.
- **Stub rows:** the vendor sends a year with one field filled. Without the check, a careless join would produce zeros.
- **Tax 40% / 2.4%:** often a one-off (deferred tax reversal, a settlement) or a vendor placeholder (the identical 40.0% for NTPC and Power Grid in the same year looks like one). Using the statutory 25.17% keeps one odd year from moving CFROI.
- **M&M share count:** a likely cause is treasury shares (held by M&M's employee welfare trust) being netted in some years and not others. Not verified: check the annual report before deciding which count to use. That's an "escalate, don't guess" case.
- **UltraTech +38% gross PPE in FY25:** acquisitions (Kesoram's cement business, India Cements). Not an error, but CFROI dips when bought assets come in at full price.

## Ideas to extend (good "what would you improve?" answers)
- Store the data in SQL (SQLite) with one table per entity, and write the checks as SQL queries.
- A second vendor (e.g. screener.in or annual reports) and a field-by-field reconciliation.
- Inflation-adjust gross plant to get a real CFROI.
- Use an AI tool to read the exchange's corporate action announcements and draft the `corporate_actions.csv` rows, with a human approving each one (the JD asks for "responsible use of AI-enabled tools").
