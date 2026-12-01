
"""
VN30 LIQUIDITY RADAR
File: tests/test_finance.py

Unit tests for the Finance Engine:
1. Bid-Ask Spread
2. Order Book Imbalance (OBI)
3. Order Book Depth
4. Foreign Investor Flow
5. Slippage Simulation

Run later from the project root:
    python -m pytest tests/test_finance.py -v

These tests use synthetic inputs.
No market API connection is required.
"""

import math

import pandas as pd
import pytest

from src.finance.spread import (
    calculate_spread,
    calculate_spread_dataframe,
)

from src.finance.obi import (
    calculate_obi,
    calculate_obi_dataframe,
    classify_obi,
)

from src.finance.depth import (
    calculate_depth,
    calculate_depth_dataframe,
)

from src.finance.foreign_flow import (
    calculate_foreign_flow,
    calculate_foreign_flow_dataframe,
)

from src.finance.slippage import (
    calculate_slippage,
    calculate_slippage_dataframe,
)


# ============================================================
# 1. SHARED TEST DATA
# ============================================================

@pytest.fixture
def order_book():
    """
    Valid synthetic three-level order book.

    Price unit: VND/share
    Volume unit: shares
    """

    return {
        "bid_prices": [100000, 99900, 99800],
        "ask_prices": [100100, 100200, 100300],
        "bid_volumes": [15000, 12000, 10000],
        "ask_volumes": [8000, 7000, 5000],
    }


@pytest.fixture
def sample_dataframe():
    """Two synthetic snapshots with matching schema."""

    return pd.DataFrame(
        [
            {
                "symbol": "FPT",
                "timestamp": "2026-11-06T09:15:00+07:00",
                "bid1": 100000,
                "bid2": 99900,
                "bid3": 99800,
                "ask1": 100100,
                "ask2": 100200,
                "ask3": 100300,
                "bid_volume1": 15000,
                "bid_volume2": 12000,
                "bid_volume3": 10000,
                "ask_volume1": 8000,
                "ask_volume2": 7000,
                "ask_volume3": 5000,
                "foreign_buy_volume": 120000,
                "foreign_sell_volume": 80000,
            },
            {
                "symbol": "HPG",
                "timestamp": "2026-11-06T09:15:00+07:00",
                "bid1": 25000,
                "bid2": 24950,
                "bid3": 24900,
                "ask1": 25050,
                "ask2": 25100,
                "ask3": 25150,
                "bid_volume1": 5000,
                "bid_volume2": 4000,
                "bid_volume3": 3000,
                "ask_volume1": 7000,
                "ask_volume2": 6000,
                "ask_volume3": 5000,
                "foreign_buy_volume": 30000,
                "foreign_sell_volume": 45000,
            },
        ]
    )


# ============================================================
# 2. SPREAD TESTS
# ============================================================

def test_spread_basic():
    result = calculate_spread(50000, 50100)

    assert result.is_valid
    assert result.mid_price == pytest.approx(50050)
    assert result.absolute_spread == pytest.approx(100)
    assert result.relative_spread == pytest.approx(
        100 / 50050 * 100
    )
    assert result.relative_spread_bps == pytest.approx(
        100 / 50050 * 10000
    )


def test_spread_locked_quote():
    result = calculate_spread(50000, 50000)

    assert result.is_valid
    assert result.absolute_spread == 0
    assert result.relative_spread == 0


@pytest.mark.parametrize(
    "bid,ask",
    [
        (None, 50100),
        (50000, None),
        (-100, 50100),
        (0, 50100),
        (float("nan"), 50100),
        (50000, float("inf")),
        (True, 50100),
        (50200, 50100),
    ],
)
def test_spread_invalid_quotes(bid, ask):
    result = calculate_spread(bid, ask)

    assert not result.is_valid
    assert result.absolute_spread is None
    assert result.error is not None


def test_spread_dataframe(sample_dataframe):
    original = sample_dataframe.copy(deep=True)

    result = calculate_spread_dataframe(sample_dataframe)

    assert len(result) == 2
    assert result["spread_valid"].all()
    assert result.loc[0, "absolute_spread"] == 100
    assert result.loc[1, "absolute_spread"] == 50

    pd.testing.assert_frame_equal(
        sample_dataframe,
        original,
    )


def test_spread_dataframe_missing_column():
    df = pd.DataFrame({"bid1": [50000]})

    with pytest.raises(ValueError):
        calculate_spread_dataframe(df)


