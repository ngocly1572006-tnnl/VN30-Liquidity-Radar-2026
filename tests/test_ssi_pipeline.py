from math import isclose

from ssi_pipeline import (
    make_snapshot,
    calculate_metrics,
    SSIPipeline,
)
from src.data.repository import get_latest_liquidity_data


def quote():
    q = {
        "symbol": "FPT",
        "timestamp": "2026-11-18T09:30:00+07:00",
    }

    for i, price in enumerate(
        (100000, 99900, 99800), 1
    ):
        q[f"bid{i}"] = price
        q[f"bid_volume{i}"] = 1000

    for i, price in enumerate(
        (100100, 100200, 100300), 1
    ):
        q[f"ask{i}"] = price
        q[f"ask_volume{i}"] = 1000

    return q


def test_valid_book_and_metrics():
    snap = make_snapshot(quote())

    assert snap is not None
    assert snap["data_source"] == "SSI"

    metrics = calculate_metrics(
        snap,
        enable_experimental_score=True,
    )

    assert metrics["relative_spread_bps"] > 0
    assert metrics["total_depth_volume"] == 6000
    assert metrics["liquidity_is_valid"] == 1
    assert metrics["weight_coverage"] == 1
    assert 0 <= metrics["liquidity_score"] <= 100


def test_liquidity_score_formula():
    snap = make_snapshot(quote())

    metrics = calculate_metrics(
        snap,
        enable_experimental_score=True,
    )

    expected = (
        0.45 * metrics["spread_score"]
        + 0.45 * metrics["depth_score"]
        + 0.10 * metrics["slippage_score"]
    )

    assert isclose(
        metrics["liquidity_score"],
        expected,
        abs_tol=0.0002,
    )


def test_score_disabled():
    snap = make_snapshot(quote())

    metrics = calculate_metrics(
        snap,
        enable_experimental_score=False,
    )

    assert metrics["liquidity_score"] is None
    assert metrics["liquidity_label"] is None
    assert metrics["liquidity_is_valid"] == 0
    assert metrics["weight_coverage"] == 0


def test_missing_book_is_skipped():
    q = quote()
    del q["ask3"]

    assert make_snapshot(q) is None


def test_crossed_book_is_rejected():
    q = quote()
    q["bid1"] = 100200

    assert make_snapshot(q) is None


def test_negative_volume_is_rejected():
    q = quote()
    q["bid_volume1"] = -1000

    assert make_snapshot(q) is None


def test_zero_depth_is_rejected():
    q = quote()

    for i in range(1, 4):
        q[f"bid_volume{i}"] = 0
        q[f"ask_volume{i}"] = 0

    assert make_snapshot(q) is None


def test_price_multiplier():
    snap = make_snapshot(
        quote(),
        multiplier=2.0,
    )

    assert snap is not None
    assert snap["bid1"] == 200000
    assert snap["ask1"] == 200200


def test_sqlite_round_trip(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    monkeypatch.setenv(
        "SSI_ENABLE_EXPERIMENTAL_SCORE", "1"
    )

    db = tmp_path / "ssi_test.sqlite"

    pipeline = SSIPipeline(
        database_path=db,
        price_multiplier=1.0,
    )

    pipeline.handle_event(
        "trade",
        {"symbol": "FPT"},
    )

    pipeline.handle_event(
        "quote",
        quote(),
    )

    assert pipeline.stats["saved"] == 1
    assert pipeline.stats["other_events"] == 1

    result = get_latest_liquidity_data(
        database_path=db,
    )

    assert len(result) == 1
    assert result.iloc[0]["data_source"] == "SSI"
    assert result.iloc[0]["relative_spread_bps"] > 0
    assert result.iloc[0]["liquidity_is_valid"] == 1
