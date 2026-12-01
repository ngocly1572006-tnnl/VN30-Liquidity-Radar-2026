
"""
VN30 LIQUIDITY RADAR
Module: src/finance/slippage.py

Simulate marketable order execution against
the three best displayed order-book levels.

Supports:
- BUY / SELL orders
- Partial fills
- Volume-weighted execution price
- Estimated slippage (VND, %, bps)
- DataFrame batch calculations
- DEMO and normalized NEO API data

Assumptions:
- Prices are VND/share
- Volumes are shares
- Orders consume displayed liquidity in price order
- No fees, taxes, latency or queue dynamics
- This is a static order-book stress simulation,
  NOT an actual order execution or trading API.
"""

from dataclasses import dataclass
from math import isfinite
from typing import Optional, Sequence

import pandas as pd


BOOK_LEVELS = 3

BID_PRICE_COLUMNS = ("bid1", "bid2", "bid3")
ASK_PRICE_COLUMNS = ("ask1", "ask2", "ask3")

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
# 1. RESULT STRUCTURES
# ============================================================

@dataclass(frozen=True)
class FillLevel:
    level: int
    price: float
    filled_volume: float
    filled_value: float


@dataclass(frozen=True)
class SlippageResult:
    side: str
    requested_volume: Optional[float]
    filled_volume: Optional[float]
    unfilled_volume: Optional[float]
    fill_ratio: Optional[float]

    best_price: Optional[float]
    average_execution_price: Optional[float]
    worst_execution_price: Optional[float]

    executed_value: Optional[float]

    slippage_vnd_per_share: Optional[float]
    slippage_percent: Optional[float]
    slippage_bps: Optional[float]

    levels_consumed: int
    fills: tuple[FillLevel, ...]

    fully_filled: bool
    is_valid: bool
    error: Optional[str] = None


# ============================================================
# 2. VALIDATION
# ============================================================

def _number(value, allow_zero=False) -> Optional[float]:
    """Parse a finite non-negative or positive number."""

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
    """Require exactly three valid levels."""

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
        _number(value, allow_zero=allow_zero)
        for value in items
    )

    if any(value is None for value in parsed):
        raise ValueError(
            f"{name} contains an invalid value."
        )

    return parsed


def _invalid_result(
    side: str,
    requested_volume,
    error: str,
) -> SlippageResult:
    return SlippageResult(
        side=side,
        requested_volume=requested_volume,
        filled_volume=None,
        unfilled_volume=None,
        fill_ratio=None,
        best_price=None,
        average_execution_price=None,
        worst_execution_price=None,
        executed_value=None,
        slippage_vnd_per_share=None,
        slippage_percent=None,
        slippage_bps=None,
        levels_consumed=0,
        fills=(),
        fully_filled=False,
        is_valid=False,
        error=error,
    )


# ============================================================
# 3. SLIPPAGE SIMULATION
# ============================================================

