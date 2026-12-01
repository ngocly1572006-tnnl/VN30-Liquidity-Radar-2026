
"""
VN30 LIQUIDITY RADAR
Module: src/finance/depth.py

Calculate three-level displayed order book depth.

Compatible with:
- DEMO data
- Normalized VPBankS NEO API data

Price unit: VND per share
Volume unit: shares
Depth value unit: VND

No API connection required.
"""

from dataclasses import dataclass
from math import isfinite
from typing import Optional, Sequence

import pandas as pd


# ============================================================
# 1. CONSTANTS
# ============================================================

BOOK_LEVELS = 3

BID_PRICE_COLUMNS = (
    "bid1",
    "bid2",
    "bid3",
)

ASK_PRICE_COLUMNS = (
    "ask1",
    "ask2",
    "ask3",
)

BID_VOLUME_COLUMNS = (
    "bid_volume1",
    "bid_volume2",
    "bid_volume3",
)

ASK_VOLUME_COLUMNS = (
    "ask_volume1",
    "ask_volume2",
    "ask_volume3",
)


# ============================================================
# 2. RESULT STRUCTURE
# ============================================================

@dataclass(frozen=True)
class DepthResult:
    bid_depth_volume: Optional[float]
    ask_depth_volume: Optional[float]
    total_depth_volume: Optional[float]

    bid_depth_value: Optional[float]
    ask_depth_value: Optional[float]
    total_depth_value: Optional[float]

    depth_ratio: Optional[float]
    depth_imbalance: Optional[float]

    bid_vwap: Optional[float]
    ask_vwap: Optional[float]

    is_valid: bool
    error: Optional[str] = None


# ============================================================
# 3. VALIDATION HELPERS
# ============================================================

def _parse_number(
    value,
    allow_zero: bool = False,
) -> Optional[float]:
    """Convert input to a finite numeric value."""

    if value is None or isinstance(value, bool):
        return None

    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None

    if not isfinite(number):
        return None

    if allow_zero:
        return number if number >= 0 else None

    return number if number > 0 else None


def _parse_levels(
    values: Sequence,
    name: str,
    allow_zero: bool = False,
) -> tuple[float, ...]:
    """Require exactly three valid numeric values."""

    if isinstance(values, (str, bytes)):
        raise ValueError(
            f"{name} must contain exactly 3 values."
        )

    try:
        items = tuple(values)
    except TypeError as exc:
        raise ValueError(
            f"{name} must be a sequence."
        ) from exc

    if len(items) != BOOK_LEVELS:
        raise ValueError(
            f"{name} must contain exactly 3 values."
        )

    parsed = tuple(
        _parse_number(
            value,
            allow_zero=allow_zero,
        )
        for value in items
    )

    if any(value is None for value in parsed):
        raise ValueError(
            f"{name} contains an invalid value."
        )

    return parsed


def _invalid_result(error: str) -> DepthResult:
    """Return a consistent invalid result."""

    return DepthResult(
        bid_depth_volume=None,
        ask_depth_volume=None,
        total_depth_volume=None,
        bid_depth_value=None,
        ask_depth_value=None,
        total_depth_value=None,
        depth_ratio=None,
        depth_imbalance=None,
        bid_vwap=None,
        ask_vwap=None,
        is_valid=False,
        error=error,
    )


# ============================================================
# 4. CALCULATE DEPTH
# ============================================================

def calculate_depth(
    bid_prices: Sequence,
    ask_prices: Sequence,
    bid_volumes: Sequence,
    ask_volumes: Sequence,
) -> DepthResult:
    """
    Calculate displayed depth across three price levels.

    Bid depth volume:
        sum(bid_volumes)

    Ask depth volume:
        sum(ask_volumes)

    Bid depth value:
        sum(bid_price_i * bid_volume_i)

    Ask depth value:
        sum(ask_price_i * ask_volume_i)

    Depth ratio:
        bid_depth_volume / ask_depth_volume

    Depth imbalance:
        (bid_depth_volume - ask_depth_volume)
        / total_depth_volume

    VWAP:
        sum(price_i * volume_i) / sum(volume_i)

    VWAP here represents a displayed-book
    volume-weighted quote, not executed-trade VWAP.
    """

    try:
        bids = _parse_levels(
            bid_prices,
            "bid_prices",
        )

        asks = _parse_levels(
            ask_prices,
            "ask_prices",
        )

        bid_qty = _parse_levels(
            bid_volumes,
            "bid_volumes",
            allow_zero=True,
        )

        ask_qty = _parse_levels(
            ask_volumes,
            "ask_volumes",
            allow_zero=True,
        )

    except ValueError as exc:
        return _invalid_result(str(exc))

    # Verify correct ordering of quoted prices.
    if not (bids[0] > bids[1] > bids[2]):
        return _invalid_result(
            "Bid prices must decrease from level 1 to 3."
        )

    if not (asks[0] < asks[1] < asks[2]):
        return _invalid_result(
            "Ask prices must increase from level 1 to 3."
        )

    if bids[0] > asks[0]:
        return _invalid_result(
            "Crossed order book: bid1 exceeds ask1."
        )

    # Avoid treating non-existent levels as liquidity.
    if any(
        not isfinite(price * volume)
        for price, volume in zip(bids, bid_qty)
    ) or any(
        not isfinite(price * volume)
        for price, volume in zip(asks, ask_qty)
    ):
        return _invalid_result(
            "Depth value exceeds finite numeric range."
        )

    bid_depth_volume = sum(bid_qty)
    ask_depth_volume = sum(ask_qty)

    total_depth_volume = (
        bid_depth_volume + ask_depth_volume
    )

    if not isfinite(total_depth_volume):
        return _invalid_result(
            "Total depth volume is not finite."
        )

    if total_depth_volume <= 0:
        return _invalid_result(
            "Order book has zero displayed volume."
        )

    bid_depth_value = sum(
        price * volume
        for price, volume in zip(bids, bid_qty)
    )

    ask_depth_value = sum(
        price * volume
        for price, volume in zip(asks, ask_qty)
    )

    total_depth_value = (
        bid_depth_value + ask_depth_value
    )

    if not isfinite(total_depth_value):
        return _invalid_result(
            "Total depth value is not finite."
        )

    # None when there is no displayed ask liquidity.
    depth_ratio = (
        bid_depth_volume / ask_depth_volume
        if ask_depth_volume > 0
        else None
    )

    depth_imbalance = (
        (bid_depth_volume - ask_depth_volume)
        / total_depth_volume
    )

    bid_vwap = (
        bid_depth_value / bid_depth_volume
        if bid_depth_volume > 0
        else None
    )

    ask_vwap = (
        ask_depth_value / ask_depth_volume
        if ask_depth_volume > 0
        else None
    )

    return DepthResult(
        bid_depth_volume=bid_depth_volume,
        ask_depth_volume=ask_depth_volume,
        total_depth_volume=total_depth_volume,
        bid_depth_value=bid_depth_value,
        ask_depth_value=ask_depth_value,
        total_depth_value=total_depth_value,
        depth_ratio=depth_ratio,
        depth_imbalance=depth_imbalance,
        bid_vwap=bid_vwap,
        ask_vwap=ask_vwap,
        is_valid=True,
    )


