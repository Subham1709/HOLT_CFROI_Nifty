"""
Step 1 of the pipeline: the SECURITY MASTER.

A security master is the single "who is who" table. Every other dataset
(prices, financials, corporate actions) must join to it through one key.
If the master is wrong, every number downstream is attached to the wrong company.

Checks we run:
  1. Every ISIN has a valid format and a valid check digit.
  2. No duplicate ISINs, tickers or IDs.
  3. Required fields are filled.
  4. Every ticker in the vendor data exists in the master (coverage).
"""
import pandas as pd


def isin_check_digit(first_11: str) -> int:
    """Compute the ISIN check digit (the 12th character).

    Rule (ISO 6166, a Luhn check):
      a) turn letters into numbers: A=10, B=11, ... Z=35; digits stay as they are
      b) starting from the RIGHTMOST digit, double every second digit
         (the rightmost one IS doubled)
      c) add up all the digits of the results (14 counts as 1+4)
      d) check digit = (10 - total % 10) % 10
    """
    digits = ""
    for ch in first_11:
        if ch.isdigit():
            digits += ch
        else:
            digits += str(ord(ch) - ord("A") + 10)   # 'I' -> 18, 'N' -> 23, 'E' -> 14

    total = 0
    for position, d in enumerate(reversed(digits)):
        d = int(d)
        if position % 2 == 0:          # rightmost digit, then every second one
            d = d * 2
            if d > 9:
                d = d - 9              # same as adding its two digits (e.g. 14 -> 1+4 = 5)
        total += d
    return (10 - total % 10) % 10


def is_valid_isin(isin: str) -> bool:
    """True if the ISIN is 12 characters, starts with a 2-letter country code,
    and its last digit matches the computed check digit."""
    if not isinstance(isin, str) or len(isin) != 12:
        return False
    if not isin[:2].isalpha() or not isin[11].isdigit():
        return False
    return isin_check_digit(isin[:11]) == int(isin[11])


def validate_master(master: pd.DataFrame, vendor_tickers) -> list:
    """Return a list of issues. Each issue is a dict, so it can go straight into the QA report."""
    issues = []

    for _, row in master.iterrows():
        if not is_valid_isin(row["isin"]):
            issues.append(dict(severity="HIGH", check="isin_check_digit", ticker=row["nse_symbol"],
                               detail=f"ISIN {row['isin']} fails the check digit"))

    for col in ["security_id", "isin", "nse_symbol", "yahoo_ticker"]:
        dupes = master[master[col].duplicated(keep=False)][col].unique()
        for d in dupes:
            issues.append(dict(severity="HIGH", check=f"duplicate_{col}", ticker=str(d),
                               detail=f"{col} {d} appears more than once"))

    required = ["security_id", "nse_symbol", "isin", "company_name", "sector", "expected_currency"]
    for _, row in master.iterrows():
        missing = [c for c in required if pd.isna(row[c]) or str(row[c]).strip() == ""]
        if missing:
            issues.append(dict(severity="HIGH", check="missing_master_field", ticker=row["nse_symbol"],
                               detail=f"missing {missing}"))

    known = set(master["nse_symbol"])
    for t in sorted(set(vendor_tickers) - known):
        issues.append(dict(severity="HIGH", check="unmapped_vendor_ticker", ticker=t,
                           detail="vendor sends data for a ticker that is not in the security master"))
    for t in sorted(known - set(vendor_tickers)):
        issues.append(dict(severity="MEDIUM", check="coverage_gap", ticker=t,
                           detail="security is in the master but the vendor sent no data"))
    return issues


if __name__ == "__main__":
    # Try it: python src/security_master.py
    print(is_valid_isin("INE002A01018"))   # Reliance -> True
    print(is_valid_isin("INE002A01019"))   # last digit changed -> False
