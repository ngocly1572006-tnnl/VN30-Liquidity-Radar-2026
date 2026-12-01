
"""
VN30 LIQUIDITY RADAR
Module: src/finance/obi.py

Order Book Imbalance (OBI) calculation.

Supported:
- DEMO market snapshots
- Normalized VPBankS NEO API snapshots
- 3-level order book
- Optional weighted OBI
- Single snapshot and pandas DataFrame

All volume values must use the same unit.
"""

from dataclasses import dataclass
from math import isfinite
from typing import Optional, Sequence

import pandas as pd


# ============================================================
# 1. CONSTANTS
# ============================================================

BOOK_LEVELS = 3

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

# More importance for levels closer to the best quote.
DEFAULT_WEIGHTS = (3.0, 2.0, 1.0)


# ============================================================
# 2. RESULT STRUCTURE
# ============================================================

@dataclass(frozen=True)
class OBIResult:
    total_bid_volume: Optional[float]
    total_ask_volume: Optional[float]
    total_depth_volume: Optional[float]

    obi: Optional[float]
    weighted_obi: Optional[float]

    bid_share: Optional[float]
    ask_share: Optional[float]

    pressure: str
    is_valid: bool
    error: Optional[str] = None


# ============================================================
# 3. VALIDATION HELPERS
# ============================================================

def _parse_volume(value) -> Optional[float]:
    """
    Parse a non-negative, finite volume.

    Zero is valid for an individual book level.
    Negative values, NaN and infinity are invalid.
    """

    if value is None or isinstance(value, bool):
        return None

    try:
        volume = float(value)
    except (TypeError, ValueError, OverflowError):
        return None

    if not isfinite(volume) or volume < 0:
        return None

    return volume


def _parse_volumes(
    values: Sequence,
    name: str,
) -> tuple[float, ...]:
    """
    Require exactly three valid volume values.
    """

    if isinstance(values, (str, bytes)):
        raise ValueError(
            f"{name} must contain exactly 3 numeric volumes."
        )

    try:
        items = tuple(values)
    except TypeError as exc:
        raise ValueError(
            f"{name} must be a sequence of volumes."
        ) from exc

    if len(items) != BOOK_LEVELS:
        raise ValueError(
            f"{name} must contain exactly 3 volumes."
        )

    parsed = tuple(_parse_volume(v) for v in items)

    if any(v is None for v in parsed):
        raise ValueError(
            f"{name} contains a missing or invalid volume."
        )

    return parsed


def _validate_weights(
    weights: Sequence,
) -> tuple[float, ...]:
    """
    Weights must be finite, non-negative,
    and contain at least one positive value.
    """

    if isinstance(weights, (str, bytes)):
        raise ValueError("Invalid OBI weights.")

    try:
        items = tuple(weights)
    except TypeError as exc:
        raise ValueError(
            "Weights must be a numeric sequence."
        ) from exc

    if len(items) != BOOK_LEVELS:
        raise ValueError(
            "Exactly 3 weights are required."
        )

    parsed = []

    for value in items:
        weight = _parse_volume(value)

        if weight is None:
            raise ValueError(
                "Weights must be finite and non-negative."
            )

        parsed.append(weight)

    if sum(parsed) <= 0:
        raise ValueError(
            "At least one weight must be positive."
        )

    return tuple(parsed)


# ============================================================
# 4. CLASSIFY ORDER BOOK PRESSURE
# ============================================================

def classify_obi(
    obi: Optional[float],
    threshold: float = 0.2,
) -> str:
    """
    Classify displayed order-book imbalance.

    OBI >= +threshold: BUY_DOMINANT
    OBI <= -threshold: SELL_DOMINANT
    Otherwise: BALANCED

    Threshold is configurable and illustrative,
    not a validated trading signal.
    """

    if (
        isinstance(threshold, bool)
        or not isinstance(threshold, (int, float))
        or not isfinite(threshold)
        or threshold <= 0
        or threshold > 1
    ):
        raise ValueError(
            "threshold must be between 0 and 1."
        )

    if obi is None:
        return "UNKNOWN"

    try:
        value = float(obi)
    except (TypeError, ValueError, OverflowError):
        return "UNKNOWN"

    if not isfinite(value) or not -1 <= value <= 1:
        return "UNKNOWN"

    if value >= threshold:
        return "BUY_DOMINANT"

    if value <= -threshold:
        return "SELL_DOMINANT"

    return "BALANCED"


# ============================================================
# 5. CALCULATE OBI
# ============================================================

