"""
Step 2: CORPORATE ACTIONS (splits and bonus issues).

Why it matters: on the ex-date of a 1:1 bonus the share count doubles and the
price halves overnight. The company's value did not change. If your price
history and your share counts are not on the SAME basis, market cap (and every
valuation ratio built on it) is off by exactly the split factor.

Two things this file does:
  1. Turn a ratio like "2:1" into an adjustment factor and adjust raw history.
  2. Reconcile the vendor's event list (Yahoo) against our own curated list
     (data/reference/corporate_actions.csv). Anything that does not match is
     an issue for the QA report.

Split vs bonus:
  - Split   : face value is divided (Rs 10 -> Re 1). Shares x10, price /10.
  - Bonus   : free extra shares from reserves; face value unchanged. 1:1 bonus = shares x2.
  - Same price effect, different accounting. Yahoo stores BOTH as "splits",
    so the vendor cannot tell you which one it was. Our master can.
"""
import pandas as pd


def ratio_to_factor(ratio: str) -> float:
    """'2:1' means 2 new shares for every 1 old share -> share count x2, price /2.
    Bonus 1:1 -> '2:1' -> 2.0;  bonus 1:3 -> '4:3' -> 1.333;  split Rs10->Re1 -> '10:1' -> 10.0"""
    new, old = ratio.split(":")
    return float(new) / float(old)


def cumulative_factor(events: pd.DataFrame, on_date: str) -> float:
    """Multiply the factors of every event whose ex-date is AFTER on_date.
    A price observed on `on_date` must be divided by this to be comparable with today's price.
    events needs columns: ex_date, ratio_new_for_old"""
    later = events[events["ex_date"] > on_date]
    factor = 1.0
    for r in later["ratio_new_for_old"]:
        factor *= ratio_to_factor(r)
    return factor


def adjust_price(raw_price: float, events: pd.DataFrame, on_date: str) -> float:
    """Back-adjust an old (raw, as-traded) price to today's share basis."""
    return raw_price / cumulative_factor(events, on_date)


def adjust_shares(raw_shares: float, events: pd.DataFrame, on_date: str) -> float:
    """Back-adjust an old share count to today's basis (multiply, the opposite of price)."""
    return raw_shares * cumulative_factor(events, on_date)


def reconcile(vendor_splits: dict, master_actions: pd.DataFrame) -> list:
    """Compare vendor events with our curated list.
    vendor_splits: {nse_symbol: [[ex_date, ratio], ...]}  (from Yahoo)
    Issues raised:
      - vendor has an event we do not   -> must be researched and added (or the vendor is wrong)
      - we have an event the vendor lacks -> vendor history is unadjusted; prices before it are wrong
      - same date, different ratio       -> one source is wrong; escalate
    """
    issues = []
    ours = {(r.nse_symbol, r.ex_date): r.ratio_new_for_old for r in master_actions.itertuples()}
    theirs = {}
    for sym, events in vendor_splits.items():
        for ex_date, ratio in events:
            theirs[(sym, ex_date)] = ratio

    for key in sorted(set(theirs) - set(ours)):
        issues.append(dict(severity="HIGH", check="ca_missing_in_master", ticker=key[0],
                           detail=f"vendor event {key[1]} {theirs[key]} not in our corporate actions file"))
    for key in sorted(set(ours) - set(theirs)):
        issues.append(dict(severity="HIGH", check="ca_missing_at_vendor", ticker=key[0],
                           detail=f"our event {key[1]} {ours[key]} not in vendor data"))
    for key in sorted(set(ours) & set(theirs)):
        if abs(ratio_to_factor(ours[key]) - ratio_to_factor(theirs[key])) > 1e-9:
            issues.append(dict(severity="HIGH", check="ca_ratio_mismatch", ticker=key[0],
                               detail=f"{key[1]}: ours {ours[key]} vs vendor {theirs[key]}"))
    return issues


if __name__ == "__main__":
    # Worked example: Reliance. Yahoo's price for March 2017 is already adjusted.
    # The RAW price traded on NSE was about 4x higher, because two 1:1 bonuses
    # (Sep 2017 and Oct 2024) came after it.
    ev = pd.DataFrame({"ex_date": ["2017-09-07", "2024-10-28"], "ratio_new_for_old": ["2:1", "2:1"]})
    print("factor for a March 2017 price:", cumulative_factor(ev, "2017-03-31"))   # 4.0
    print("factor for a March 2025 price:", cumulative_factor(ev, "2025-03-31"))   # 1.0