def calculate_slippage(
    side: str,
    order_volume,
    bid_prices: Sequence,
    ask_prices: Sequence,
    bid_volumes: Sequence,
    ask_volumes: Sequence,
) -> SlippageResult:
    """
    Simulate a marketable BUY or SELL order.

    BUY consumes ask liquidity from ask1 to ask3.
    SELL consumes bid liquidity from bid1 to bid3.

    Slippage is measured relative to the best
    executable quote on the chosen side.

    BUY slippage:
        (average_execution_price - ask1) / ask1

    SELL slippage:
        (bid1 - average_execution_price) / bid1

    Slippage is non-negative for a correctly
    ordered static book.

    If liquidity is insufficient, calculate
    slippage only for the filled portion and
    explicitly report the unfilled portion.
    """

    normalized_side = (
        str(side).strip().upper()
        if side is not None
        else ""
    )

    if normalized_side not in {"BUY", "SELL"}:
        return _invalid_result(
            normalized_side,
            None,
            "side must be BUY or SELL.",
        )

    requested = _number(order_volume)

    if requested is None:
        return _invalid_result(
            normalized_side,
            None,
            "order_volume must be positive and finite.",
        )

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
        return _invalid_result(
            normalized_side,
            requested,
            str(exc),
        )

    # Consistent with depth.py validation.
    if not (bids[0] > bids[1] > bids[2]):
        return _invalid_result(
            normalized_side,
            requested,
            "Bid prices must decrease from level 1 to 3.",
        )

    if not (asks[0] < asks[1] < asks[2]):
        return _invalid_result(
            normalized_side,
            requested,
            "Ask prices must increase from level 1 to 3.",
        )

    if bids[0] > asks[0]:
        return _invalid_result(
            normalized_side,
            requested,
            "Crossed order book: bid1 exceeds ask1.",
        )

    if normalized_side == "BUY":
        prices = asks
        volumes = ask_qty
    else:
        prices = bids
        volumes = bid_qty

    # Reference quote at level 1.
    best_price = prices[0]

    remaining = requested
    filled = 0.0
    executed_value = 0.0
    fills = []

    for level, (price, available) in enumerate(
        zip(prices, volumes),
        start=1,
    ):
        if remaining <= 0:
            break

        if available <= 0:
            continue

        take = min(remaining, available)

        if take <= 0:
            continue

        value = price * take

        if not isfinite(value):
            return _invalid_result(
                normalized_side,
                requested,
                "Execution value exceeds finite range.",
            )

        fills.append(
            FillLevel(
                level=level,
                price=price,
                filled_volume=take,
                filled_value=value,
            )
        )

        filled += take
        executed_value += value
        remaining = max(0.0, requested - filled)

        if not (
            isfinite(filled)
            and isfinite(executed_value)
        ):
            return _invalid_result(
                normalized_side,
                requested,
                "Execution totals exceed finite range.",
            )

    fill_ratio = min(1.0, filled / requested)

    # No displayed liquidity on the executable side.
    if filled <= 0:
        return SlippageResult(
            side=normalized_side,
            requested_volume=requested,
            filled_volume=0.0,
            unfilled_volume=requested,
            fill_ratio=0.0,
            best_price=best_price,
            average_execution_price=None,
            worst_execution_price=None,
            executed_value=0.0,
            slippage_vnd_per_share=None,
            slippage_percent=None,
            slippage_bps=None,
            levels_consumed=0,
            fills=(),
            fully_filled=False,
            is_valid=True,
            error=None,
        )

    average_price = executed_value / filled
    worst_price = fills[-1].price

    if normalized_side == "BUY":
        slippage_vnd = average_price - best_price
    else:
        slippage_vnd = best_price - average_price

    # Protect against insignificant floating-point noise.
    slippage_vnd = max(0.0, slippage_vnd)

    slippage_percent = (
        slippage_vnd / best_price * 100
    )

    slippage_bps = (
        slippage_vnd / best_price * 10000
    )

    # Tolerance for floating-point volume arithmetic.
    fully_filled = remaining <= max(
        1e-9,
        requested * 1e-12,
    )

    return SlippageResult(
        side=normalized_side,
        requested_volume=requested,
        filled_volume=filled,
        unfilled_volume=remaining,
        fill_ratio=fill_ratio,
        best_price=best_price,
        average_execution_price=average_price,
        worst_execution_price=worst_price,
        executed_value=executed_value,
        slippage_vnd_per_share=slippage_vnd,
        slippage_percent=slippage_percent,
        slippage_bps=slippage_bps,
        levels_consumed=len(fills),
        fills=tuple(fills),
        fully_filled=fully_filled,
        is_valid=True,
    )


# ============================================================
# 4. DATAFRAME CALCULATION
# ============================================================