def calculate_obi(
    bid_volumes: Sequence,
    ask_volumes: Sequence,
    weights: Sequence = DEFAULT_WEIGHTS,
    pressure_threshold: float = 0.2,
) -> OBIResult:
    """
    Calculate OBI using three levels of the order book.

    Standard OBI:
        (total_bid - total_ask)
        / (total_bid + total_ask)

    Weighted OBI:
        (weighted_bid - weighted_ask)
        / (weighted_bid + weighted_ask)

    Both OBI values range from -1 to +1.

    If total displayed volume is zero,
    OBI is undefined, not zero.
    """

    # Configuration errors should fail explicitly.
    validated_weights = _validate_weights(weights)

    # Validate classification threshold as well.
    classify_obi(0.0, pressure_threshold)

    try:
        bids = _parse_volumes(
            bid_volumes,
            "bid_volumes",
        )

        asks = _parse_volumes(
            ask_volumes,
            "ask_volumes",
        )

    except ValueError as exc:
        return OBIResult(
            total_bid_volume=None,
            total_ask_volume=None,
            total_depth_volume=None,
            obi=None,
            weighted_obi=None,
            bid_share=None,
            ask_share=None,
            pressure="UNKNOWN",
            is_valid=False,
            error=str(exc),
        )

    total_bid = sum(bids)
    total_ask = sum(asks)
    total_depth = total_bid + total_ask

    if total_depth <= 0:
        return OBIResult(
            total_bid_volume=total_bid,
            total_ask_volume=total_ask,
            total_depth_volume=total_depth,
            obi=None,
            weighted_obi=None,
            bid_share=None,
            ask_share=None,
            pressure="UNKNOWN",
            is_valid=False,
            error="Order book has zero displayed volume.",
        )

    obi = (total_bid - total_ask) / total_depth

    weighted_bid = sum(
        volume * weight
        for volume, weight in zip(
            bids,
            validated_weights,
        )
    )

    weighted_ask = sum(
        volume * weight
        for volume, weight in zip(
            asks,
            validated_weights,
        )
    )

    weighted_depth = weighted_bid + weighted_ask

    weighted_obi = (
        (weighted_bid - weighted_ask) / weighted_depth
        if weighted_depth > 0
        else None
    )

    bid_share = total_bid / total_depth
    ask_share = total_ask / total_depth

    pressure = classify_obi(
        obi,
        threshold=pressure_threshold,
    )

    return OBIResult(
        total_bid_volume=total_bid,
        total_ask_volume=total_ask,
        total_depth_volume=total_depth,
        obi=obi,
        weighted_obi=weighted_obi,
        bid_share=bid_share,
        ask_share=ask_share,
        pressure=pressure,
        is_valid=True,
    )


# ============================================================
# 6. CALCULATE OBI FOR DATAFRAME
# ============================================================

def calculate_obi_dataframe(
    df: pd.DataFrame,
    weights: Sequence = DEFAULT_WEIGHTS,
    pressure_threshold: float = 0.2,
) -> pd.DataFrame:
    """
    Add OBI metrics to a DataFrame.

    Expected columns:
        bid_volume1, bid_volume2, bid_volume3
        ask_volume1, ask_volume2, ask_volume3

    The input DataFrame is not modified.
    """

    required_columns = (
        BID_VOLUME_COLUMNS + ASK_VOLUME_COLUMNS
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

    # Validate configuration even for empty DataFrames.
    _validate_weights(weights)
    classify_obi(0.0, pressure_threshold)

    output = df.copy()

    results = []

    for row in df[list(required_columns)].itertuples(
        index=False,
        name=None,
    ):
        result = calculate_obi(
            bid_volumes=row[:BOOK_LEVELS],
            ask_volumes=row[BOOK_LEVELS:],
            weights=weights,
            pressure_threshold=pressure_threshold,
        )

        results.append(result)

    output["total_bid_volume"] = [
        r.total_bid_volume for r in results
    ]

    output["total_ask_volume"] = [
        r.total_ask_volume for r in results
    ]

    output["total_depth_volume"] = [
        r.total_depth_volume for r in results
    ]

    output["obi"] = [
        r.obi for r in results
    ]

    output["weighted_obi"] = [
        r.weighted_obi for r in results
    ]

    output["bid_share"] = [
        r.bid_share for r in results
    ]

    output["ask_share"] = [
        r.ask_share for r in results
    ]

    output["obi_pressure"] = [
        r.pressure for r in results
    ]

    output["obi_valid"] = [
        r.is_valid for r in results
    ]

    output["obi_error"] = [
        r.error for r in results
    ]

    return output


# ============================================================
# 7. SELF-TEST
# ============================================================

if __name__ == "__main__":

    print("=" * 55)
    print("VN30 LIQUIDITY RADAR - OBI CHECK")
    print("=" * 55)

    example = calculate_obi(
        bid_volumes=[15000, 12000, 10000],
        ask_volumes=[8000, 7000, 5000],
    )

    print("Total bid:", example.total_bid_volume)
    print("Total ask:", example.total_ask_volume)
    print("Total depth:", example.total_depth_volume)
    print("OBI:", round(example.obi, 4))
    print(
        "Weighted OBI:",
        round(example.weighted_obi, 4),
    )
    print("Pressure:", example.pressure)

    assert example.is_valid
    assert example.total_bid_volume == 37000
    assert example.total_ask_volume == 20000
    assert abs(
        example.obi - (17000 / 57000)
    ) < 1e-12

    # Balanced book
    balanced = calculate_obi(
        [100, 100, 100],
        [100, 100, 100],
    )
    assert balanced.obi == 0
    assert balanced.pressure == "BALANCED"

    # Sell-dominant book
    selling = calculate_obi(
        [100, 100, 100],
        [500, 500, 500],
    )
    assert selling.obi < 0
    assert selling.pressure == "SELL_DOMINANT"

    # Invalid volume
    invalid = calculate_obi(
        [100, -20, 50],
        [100, 100, 100],
    )
    assert not invalid.is_valid

    # Zero-depth book
    empty = calculate_obi(
        [0, 0, 0],
        [0, 0, 0],
    )
    assert not empty.is_valid
    assert empty.obi is None

    print("=" * 55)
    print("All OBI checks passed.")
