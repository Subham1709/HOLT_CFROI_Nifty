"""
Step 4: CFROI, the core of the HOLT framework (simplified, explained version).

The idea in one line:
  Treat the whole company as ONE investment project. You put in all its assets
  today (Gross Investment), it pays you a steady cash flow every year for the
  life of its assets, and at the end you get back the assets that do not wear
  out (cash, receivables, land). CFROI is the IRR of that project.

Why not just use ROE or ROCE?
  - Accounting profit depends on depreciation choices and old book values.
  - Gross plant (before depreciation) and cash flow (before depreciation) remove that.
  - An IRR is comparable across firms, sectors and countries.

The four inputs (all from the annual report):
  GI   Gross Investment  = Gross PPE + Non-depreciating assets
  GCF  Gross Cash Flow   = EBIT x (1 - tax) + Depreciation
  n    Asset life        = Gross PPE / annual Depreciation
  NDA  Non-depreciating assets = Total assets - Net PPE - Goodwill & intangibles
                                 - non-debt current liabilities (payables etc.)

CFROI is the rate r that solves:
  GI = GCF/(1+r) + GCF/(1+r)^2 + ... + GCF/(1+r)^n + NDA/(1+r)^n

Simplifications versus real HOLT (say these in interviews, they show you understand it):
  1. HOLT inflates gross plant to today's money and reports a REAL (inflation-free) CFROI.
     We use nominal historical-cost numbers, so our CFROI is nominal.
  2. HOLT capitalises operating leases and R&D. We do not.
  3. We exclude goodwill (organic returns). HOLT can show both versions.
  4. Banks and insurers do not fit this framework, so the universe is non-financial.
"""
import pandas as pd

STATUTORY_TAX = 0.2517      # Indian corporate rate under section 115BAA incl. surcharge and cess


def npv(rate, gi, gcf, n, nda):
    """Value of the project at rate r, minus what we paid. CFROI is where this is zero."""
    pv_cash_flows = sum(gcf / (1 + rate) ** t for t in range(1, n + 1))
    pv_release = nda / (1 + rate) ** n
    return pv_cash_flows + pv_release - gi


def solve_irr(gi, gcf, n, nda, low=-0.5, high=1.0, tol=1e-8):
    """Bisection: npv falls as the rate rises, so keep halving the interval
    [low, high] until we find the rate where npv = 0. No library needed."""
    if npv(low, gi, gcf, n, nda) * npv(high, gi, gcf, n, nda) > 0:
        return None                       # no root inside the range: report, do not guess
    for _ in range(200):
        mid = (low + high) / 2
        if npv(low, gi, gcf, n, nda) * npv(mid, gi, gcf, n, nda) <= 0:
            high = mid
        else:
            low = mid
        if high - low < tol:
            break
    return (low + high) / 2


def cfroi_inputs(row) -> dict:
    tax = row["TaxRateForCalcs"]
    if pd.isna(tax) or tax < 0.10 or tax > 0.35:
        tax = STATUTORY_TAX
    goodwill = 0 if pd.isna(row["GoodwillAndOtherIntangibleAssets"]) else row["GoodwillAndOtherIntangibleAssets"]
    current_debt = 0 if pd.isna(row["CurrentDebt"]) else row["CurrentDebt"]

    gross_plant = row["GrossPPE"]
    dep = row["ReconciledDepreciation"]
    non_debt_cl = row["CurrentLiabilities"] - current_debt
    nda = row["TotalAssets"] - row["NetPPE"] - goodwill - non_debt_cl
    gi = gross_plant + nda
    gcf = row["EBIT"] * (1 - tax) + dep
    life = gross_plant / dep
    n = int(round(min(max(life, 3), 40)))      # keep life in a sane range: 3 to 40 years
    return dict(tax_used=tax, gross_plant=gross_plant, nda=nda, gi=gi, gcf=gcf,
                asset_life=life, n=n)


def compute_cfroi(fund: pd.DataFrame, blocked: set) -> pd.DataFrame:
    """blocked = set of (ticker, fiscal_year_end) that have a HIGH data-quality issue.
    Those rows are skipped and listed, never silently used."""
    out = []
    for _, row in fund.iterrows():
        key = (row["ticker"], row["fiscal_year_end"])
        if key in blocked:
            out.append(dict(ticker=key[0], fiscal_year_end=key[1], status="BLOCKED_BY_QA"))
            continue
        x = cfroi_inputs(row)
        r = solve_irr(x["gi"], x["gcf"], x["n"], x["nda"])
        out.append(dict(ticker=key[0], fiscal_year_end=key[1], currency=row["currency"],
                        status="OK" if r is not None else "NO_IRR", cfroi=r, **x))
    return pd.DataFrame(out)


def add_valuation(cf: pd.DataFrame, fund: pd.DataFrame, prices: dict) -> pd.DataFrame:
    """Enterprise value / Gross investment: how much the market pays per rupee of
    capital the firm has invested. HOLT's core insight: firms that earn a CFROI well
    above the cost of capital deserve EV/GI well above 1, and the market mostly agrees."""
    f = fund.set_index(["ticker", "fiscal_year_end"])
    ev_list = []
    for _, r in cf.iterrows():
        ev_gi = None
        if r["status"] == "OK" and r.get("currency") == "INR":
            row = f.loc[(r["ticker"], r["fiscal_year_end"])]
            month = r["fiscal_year_end"][:7]
            px = prices[r["ticker"]]["px"].get(month)
            # price is split-adjusted and share count is restated to today's basis -> consistent
            if px is not None:
                mcap = px * row["OrdinarySharesNumber"]                 # INR mn (shares in mn)
                minority = 0 if pd.isna(row["MinorityInterest"]) else row["MinorityInterest"]
                ev = mcap + row["TotalDebt"] + minority - row["CashAndCashEquivalents"]
                ev_gi = ev / r["gi"]
        ev_list.append(ev_gi)
    cf = cf.copy()
    cf["ev_to_gi"] = ev_list
    return cf