# ============================================================
# 5. DATAFRAME CALCULATION
# ============================================================

def calculate_depth_dataframe(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Calculate depth metrics for every snapshot.

    Required columns:
        bid1, bid2, bid3
        ask1, ask2, ask3
        bid_volume1, bid_volume2, bid_volume3
        ask_volume1, ask_volume2, ask_volume3

    Input DataFrame is not modified.
    """

    required_columns = (
        BID_PRICE_COLUMNS
        + ASK_PRICE_COLUMNS
        + BID_VOLUME_COLUMNS
        + ASK_VOLUME_COLUMNS
    )

    missing = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}"
        )

    output = df.copy()
    results = []

    for row in df[list(required_columns)].itertuples(
        index=False,
        name=None,
    ):
        result = calculate_depth(
            bid_prices=row[0:3],
            ask_prices=row[3:6],
            bid_volumes=row[6:9],
            ask_volumes=row[9:12],
        )

        results.append(result)

    fields = (
        "bid_depth_volume",
        "ask_depth_volume",
        "total_depth_volume",
        "bid_depth_value",
        "ask_depth_value",
        "total_depth_value",
        "depth_ratio",
        "depth_imbalance",
        "bid_vwap",
        "ask_vwap",
    )

    for field in fields:
        output[field] = [
            getattr(result, field)
            for result in results
        ]

    output["depth_valid"] = [
        result.is_valid for result in results
    ]

    output["depth_error"] = [
        result.error for result in results
    ]

    return output


# ============================================================
# 6. SELF-TEST
# ============================================================

if __name__ == "__main__":

    print("=" * 55)
    print("VN30 LIQUIDITY RADAR - DEPTH CHECK")
    print("=" * 55)

    result = calculate_depth(
        bid_prices=[100000, 99900, 99800],
        ask_prices=[100100, 100200, 100300],
        bid_volumes=[15000, 12000, 10000],
        ask_volumes=[8000, 7000, 5000],
    )

    assert result.is_valid, result.error

    print("Bid depth volume:", result.bid_depth_volume)
    print("Ask depth volume:", result.ask_depth_volume)

    print(
        "Bid depth value:",
        f"{result.bid_depth_value:,.0f} VND",
    )

    print(
        "Ask depth value:",
        f"{result.ask_depth_value:,.0f} VND",
    )

    print(
        "Depth ratio:",
        round(result.depth_ratio, 4),
    )

    print(
        "Depth imbalance:",
        round(result.depth_imbalance, 4),
    )

    print(
        "Bid book VWAP:",
        round(result.bid_vwap, 2),
    )

    print(
        "Ask book VWAP:",
        round(result.ask_vwap, 2),
    )

    assert result.bid_depth_volume == 37000
    assert result.ask_depth_volume == 20000
    assert result.bid_depth_value == 3696800000
    assert result.ask_depth_value == 2003700000

    # Missing or invalid prices
    invalid = calculate_depth(
        bid_prices=[100000, None, 99800],
        ask_prices=[100100, 100200, 100300],
        bid_volumes=[100, 100, 100],
        ask_volumes=[100, 100, 100],
    )

    assert not invalid.is_valid

    # Zero displayed depth
    empty = calculate_depth(
        bid_prices=[100000, 99900, 99800],
        ask_prices=[100100, 100200, 100300],
        bid_volumes=[0, 0, 0],
        ask_volumes=[0, 0, 0],
    )

    assert not empty.is_valid

    print("=" * 55)
    print("All depth checks passed.")