def calculate_slippage_dataframe(
    df: pd.DataFrame,
    side: str = "BUY",
    order_volume: float = 1000,
) -> pd.DataFrame:
    """
    Simulate the same order size for every snapshot.

    Each row is evaluated independently.

    This does not simulate sequential orders
    consuming liquidity across multiple rows.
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

    if str(side).strip().upper() not in {"BUY", "SELL"}:
        raise ValueError("side must be BUY or SELL.")

    if _number(order_volume) is None:
        raise ValueError(
            "order_volume must be positive and finite."
        )

    output = df.copy()
    results = []

    for row in df[list(required_columns)].itertuples(
        index=False,
        name=None,
    ):
        result = calculate_slippage(
            side=side,
            order_volume=order_volume,
            bid_prices=row[0:3],
            ask_prices=row[3:6],
            bid_volumes=row[6:9],
            ask_volumes=row[9:12],
        )
        results.append(result)

    fields = (
        "requested_volume",
        "filled_volume",
        "unfilled_volume",
        "fill_ratio",
        "best_price",
        "average_execution_price",
        "worst_execution_price",
        "executed_value",
        "slippage_vnd_per_share",
        "slippage_percent",
        "slippage_bps",
        "levels_consumed",
        "fully_filled",
        "is_valid",
        "error",
    )

    for field in fields:
        column = (
            field
            if field.startswith("slippage_")
            else f"slippage_{field}"
        )

        output[column] = [
            getattr(result, field)
            for result in results
        ]

        # Backward compatibility
        if field.startswith("slippage_"):
            output[f"slippage_{field}"] = output[column]

    output["slippage_side"] = [
        result.side for result in results
    ]

    return output


# ============================================================
# 5. SELF-TEST
# ============================================================

if __name__ == "__main__":

    print("=" * 60)
    print("VN30 LIQUIDITY RADAR - SLIPPAGE CHECK")
    print("=" * 60)

    bids = [99900, 99800, 99700]
    asks = [100000, 100100, 100200]

    bid_qty = [1500, 2000, 3000]
    ask_qty = [1000, 1500, 2000]

    # BUY: 1000 at 100000, 1000 at 100100
    buy = calculate_slippage(
        side="BUY",
        order_volume=2000,
        bid_prices=bids,
        ask_prices=asks,
        bid_volumes=bid_qty,
        ask_volumes=ask_qty,
    )

    assert buy.is_valid
    assert buy.fully_filled
    assert buy.filled_volume == 2000
    assert buy.average_execution_price == 100050
    assert abs(buy.slippage_bps - 5) < 1e-9

    print("BUY order: 2,000 shares")
    print("Average price:", buy.average_execution_price)
    print("Slippage (bps):", buy.slippage_bps)
    print("Fill ratio:", buy.fill_ratio)

    # SELL: 1500 at 99900, 500 at 99800
    sell = calculate_slippage(
        side="SELL",
        order_volume=2000,
        bid_prices=bids,
        ask_prices=asks,
        bid_volumes=bid_qty,
        ask_volumes=ask_qty,
    )

    assert sell.is_valid
    assert sell.fully_filled
    assert sell.average_execution_price == 99875

    # BUY exceeds available 3-level ask depth.
    large_buy = calculate_slippage(
        side="BUY",
        order_volume=6000,
        bid_prices=bids,
        ask_prices=asks,
        bid_volumes=bid_qty,
        ask_volumes=ask_qty,
    )

    assert large_buy.is_valid
    assert not large_buy.fully_filled
    assert large_buy.filled_volume == 4500
    assert large_buy.unfilled_volume == 1500
    assert large_buy.fill_ratio == 0.75

    # Invalid volume.
    invalid = calculate_slippage(
        side="BUY",
        order_volume=-100,
        bid_prices=bids,
        ask_prices=asks,
        bid_volumes=bid_qty,
        ask_volumes=ask_qty,
    )

    assert not invalid.is_valid

    # No executable ask liquidity.
    empty = calculate_slippage(
        side="BUY",
        order_volume=1000,
        bid_prices=bids,
        ask_prices=asks,
        bid_volumes=bid_qty,
        ask_volumes=[0, 0, 0],
    )

    assert empty.is_valid
    assert empty.filled_volume == 0
    assert empty.slippage_bps is None

    print("=" * 60)
    print("All slippage checks passed.")
