from dataclasses import replace

import pytest

from src.finance.liquidity_score_v2 import (
    ScoreCalibrationV2,
    calculate_liquidity_score_v2,
)


@pytest.fixture
def calibration():
    return ScoreCalibrationV2()


@pytest.fixture
def metrics():
    return {
        "relative_spread_bps": 20.0,
        "total_depth_value": 10_000_000_000,
        "slippage_bps": 2.0,
        "slippage_fill_ratio": 1.0,
    }


def test_valid_liquidity_score(metrics):
    result = calculate_liquidity_score_v2(metrics)

    assert result.liquidity_is_valid == 1
    assert result.weight_coverage == 1.0
    assert 0 <= result.liquidity_score <= 100
    assert result.liquidity_label is not None
    assert result.error is None


def test_default_weights(calibration):
    assert calibration.spread_weight == 0.45
    assert calibration.depth_weight == 0.45
    assert calibration.execution_weight == 0.10

    assert (
        calibration.spread_weight
        + calibration.depth_weight
        + calibration.execution_weight
    ) == pytest.approx(1.0)


def test_weighted_score_formula(metrics):
    result = calculate_liquidity_score_v2(metrics)

    expected = (
        0.45 * result.spread_score
        + 0.45 * result.depth_score
        + 0.10 * result.slippage_score
    )

    assert result.liquidity_score == pytest.approx(
        expected,
        abs=0.0001,
    )


def test_lower_spread_improves_score(metrics):
    low = calculate_liquidity_score_v2({
        **metrics,
        "relative_spread_bps": 5,
    })

    high = calculate_liquidity_score_v2({
        **metrics,
        "relative_spread_bps": 50,
    })

    assert low.spread_score > high.spread_score
    assert low.liquidity_score > high.liquidity_score


def test_higher_depth_improves_score(metrics):
    low = calculate_liquidity_score_v2({
        **metrics,
        "total_depth_value": 100_000_000,
    })

    high = calculate_liquidity_score_v2({
        **metrics,
        "total_depth_value": 50_000_000_000,
    })

    assert high.depth_score > low.depth_score
    assert high.liquidity_score > low.liquidity_score


def test_higher_slippage_reduces_score(metrics):
    low = calculate_liquidity_score_v2({
        **metrics,
        "slippage_bps": 1,
    })

    high = calculate_liquidity_score_v2({
        **metrics,
        "slippage_bps": 8,
    })

    assert low.slippage_score > high.slippage_score
    assert low.liquidity_score > high.liquidity_score


def test_higher_fill_improves_score(metrics):
    partial = calculate_liquidity_score_v2({
        **metrics,
        "slippage_fill_ratio": 0.5,
    })

    full = calculate_liquidity_score_v2({
        **metrics,
        "slippage_fill_ratio": 1.0,
    })

    assert full.slippage_score > partial.slippage_score
    assert full.liquidity_score > partial.liquidity_score


def test_spread_p10_anchor(metrics, calibration):
    result = calculate_liquidity_score_v2({
        **metrics,
        "relative_spread_bps":
            calibration.spread_p10_bps,
    })

    assert result.spread_score == pytest.approx(90)


def test_spread_p90_anchor(metrics, calibration):
    result = calculate_liquidity_score_v2({
        **metrics,
        "relative_spread_bps":
            calibration.spread_p90_bps,
    })

    assert result.spread_score == pytest.approx(10)


def test_depth_p10_anchor(metrics, calibration):
    result = calculate_liquidity_score_v2({
        **metrics,
        "total_depth_value":
            calibration.depth_p10,
    })

    assert result.depth_score == pytest.approx(10)


def test_depth_p90_anchor(metrics, calibration):
    result = calculate_liquidity_score_v2({
        **metrics,
        "total_depth_value":
            calibration.depth_p90,
    })

    assert result.depth_score == pytest.approx(90)


def test_perfect_execution(metrics):
    result = calculate_liquidity_score_v2({
        **metrics,
        "slippage_bps": 0,
        "slippage_fill_ratio": 1,
    })

    assert result.slippage_score == pytest.approx(100)


def test_partial_execution(metrics):
    result = calculate_liquidity_score_v2({
        **metrics,
        "slippage_bps": 2,
        "slippage_fill_ratio": 0.5,
    })

    assert result.slippage_score == pytest.approx(40)


def test_zero_fill(metrics):
    result = calculate_liquidity_score_v2({
        **metrics,
        "slippage_bps": None,
        "slippage_fill_ratio": 0,
    })

    assert result.slippage_score == 0
    assert result.liquidity_is_valid == 1


