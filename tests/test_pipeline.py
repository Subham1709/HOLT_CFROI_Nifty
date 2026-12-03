"""Run with:  python -m pytest -q
Every test is small enough to check on paper. If you change a formula, these tell you if you broke it."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from security_master import is_valid_isin, isin_check_digit
from corporate_actions import ratio_to_factor, cumulative_factor, adjust_price
from cfroi import solve_irr


def test_isin_real_and_corrupted():
    assert is_valid_isin("INE002A01018")          # Reliance
    assert is_valid_isin("US0378331005")          # Apple, a non-Indian example
    assert not is_valid_isin("INE002A01019")      # one digit changed
    assert not is_valid_isin("INE002A0101")       # too short
    assert isin_check_digit("INE467B0102") == 9   # TCS


def test_ratio_factors():
    assert ratio_to_factor("2:1") == 2.0          # bonus 1:1
    assert abs(ratio_to_factor("4:3") - 4 / 3) < 1e-12   # bonus 1:3
    assert ratio_to_factor("10:1") == 10.0        # split Rs10 -> Re1


def test_back_adjustment():
    ev = pd.DataFrame({"ex_date": ["2017-09-07", "2024-10-28"], "ratio_new_for_old": ["2:1", "2:1"]})
    assert cumulative_factor(ev, "2017-03-31") == 4.0
    assert cumulative_factor(ev, "2025-01-01") == 1.0
    assert adjust_price(1000.0, ev, "2020-01-01") == 500.0   # only the 2024 bonus comes later


def test_cfroi_bond_at_par():
    # Pay 100, get 10 a year, get the 100 back at the end: exactly a 10% bond.
    r = solve_irr(gi=100, gcf=10, n=7, nda=100)
    assert abs(r - 0.10) < 1e-6


def test_cfroi_annuity():
    # Pay 100, get 57.619 for 2 years, nothing back: IRR is 10% (100 / 1.7355 = 57.619).
    r = solve_irr(gi=100, gcf=57.6190476, n=2, nda=0)
    assert abs(r - 0.10) < 1e-6
