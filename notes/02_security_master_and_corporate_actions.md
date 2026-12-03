# Security master and corporate actions

## Part A: the security master

**What it is.** One table, one row per security, that every other dataset joins to.
Columns here: internal `security_id`, NSE symbol, Yahoo ticker, ISIN, name, sector,
fiscal year-end month, expected reporting currency.

**Why an internal ID and not the ticker?** Tickers change (renames, mergers) and
differ by vendor (`RELIANCE` on NSE, `RELIANCE.NS` on Yahoo, `RELIANCE IN` on
Bloomberg). ISINs change too, after a face-value split (see `isin_history.csv`: Tata Steel
and Nestle got new ISINs after their Rs 10 to Re 1 splits). The internal ID never changes,
and every vendor identifier maps to it.

**ISIN** = International Securities Identification Number, 12 characters:
- `IN` country code
- `E` issuer type (E = company), `002A` the company code, `01` security type (01 = equity shares), `01` serial number
- last digit = **check digit**, which catches typos

Check digit (Luhn), worked for Reliance `INE002A0101?`:
1. Letters to numbers: I=18, N=23, E=14, A=10. String: `18 23 14 0 0 2 10 0 1 0 1` gives the digit string `182314002100101`.
2. From the right, double every second digit starting with the rightmost one. If a result is above 9, subtract 9.
3. Add everything up (you should get 32), then check digit = (10 - total mod 10) mod 10.
4. You get **8**, so the ISIN is INE002A01018. Verify it with `python src/security_master.py`.

Checks in `validate_master`: valid ISIN, no duplicate IDs/ISINs/tickers, required
fields filled, every vendor ticker is mapped (else HIGH), every master security has
data (else MEDIUM, a coverage gap).

## Part B: corporate actions

**Split.** Face value is divided. Tata Steel July 2022: Rs 10 to Re 1, so 1 share became 10 and the price fell to a tenth.

**Bonus.** Free shares issued out of reserves; face value stays the same. Reliance 1:1 in Oct 2024: every holder got 1 extra share for each share held, so share count doubled and the price halved.

**Same effect on price, different accounting.** A bonus moves money from reserves into share capital, a split doesn't. Yahoo stores both as "splits" (Reliance's 1:1 bonus appears as `2:1`), so the vendor feed can't tell you which it was. Our `corporate_actions.csv` records it.

**Ratio to factor.** Write it as new:old.
- Bonus 1:1 = `2:1`, factor 2
- Bonus 1:3 (one new for every three held) = `4:3`, factor 1.333
- Split Rs 10 to Re 1 = `10:1`, factor 10

**Back-adjusting.** For a price seen on date d, multiply the factors of every event after d.
Divide the old price by that product; multiply old share counts by it.
Reliance in March 2017 is before both bonuses (2017 and 2024): factor 2 x 2 = 4.

**The production rule.** Price and shares must be on the **same basis**. Market cap from an
adjusted price x unadjusted shares (or the reverse) is wrong by exactly the factor. Yahoo's
prices are adjusted and its share counts are restated to today's basis, so they match. Check it
(look at Nestle: 1,928 million shares in every year, already restated for the 2024 split and 2025 bonus).

**Reconciliation** (`reconcile`): compare vendor events with ours.
- Vendor has an event we don't: research it and add it, or the vendor is wrong.
- We have one the vendor doesn't: vendor history before that date is unadjusted.
- Same date, different ratio: one source is wrong; escalate.
In this data all 23 events match.

**Other corporate actions to know (not in this project):** dividends (total-return adjustment),
rights issues (factor depends on the subscription price), buybacks (share count falls, as with TCS FY24:
3,659 to 3,618 million), mergers and demergers (a new security; the old one ends, e.g. Jio Financial demerged from Reliance in 2023).
