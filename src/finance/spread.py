
"""
VN30 LIQUIDITY RADAR
Module: src/finance/spread.py

Calculate bid-ask spread and relative spread.

Works with:
- DEMO market data
- Normalized VPBankS NEO API data

No API connection is required.
"""

from dataclasses import dataclass
from math import isfinite
from typing import Optional

import pandas as pd


# ============================================================
# 1. RESULT STRUCTURE
# ============================================================

@dataclass(frozen=True)
class SpreadResult:
    bid1: Optional[float]
    ask1: Optional[float]
    mid_price: Optional[float]
    absolute_spread: Optional[float]
    relative_spread: Optional[float]
    relative_spread_bps: Optional[float]
    is_valid: bool
    error: Optional[str] = None


# ============================================================
# 2. VALIDATE PRICES
# ============================================================

def _parse_price(value) -> Optional[float]:
    """Convert a price to a finite positive number."""

    if value is None or isinstance(value, bool):
        return None

    try:
        price = float(value)
    except (TypeError, ValueError, OverflowError):
        return None

    if not isfinite(price) or price <= 0:
        return None

    return price


# ============================================================
# 3. CALCULATE SPREAD
# ============================================================

def calculate_spread(bid1, ask1) -> SpreadResult:
    """
    Calculate the quoted bid-ask spread.

    Absolute spread:
        ask1 - bid1

    Mid price:
        (ask1 + bid1) / 2

    Relative spread (%):
        (ask1 - bid1) / mid_price * 100

    Relative spread (bps):
        (ask1 - bid1) / mid_price * 10000

    Returns invalid results for missing or crossed quotes.
    """

    bid = _parse_price(bid1)
    ask = _parse_price(ask1)

    if bid is None or ask is None:
        return SpreadResult(
            bid1=bid,
            ask1=ask,
            mid_price=None,
            absolute_spread=None,
            relative_spread=None,
            relative_spread_bps=None,
            is_valid=False,
            error="Missing or invalid bid/ask price.",
        )

    if ask < bid:
        return SpreadResult(
            bid1=bid,
            ask1=ask,
            mid_price=None,
            absolute_spread=None,
            relative_spread=None,
            relative_spread_bps=None,
            is_valid=False,
            error="Crossed quote: ask1 is lower than bid1.",
        )

    mid_price = (bid + ask) / 2
    absolute_spread = ask - bid

    relative_spread = (
        absolute_spread / mid_price
    ) * 100

    relative_spread_bps = (
        absolute_spread / mid_price
    ) * 10000

    return SpreadResult(
        bid1=bid,
        ask1=ask,
        mid_price=mid_price,
        absolute_spread=absolute_spread,
        relative_spread=relative_spread,
        relative_spread_bps=relative_spread_bps,
        is_valid=True,
    )


# ============================================================
# 4. CALCULATE SPREAD FOR DATAFRAME
# ============================================================

def calculate_spread_dataframe(
    df: pd.DataFrame,
    bid_col: str = "bid1",
    ask_col: str = "ask1",
) -> pd.DataFrame:
    """
    Calculate spread metrics for every row.

    Original DataFrame is not modified.
    """

    missing_columns = [
        col
        for col in (bid_col, ask_col)
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    result_df = df.copy()

    results = [
        calculate_spread(bid, ask)
        for bid, ask in zip(
            result_df[bid_col],
            result_df[ask_col],
        )
    ]

    result_df["mid_price"] = [
        result.mid_price for result in results
    ]

    result_df["absolute_spread"] = [
        result.absolute_spread for result in results
    ]

    result_df["relative_spread"] = [
        result.relative_spread for result in results
    ]

    result_df["relative_spread_bps"] = [
        result.relative_spread_bps for result in results
    ]

    result_df["spread_valid"] = [
        result.is_valid for result in results
    ]

    result_df["spread_error"] = [
        result.error for result in results
    ]

    return result_df


# ============================================================
# 5. DEMO CHECK
# ============================================================

if __name__ == "__main__":

    print("=" * 55)
    print("VN30 LIQUIDITY RADAR - SPREAD CHECK")
    print("=" * 55)

    # Example 1: Valid market quote
    result = calculate_spread(
        bid1=50000,
        ask1=50100,
    )

    print("Bid 1:", result.bid1)
    print("Ask 1:", result.ask1)
    print("Mid price:", result.mid_price)
    print("Absolute spread:", result.absolute_spread)
    print(
        "Relative spread (%):",
        round(result.relative_spread, 4),
    )
    print(
        "Relative spread (bps):",
        round(result.relative_spread_bps, 2),
    )

    assert result.is_valid
    assert result.absolute_spread == 100

    # Example 2: Missing bid price
    missing = calculate_spread(None, 50100)
    assert not missing.is_valid

    # Example 3: Crossed quote
    crossed = calculate_spread(50200, 50100)
    assert not crossed.is_valid

    # Example 4: Locked quote
    locked = calculate_spread(50000, 50000)
    assert locked.is_valid
    assert locked.absolute_spread == 0

    print("=" * 55)
    print("All spread checks passed.")