# ============================================================
# 3. OBI TESTS
# ============================================================

def test_obi_basic(order_book):
    result = calculate_obi(
        bid_volumes=order_book["bid_volumes"],
        ask_volumes=order_book["ask_volumes"],
    )

    assert result.is_valid
    assert result.total_bid_volume == 37000
    assert result.total_ask_volume == 20000
    assert result.total_depth_volume == 57000

    assert result.obi == pytest.approx(
        (37000 - 20000) / 57000
    )

    assert result.bid_share == pytest.approx(
        37000 / 57000
    )

    assert result.ask_share == pytest.approx(
        20000 / 57000
    )

    assert result.pressure == "BUY_DOMINANT"


def test_obi_weighted():
    result = calculate_obi(
        bid_volumes=[100, 200, 300],
        ask_volumes=[300, 200, 100],
        weights=[3, 2, 1],
    )

    assert result.is_valid
    assert result.obi == pytest.approx(0)

    # Weighted bids = 100*3 + 200*2 + 300*1 = 1000
    # Weighted asks = 300*3 + 200*2 + 100*1 = 1400
    assert result.weighted_obi == pytest.approx(
        (1000 - 1400) / 2400
    )


def test_obi_balanced():
    result = calculate_obi(
        [100, 100, 100],
        [100, 100, 100],
    )

    assert result.is_valid
    assert result.obi == 0
    assert result.pressure == "BALANCED"


def test_obi_sell_dominant():
    result = calculate_obi(
        [100, 100, 100],
        [500, 500, 500],
    )

    assert result.is_valid
    assert result.obi < 0
    assert result.pressure == "SELL_DOMINANT"


def test_obi_zero_depth():
    result = calculate_obi(
        [0, 0, 0],
        [0, 0, 0],
    )

    assert not result.is_valid
    assert result.obi is None
    assert result.pressure == "UNKNOWN"


@pytest.mark.parametrize(
    "bad_volumes",
    [
        [100, -1, 100],
        [100, None, 100],
        [100, float("nan"), 100],
        [100, float("inf"), 100],
        [100, 200],
    ],
)
def test_obi_invalid_volume(bad_volumes):
    result = calculate_obi(
        bad_volumes,
        [100, 100, 100],
    )

    assert not result.is_valid


def test_obi_invalid_weights():
    with pytest.raises(ValueError):
        calculate_obi(
            [100, 100, 100],
            [100, 100, 100],
            weights=[0, 0, 0],
        )


def test_obi_classification():
    assert classify_obi(0.3) == "BUY_DOMINANT"
    assert classify_obi(-0.3) == "SELL_DOMINANT"
    assert classify_obi(0.0) == "BALANCED"
    assert classify_obi(None) == "UNKNOWN"


def test_obi_dataframe(sample_dataframe):
    result = calculate_obi_dataframe(sample_dataframe)

    assert len(result) == 2
    assert result["obi_valid"].all()
    assert result.loc[0, "obi"] > 0
    assert result.loc[1, "obi"] < 0


# ============================================================
# 4. DEPTH TESTS
# ============================================================

def test_depth_basic(order_book):
    result = calculate_depth(**order_book)

    assert result.is_valid

    assert result.bid_depth_volume == 37000
    assert result.ask_depth_volume == 20000
    assert result.total_depth_volume == 57000

    expected_bid_value = (
        100000 * 15000
        + 99900 * 12000
        + 99800 * 10000
    )

    expected_ask_value = (
        100100 * 8000
        + 100200 * 7000
        + 100300 * 5000
    )

    assert result.bid_depth_value == pytest.approx(
        expected_bid_value
    )

    assert result.ask_depth_value == pytest.approx(
        expected_ask_value
    )

    assert result.total_depth_value == pytest.approx(
        expected_bid_value + expected_ask_value
    )

    assert result.depth_ratio == pytest.approx(
        37000 / 20000
    )

    assert result.depth_imbalance == pytest.approx(
        17000 / 57000
    )

    assert result.bid_vwap == pytest.approx(
        expected_bid_value / 37000
    )

    assert result.ask_vwap == pytest.approx(
        expected_ask_value / 20000
    )


def test_depth_invalid_price_order(order_book):
    invalid_book = {
        **order_book,
        "bid_prices": [99800, 99900, 100000],
    }

    result = calculate_depth(**invalid_book)

    assert not result.is_valid
    assert result.error is not None


