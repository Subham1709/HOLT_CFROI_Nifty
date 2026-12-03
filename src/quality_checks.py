"""
Step 3: DATA-QUALITY CHECKS on the vendor's financial statements.

Rule of production work: never trust vendor data blindly. Every row goes through
the same checks, and every failure is written to a QA report with a severity.
  HIGH   -> the row must NOT be used in the model until fixed
  MEDIUM -> usable, but a human should look at it
  LOW    -> information only

Each check is a small function: (row, previous_row, master_row) -> issue or None.
To add a check, write one more function and add it to CHECKS. That is the
whole design.
"""
import pandas as pd

REQUIRED = ["EBIT", "ReconciledDepreciation", "GrossPPE", "NetPPE", "TotalAssets",
            "CurrentLiabilities", "TotalDebt", "OrdinarySharesNumber"]


def issue(severity, check, row, detail):
    return dict(severity=severity, check=check, ticker=row["ticker"],
                fiscal_year_end=row["fiscal_year_end"], detail=detail)


def check_required_fields(row, prev, m):
    missing = [f for f in REQUIRED if pd.isna(row[f])]
    if len(missing) == len(REQUIRED):
        return issue("HIGH", "empty_stub_row", row, "row has almost no data (vendor placeholder)")
    if missing:
        return issue("HIGH", "missing_fields", row, f"missing {missing}")


def check_currency(row, prev, m):
    if row["currency"] != m["expected_currency"]:
        # MEDIUM, not HIGH: CFROI is a ratio (USD/USD), so it is still valid.
        # But EV/GI mixes INR prices with USD assets, so cfroi.add_valuation skips non-INR rows.
        return issue("MEDIUM", "currency_mismatch", row,
                     f"reported in {row['currency']}, master expects {m['expected_currency']}: "
                     "CFROI is fine (a ratio), EV/GI is skipped (needs FX)")


def check_balance_sheet_identity(row, prev, m):
    """Assets = Liabilities + Equity. The most basic accounting check there is."""
    a, l, e = row["TotalAssets"], row["TotalLiabilitiesNetMinorityInterest"], row["TotalEquityGrossMinorityInterest"]
    if pd.isna(a) or pd.isna(l) or pd.isna(e):
        return None
    gap = abs(a - (l + e)) / a
    if gap > 0.005:
        return issue("HIGH", "balance_sheet_identity", row, f"assets differ from L+E by {gap:.1%}")


def check_ppe_consistency(row, prev, m):
    """Net PPE should equal Gross PPE minus Accumulated depreciation (stored as a negative number)."""
    g, acc, n = row["GrossPPE"], row["AccumulatedDepreciation"], row["NetPPE"]
    if pd.isna(g) or pd.isna(acc) or pd.isna(n):
        return None
    gap = abs((g + acc) - n) / g
    if gap > 0.01:
        return issue("MEDIUM", "ppe_roll", row, f"Gross PPE + Acc. dep. differs from Net PPE by {gap:.1%}")


def check_fiscal_year(row, prev, m):
    """The company's year must end in the month the master says. A change of year-end
    means one period is NOT 12 months long, so flows (EBIT, depreciation) are not comparable."""
    month = int(row["fiscal_year_end"][5:7])
    if month != int(m["fiscal_year_end_month"]):
        return issue("MEDIUM", "fiscal_year_end_mismatch", row,
                     f"year ends in month {month}, master says {m['fiscal_year_end_month']}")
    if prev is not None:
        gap_days = (pd.Timestamp(row["fiscal_year_end"]) - pd.Timestamp(prev["fiscal_year_end"])).days
        if gap_days > 380:
            return issue("HIGH", "period_not_12_months", row,
                         f"{gap_days} days since the previous year-end: this period's flows "
                         "cover more than 12 months (or a year is missing)")


def check_tax_rate(row, prev, m):
    t = row["TaxRateForCalcs"]
    if pd.isna(t):
        return None
    if t < 0.10 or t > 0.35:
        return issue("MEDIUM", "tax_rate_outlier", row,
                     f"tax rate {t:.1%} outside 10%-35%; model will use the 25.17% statutory rate instead")


def check_share_count_jump(row, prev, m):
    """Share count moving more than 5% in a year with no split/bonus means a buyback,
    a big issue, or a vendor error. Either way someone must explain it."""
    if prev is None or pd.isna(row["OrdinarySharesNumber"]) or pd.isna(prev["OrdinarySharesNumber"]):
        return None
    chg = row["OrdinarySharesNumber"] / prev["OrdinarySharesNumber"] - 1
    if abs(chg) > 0.05:
        return issue("MEDIUM", "share_count_jump", row, f"shares changed {chg:+.1%} vs previous year")


def check_asset_jump(row, prev, m):
    if prev is None or pd.isna(row["GrossPPE"]) or pd.isna(prev["GrossPPE"]):
        return None
    chg = row["GrossPPE"] / prev["GrossPPE"] - 1
    if abs(chg) > 0.25:
        return issue("LOW", "gross_ppe_jump", row,
                     f"gross PPE changed {chg:+.1%} (acquisition, merger or reclassification?)")


CHECKS = [check_required_fields, check_currency, check_balance_sheet_identity, check_ppe_consistency,
          check_fiscal_year, check_tax_rate, check_share_count_jump, check_asset_jump]


def run_checks(fund: pd.DataFrame, master: pd.DataFrame) -> pd.DataFrame:
    master_by_symbol = master.set_index("nse_symbol")
    issues = []
    for ticker, rows in fund.sort_values("fiscal_year_end").groupby("ticker"):
        m = master_by_symbol.loc[ticker]
        prev = None
        for _, row in rows.iterrows():
            for check in CHECKS:
                found = check(row, prev, m)
                if found:
                    issues.append(found)
            if not pd.isna(row["TotalAssets"]):     # skip stub rows when comparing years
                prev = row
    return pd.DataFrame(issues)
