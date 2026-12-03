"""
Step 5: the PRODUCTION RUN. One command does everything, in a fixed order,
and leaves an audit trail:

    python src/run_pipeline.py

  1. load inputs and record a SHA-256 fingerprint of each file (audit: "which data made this number?")
  2. validate the security master
  3. reconcile corporate actions (vendor vs ours)
  4. run data-quality checks on the financials
  5. compute CFROI only on rows with no HIGH issue
  6. add EV / Gross investment and draw the chart
  7. write outputs/ and append one line to outputs/run_log.csv
"""
import hashlib
import json
from datetime import datetime
from pathlib import Path

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from security_master import validate_master
from corporate_actions import reconcile
from quality_checks import run_checks
from cfroi import compute_cfroi, add_valuation

ROOT = Path(__file__).resolve().parent.parent
RAW, REF, OUT = ROOT / "data" / "raw", ROOT / "data" / "reference", ROOT / "outputs"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def main():
    OUT.mkdir(exist_ok=True)
    files = {"fundamentals": RAW / "fundamentals_yahoo.csv", "prices": RAW / "prices_splits_yahoo.json",
             "master": REF / "security_master.csv", "corp_actions": REF / "corporate_actions.csv"}

    fund = pd.read_csv(files["fundamentals"])
    prices = json.loads(files["prices"].read_text())
    prices.pop("_meta", None)
    master = pd.read_csv(files["master"], dtype={"fiscal_year_end_month": int})
    actions = pd.read_csv(files["corp_actions"])

    # 2 + 3: reference data checks
    ref_issues = validate_master(master, fund["ticker"].unique())
    ref_issues += reconcile({k: v["splits"] for k, v in prices.items()}, actions)

    # 4: data-quality checks on financials
    qa = run_checks(fund, master)
    ref = pd.DataFrame(ref_issues)
    report = pd.concat([ref, qa], ignore_index=True) if len(ref) else qa
    report.to_csv(OUT / "qa_report.csv", index=False)

    # 5: CFROI on clean rows only
    high = qa[qa["severity"] == "HIGH"]
    blocked = set(zip(high["ticker"], high["fiscal_year_end"]))
    cf = compute_cfroi(fund, blocked)
    cf = add_valuation(cf, fund, prices)
    cf.to_csv(OUT / "cfroi_results.csv", index=False)

    # 6: chart for the latest clean year of each firm
    ok = cf[(cf["status"] == "OK") & cf["ev_to_gi"].notna()].sort_values("fiscal_year_end")
    latest = ok.groupby("ticker").tail(1)
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.scatter(latest["cfroi"] * 100, latest["ev_to_gi"])
    for _, r in latest.iterrows():
        ax.annotate(r["ticker"], (r["cfroi"] * 100, r["ev_to_gi"]), fontsize=8,
                    xytext=(4, 3), textcoords="offset points")
    ax.set_xlabel("CFROI, % (nominal, latest clean fiscal year)")
    ax.set_yscale("log")   # EV/GI runs from ~1 to ~25, a log scale keeps the small ones readable
    ax.set_ylabel("Enterprise value / Gross investment (log scale)")
    ax.set_title("Nifty 50 non-financials: the market pays more for higher cash returns")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT / "cfroi_vs_ev_gi.png", dpi=150)

    # 7: audit log
    # Spearman = correlation of ranks (robust to outliers); done by hand so no scipy needed
    corr = latest["cfroi"].rank().corr(latest["ev_to_gi"].astype(float).rank())
    log_row = dict(run_at=datetime.now().isoformat(timespec="seconds"),
                   **{f"sha_{k}": sha256(p) for k, p in files.items()},
                   firm_years=len(fund), issues_high=int((report["severity"] == "HIGH").sum()),
                   issues_medium=int((report["severity"] == "MEDIUM").sum()),
                   issues_low=int((report["severity"] == "LOW").sum()),
                   cfroi_ok=int((cf["status"] == "OK").sum()), blocked=len(blocked),
                   spearman_cfroi_vs_ev_gi=round(corr, 3))
    log_path = OUT / "run_log.csv"
    pd.DataFrame([log_row]).to_csv(log_path, mode="a", header=not log_path.exists(), index=False)

    print(report.groupby(["severity", "check"]).size().to_string())
    print()
    print(latest[["ticker", "fiscal_year_end", "cfroi", "ev_to_gi", "asset_life"]]
          .sort_values("cfroi", ascending=False).round(3).to_string(index=False))
    print()
    print(log_row)


if __name__ == "__main__":
    main()