def test_slippage_cap(metrics):
    result = calculate_liquidity_score_v2({
        **metrics,
        "slippage_bps": 20,
    })

    assert result.slippage_score == 0


@pytest.mark.parametrize(
    "field, coverage",
    [
        ("relative_spread_bps", 0.55),
        ("total_depth_value", 0.55),
        ("slippage_bps", 0.90),
        ("slippage_fill_ratio", 0.90),
    ],
)
def test_missing_component(metrics, field, coverage):
    metrics.pop(field)

    result = calculate_liquidity_score_v2(metrics)

    assert result.liquidity_is_valid == 0
    assert result.liquidity_score is None
    assert result.liquidity_label is None
    assert result.weight_coverage == pytest.approx(
        coverage
    )


@pytest.mark.parametrize(
    "field, value",
    [
        ("relative_spread_bps", -1),
        ("relative_spread_bps", float("nan")),
        ("relative_spread_bps", True),
        ("total_depth_value", -100),
        ("total_depth_value", float("inf")),
        ("slippage_bps", -1),
        ("slippage_fill_ratio", -0.1),
        ("slippage_fill_ratio", 1.1),
    ],
)
def test_invalid_input(metrics, field, value):
    metrics[field] = value

    result = calculate_liquidity_score_v2(metrics)

    assert result.liquidity_is_valid == 0
    assert result.liquidity_score is None
    assert result.error is not None


@pytest.mark.parametrize(
    "changes",
    [
        {"spread_weight": 0.60},
        {"depth_weight": -0.10},
        {"spread_p90_bps": 1},
        {"depth_p90": 1},
        {"slippage_cap_bps": 0},
    ],
)
def test_invalid_calibration(
    metrics,
    calibration,
    changes,
):
    invalid = replace(calibration, **changes)

    with pytest.raises(
        ValueError,
        match="Invalid V2 calibration",
    ):
        calculate_liquidity_score_v2(
            metrics,
            invalid,
        )


def test_high_liquidity_classification(metrics):
    result = calculate_liquidity_score_v2({
        **metrics,
        "relative_spread_bps": 0,
        "total_depth_value": 1_000_000_000_000,
        "slippage_bps": 0,
        "slippage_fill_ratio": 1,
    })

    assert result.liquidity_label == "VERY_HIGH"


def test_low_liquidity_classification(metrics):
    result = calculate_liquidity_score_v2({
        **metrics,
        "relative_spread_bps": 1000,
        "total_depth_value": 0,
        "slippage_bps": 20,
        "slippage_fill_ratio": 0,
    })

    assert result.liquidity_label == "VERY_LOW"


def test_extreme_values_remain_bounded(metrics):
    result = calculate_liquidity_score_v2({
        **metrics,
        "relative_spread_bps": 1e100,
        "total_depth_value": 1e100,
    })

    assert result.liquidity_is_valid == 1
    assert 0 <= result.liquidity_score <= 100
    assert 0 <= result.spread_score <= 100
    assert 0 <= result.depth_score <= 100


def test_obi_not_included_in_score(metrics):
    buy = calculate_liquidity_score_v2({
        **metrics,
        "obi": 0.9,
    })

    sell = calculate_liquidity_score_v2({
        **metrics,
        "obi": -0.9,
    })

    assert buy.liquidity_score == sell.liquidity_score


def test_alternative_weights(metrics, calibration):
    alternative = replace(
        calibration,
        spread_weight=0.30,
        depth_weight=0.60,
        execution_weight=0.10,
    )

    result = calculate_liquidity_score_v2(
        metrics,
        alternative,
    )

    expected = (
        0.30 * result.spread_score
        + 0.60 * result.depth_score
        + 0.10 * result.slippage_score
    )

    assert result.liquidity_score == pytest.approx(
        expected,
        abs=0.0001,
    )


def test_metrics_export(metrics):
    result = calculate_liquidity_score_v2(metrics)
    exported = result.as_metrics()

    assert set(exported) == {
        "liquidity_score",
        "liquidity_label",
        "spread_score",
        "depth_score",
        "slippage_score",
        "weight_coverage",
        "liquidity_is_valid",
    }

    assert exported["liquidity_score"] == (
        result.liquidity_score
    )


def test_deterministic_result(metrics):
    first = calculate_liquidity_score_v2(metrics)
    second = calculate_liquidity_score_v2(metrics)

    assert first == second