def test_depth_crossed_book(order_book):
    invalid_book = {
        **order_book,
        "bid_prices": [100200, 100000, 99900],
    }

    result = calculate_depth(**invalid_book)

    assert not result.is_valid


def test_depth_zero_volume(order_book):
    result = calculate_depth(
        bid_prices=order_book["bid_prices"],
        ask_prices=order_book["ask_prices"],
        bid_volumes=[0, 0, 0],
        ask_volumes=[0, 0, 0],
    )

    assert not result.is_valid
    assert result.total_depth_volume is None


def test_depth_dataframe(sample_dataframe):
    result = calculate_depth_dataframe(sample_dataframe)

    assert len(result) == 2
    assert result["depth_valid"].all()
    assert result.loc[0, "bid_depth_volume"] == 37000
    assert result.loc[0, "ask_depth_volume"] == 20000


def test_depth_dataframe_missing_columns():
    df = pd.DataFrame({"symbol": ["FPT"]})

    with pytest.raises(ValueError):
        calculate_depth_dataframe(df)


# ============================================================
# 5. FOREIGN FLOW TESTS
# ============================================================

def test_foreign_net_buy():
    result = calculate_foreign_flow(
        foreign_buy_volume=120000,
        foreign_sell_volume=80000,
    )

    assert result.is_valid
    assert result.foreign_total_volume == 200000
    assert result.foreign_net_volume == 40000
    assert result.foreign_net_ratio == pytest.approx(20)
    assert result.foreign_flow_status == "NET_BUY"


def test_foreign_net_sell():
    result = calculate_foreign_flow(50000, 90000)

    assert result.is_valid
    assert result.foreign_net_volume == -40000
    assert result.foreign_flow_status == "NET_SELL"


def test_foreign_neutral():
    result = calculate_foreign_flow(10000, 10000)

    assert result.is_valid
    assert result.foreign_net_volume == 0
    assert result.foreign_net_ratio == 0
    assert result.foreign_flow_status == "NEUTRAL"


def test_foreign_no_activity():
    result = calculate_foreign_flow(0, 0)

    assert result.is_valid
    assert result.foreign_net_volume == 0
    assert result.foreign_net_ratio is None
    assert result.foreign_flow_status == "NO_ACTIVITY"


@pytest.mark.parametrize(
    "buy,sell",
    [
        (-100, 200),
        (100, -200),
        (None, 200),
        (100, float("nan")),
        (float("inf"), 200),
        (True, 100),
    ],
)
def test_foreign_invalid_volumes(buy, sell):
    result = calculate_foreign_flow(buy, sell)

    assert not result.is_valid
    assert result.foreign_net_volume is None


def test_foreign_dataframe(sample_dataframe):
    result = calculate_foreign_flow_dataframe(
        sample_dataframe
    )

    assert len(result) == 2
    assert result["foreign_flow_valid"].all()

    assert result.loc[0, "foreign_net_volume"] == 40000
    assert result.loc[1, "foreign_net_volume"] == -15000


# ============================================================
# 6. SLIPPAGE TESTS
# ============================================================

def test_slippage_buy():
    result = calculate_slippage(
        side="BUY",
        order_volume=2000,
        bid_prices=[99900, 99800, 99700],
        ask_prices=[100000, 100100, 100200],
        bid_volumes=[1500, 2000, 3000],
        ask_volumes=[1000, 1500, 2000],
    )

    assert result.is_valid
    assert result.fully_filled
    assert result.filled_volume == 2000
    assert result.unfilled_volume == 0
    assert result.fill_ratio == pytest.approx(1)

    assert result.average_execution_price == pytest.approx(
        100050
    )

    assert result.slippage_bps == pytest.approx(5)
    assert result.levels_consumed == 2
    assert len(result.fills) == 2


def test_slippage_sell():
    result = calculate_slippage(
        side="SELL",
        order_volume=2000,
        bid_prices=[99900, 99800, 99700],
        ask_prices=[100000, 100100, 100200],
        bid_volumes=[1500, 2000, 3000],
        ask_volumes=[1000, 1500, 2000],
    )

    assert result.is_valid
    assert result.fully_filled

    assert result.average_execution_price == pytest.approx(
        99875
    )

    expected_bps = (
        (99900 - 99875) / 99900 * 10000
    )

    assert result.slippage_bps == pytest.approx(
        expected_bps
    )


