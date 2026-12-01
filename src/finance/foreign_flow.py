
"""
VN30 LIQUIDITY RADAR
Module: src/finance/foreign_flow.py

Calculate foreign investor net trading volume.

Compatible with:
- DEMO snapshots
- Normalized VPBankS NEO API snapshots

IMPORTANT:
Input volumes must represent the same measurement
period and the same unit (shares).

For cumulative intraday API fields, calculate
differences between snapshots before treating
them as interval flows.
"""

from dataclasses import dataclass
from math import isfinite
from typing import Optional

import pandas as pd


# ============================================================
# 1. RESULT STRUCTURE
# ============================================================

@dataclass(frozen=True)
class ForeignFlowResult:
    foreign_buy_volume: Optional[float]
    foreign_sell_volume: Optional[float]
    foreign_total_volume: Optional[float]
    foreign_net_volume: Optional[float]
    foreign_net_ratio: Optional[float]
    foreign_flow_status: str
    is_valid: bool
    error: Optional[str] = None


# ============================================================
# 2. VALIDATE VOLUME
# ============================================================

def _parse_volume(value) -> Optional[float]:
    """Accept finite non-negative trading volumes."""

    if value is None or isinstance(value, bool):
        return None

    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None

    if not isfinite(number) or number < 0:
        return None

    return number


def _invalid_result(error: str) -> ForeignFlowResult:
    return ForeignFlowResult(
        foreign_buy_volume=None,
        foreign_sell_volume=None,
        foreign_total_volume=None,
        foreign_net_volume=None,
        foreign_net_ratio=None,
        foreign_flow_status="UNKNOWN",
        is_valid=False,
        error=error,
    )


# ============================================================
# 3. CALCULATE FOREIGN FLOW
# ============================================================

def calculate_foreign_flow(
    foreign_buy_volume,
    foreign_sell_volume,
) -> ForeignFlowResult:
    """
    Net volume = foreign buy - foreign sell.

    Net ratio (%) =
        net volume / (buy volume + sell volume) * 100

    A zero-total snapshot is valid but has an
    undefined ratio and NO_ACTIVITY status.
    """

    buy = _parse_volume(foreign_buy_volume)
    sell = _parse_volume(foreign_sell_volume)

    if buy is None or sell is None:
        return _invalid_result(
            "Missing or invalid foreign trading volume."
        )

    total = buy + sell

    if not isfinite(total):
        return _invalid_result(
            "Foreign trading volume exceeds finite range."
        )

    net = buy - sell

    if total == 0:
        ratio = None
        status = "NO_ACTIVITY"
    else:
        ratio = net / total * 100

        if net > 0:
            status = "NET_BUY"
        elif net < 0:
            status = "NET_SELL"
        else:
            status = "NEUTRAL"

    return ForeignFlowResult(
        foreign_buy_volume=buy,
        foreign_sell_volume=sell,
        foreign_total_volume=total,
        foreign_net_volume=net,
        foreign_net_ratio=ratio,
        foreign_flow_status=status,
        is_valid=True,
    )


# ============================================================
# 4. DATAFRAME CALCULATION
# ============================================================

def calculate_foreign_flow_dataframe(
    df: pd.DataFrame,
    buy_col: str = "foreign_buy_volume",
    sell_col: str = "foreign_sell_volume",
) -> pd.DataFrame:
    """
    Calculate foreign flow for every row.

    Does not modify the original DataFrame.
    """

    missing = [
        col
        for col in (buy_col, sell_col)
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}"
        )

    output = df.copy()

    results = [
        calculate_foreign_flow(buy, sell)
        for buy, sell in zip(
            df[buy_col],
            df[sell_col],
        )
    ]

    output["foreign_total_volume"] = [
        r.foreign_total_volume for r in results
    ]

    output["foreign_net_volume"] = [
        r.foreign_net_volume for r in results
    ]

    output["foreign_net_ratio"] = [
        r.foreign_net_ratio for r in results
    ]

    output["foreign_flow_status"] = [
        r.foreign_flow_status for r in results
    ]

    output["foreign_flow_valid"] = [
        r.is_valid for r in results
    ]

    output["foreign_flow_error"] = [
        r.error for r in results
    ]

    return output


# ============================================================
# 5. SELF-TEST
# ============================================================

if __name__ == "__main__":

    print("=" * 55)
    print("VN30 LIQUIDITY RADAR - FOREIGN FLOW CHECK")
    print("=" * 55)

    result = calculate_foreign_flow(
        foreign_buy_volume=120000,
        foreign_sell_volume=80000,
    )

    assert result.is_valid
    assert result.foreign_net_volume == 40000
    assert result.foreign_net_ratio == 20
    assert result.foreign_flow_status == "NET_BUY"

    print("Foreign buy:", result.foreign_buy_volume)
    print("Foreign sell:", result.foreign_sell_volume)
    print("Net volume:", result.foreign_net_volume)
    print("Net ratio (%):", result.foreign_net_ratio)
    print("Status:", result.foreign_flow_status)

    selling = calculate_foreign_flow(50000, 90000)
    assert selling.foreign_flow_status == "NET_SELL"

    neutral = calculate_foreign_flow(10000, 10000)
    assert neutral.foreign_flow_status == "NEUTRAL"

    empty = calculate_foreign_flow(0, 0)
    assert empty.is_valid
    assert empty.foreign_net_ratio is None
    assert empty.foreign_flow_status == "NO_ACTIVITY"

    invalid = calculate_foreign_flow(-100, 200)
    assert not invalid.is_valid

    print("=" * 55)
    print("All foreign flow checks passed.")