def test_slippage_partial_fill():
    result = calculate_slippage(
        side="BUY",
        order_volume=6000,
        bid_prices=[99900, 99800, 99700],
        ask_prices=[100000, 100100, 100200],
        bid_volumes=[1500, 2000, 3000],
        ask_volumes=[1000, 1500, 2000],
    )

    assert result.is_valid
    assert not result.fully_filled
    assert result.filled_volume == 4500
    assert result.unfilled_volume == 1500
    assert result.fill_ratio == pytest.approx(0.75)
    assert result.levels_consumed == 3


def test_slippage_zero_liquidity():
    result = calculate_slippage(
        side="BUY",
        order_volume=1000,
        bid_prices=[99900, 99800, 99700],
        ask_prices=[100000, 100100, 100200],
        bid_volumes=[1000, 1000, 1000],
        ask_volumes=[0, 0, 0],
    )

    assert result.is_valid
    assert not result.fully_filled
    assert result.filled_volume == 0
    assert result.slippage_bps is None


def test_slippage_invalid_order():
    result = calculate_slippage(
        side="BUY",
        order_volume=-100,
        bid_prices=[99900, 99800, 99700],
        ask_prices=[100000, 100100, 100200],
        bid_volumes=[1000, 1000, 1000],
        ask_volumes=[1000, 1000, 1000],
    )

    assert not result.is_valid


def test_slippage_invalid_side():
    result = calculate_slippage(
        side="HOLD",
        order_volume=1000,
        bid_prices=[99900, 99800, 99700],
        ask_prices=[100000, 100100, 100200],
        bid_volumes=[1000, 1000, 1000],
        ask_volumes=[1000, 1000, 1000],
    )

    assert not result.is_valid


def test_slippage_dataframe(sample_dataframe):
    result = calculate_slippage_dataframe(
        sample_dataframe,
        side="BUY",
        order_volume=1000,
    )

    assert len(result) == 2
    assert result["slippage_is_valid"].all()
    assert result["slippage_fully_filled"].all()
    assert (
        result["slippage_side"] == "BUY"
    ).all()


# ============================================================
# 7. CROSS-MODULE CONSISTENCY
# ============================================================

def test_obi_equals_depth_imbalance(order_book):
    """
    Standard OBI and volume-based depth imbalance
    must agree for the same three-level snapshot.
    """

    obi = calculate_obi(
        order_book["bid_volumes"],
        order_book["ask_volumes"],
    )

    depth = calculate_depth(**order_book)

    assert obi.is_valid
    assert depth.is_valid

    assert obi.obi == pytest.approx(
        depth.depth_imbalance
    )


def test_spread_and_slippage_best_quote():
    """
    For an order fully filled at level 1,
    slippage relative to that best quote is zero.
    This does not mean bid-ask spread is zero.
    """

    spread = calculate_spread(
        bid1=99900,
        ask1=100000,
    )

    slippage = calculate_slippage(
        side="BUY",
        order_volume=500,
        bid_prices=[99900, 99800, 99700],
        ask_prices=[100000, 100100, 100200],
        bid_volumes=[1000, 1000, 1000],
        ask_volumes=[1000, 1000, 1000],
    )

    assert spread.is_valid
    assert slippage.is_valid

    assert spread.absolute_spread == 100
    assert slippage.slippage_bps == pytest.approx(0)


def test_finance_pipeline_dataframe(sample_dataframe):
    """
    Verify that all five Finance Engine modules
    can operate sequentially on the same schema.
    """

    df = sample_dataframe.copy(deep=True)

    df = calculate_spread_dataframe(df)
    df = calculate_obi_dataframe(df)
    df = calculate_depth_dataframe(df)
    df = calculate_foreign_flow_dataframe(df)
    df = calculate_slippage_dataframe(
        df,
        side="BUY",
        order_volume=1000,
    )

    assert len(df) == 2

    expected_columns = [
        "absolute_spread",
        "relative_spread_bps",
        "obi",
        "weighted_obi",
        "total_depth_value",
        "foreign_net_volume",
        "slippage_bps",
    ]

    for column in expected_columns:
        assert column in df.columns

    assert df["spread_valid"].all()
    assert df["obi_valid"].all()
    assert df["depth_valid"].all()
    assert df["foreign_flow_valid"].all()
    assert df["slippage_is_valid"].all()
