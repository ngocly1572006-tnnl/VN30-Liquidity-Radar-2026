"""Experimental VN30 liquidity score (0–100), independent of the live collector.

Calibration is frozen to the observed pooled percentiles of 2026-11-19.
This is a prototype, not a validated trading signal. SSI price/volume units
must be independently verified before interpreting depth as VND.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite, log1p
from typing import Mapping, Optional


@dataclass(frozen=True)
class ScoreCalibration:
    spread_p10_bps: float = 10.6213
    spread_p90_bps: float = 37.1058
    depth_p10: float = 1_868_200_000.0
    depth_p90: float = 34_499_915_000.0
    # Slippage cap is provisional: P90=0, so no nonzero percentile-based scale exists.
    slippage_cap_bps: float = 10.0
    spread_weight: float = 0.45
    depth_weight: float = 0.45
    execution_weight: float = 0.10


@dataclass(frozen=True)
class LiquidityScoreResult:
    liquidity_score: Optional[float]
    liquidity_label: Optional[str]
    spread_score: Optional[float]
    depth_score: Optional[float]
    slippage_score: Optional[float]
    weight_coverage: float
    liquidity_is_valid: int
    error: Optional[str] = None

    def as_metrics(self) -> dict:
        """Keys compatible with the existing liquidity_metrics SQLite columns."""
        return {
            "liquidity_score": self.liquidity_score,
            "liquidity_label": self.liquidity_label,
            "spread_score": self.spread_score,
            "depth_score": self.depth_score,
            "slippage_score": self.slippage_score,
            "weight_coverage": self.weight_coverage,
            "liquidity_is_valid": self.liquidity_is_valid,
        }


def _finite_number(value: object) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (ValueError, TypeError, OverflowError):
        return None
    return result if isfinite(result) else None


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


def _label(score: float) -> str:
    if score >= 80:
        return "VERY_HIGH"
    if score >= 60:
        return "HIGH"
    if score >= 40:
        return "MODERATE"
    if score >= 20:
        return "LOW"
    return "VERY_LOW"


def calculate_liquidity_score(
    metrics: Mapping[str, object],
    calibration: ScoreCalibration = ScoreCalibration(),
) -> LiquidityScoreResult:
    """Calculate a conservative, provisional composite score.

    Spread: linear reversed P10–P90 normalization.
    Depth: log1p P10–P90 normalization (large book values are skewed).
    Execution: fill_ratio * (1 - clipped slippage/cap), on BUY 1000 shares.

    Missing components are NOT reweighted: score is invalid (None) unless all
    three are present. weight_coverage is the sum of available component weights.
    No database writes or collector imports occur here.
    """
    c = calibration
    weights = (c.spread_weight, c.depth_weight, c.execution_weight)
    if (not all(isfinite(w) and w >= 0 for w in weights)
            or abs(sum(weights) - 1.0) > 1e-9
            or not (0 <= c.spread_p10_bps < c.spread_p90_bps)
            or not (0 <= c.depth_p10 < c.depth_p90)
            or not isfinite(c.slippage_cap_bps) or c.slippage_cap_bps <= 0):
        raise ValueError("Invalid liquidity score calibration")

    spread = _finite_number(metrics.get("relative_spread_bps"))
    depth = _finite_number(metrics.get("total_depth_value"))
    slip = _finite_number(metrics.get("slippage_bps"))
    fill = _finite_number(metrics.get("slippage_fill_ratio"))

    spread_score = None
    if spread is not None and spread >= 0:
        spread_score = 100 * _clamp(
            (c.spread_p90_bps - spread) / (c.spread_p90_bps - c.spread_p10_bps)
        )

    depth_score = None
    if depth is not None and depth >= 0:
        depth_score = 100 * _clamp(
            (log1p(depth) - log1p(c.depth_p10)) /
            (log1p(c.depth_p90) - log1p(c.depth_p10))
        )

    execution_score = None
    if fill is not None and 0 <= fill <= 1:
        if fill == 0:
            # No fill means no executable liquidity; slippage can be undefined.
            execution_score = 0.0
        elif slip is not None and slip >= 0:
            execution_score = 100 * fill * (1 - _clamp(slip / c.slippage_cap_bps))

    components = (spread_score, depth_score, execution_score)
    coverage = sum(w for w, s in zip(weights, components) if s is not None)
    if coverage < 1 - 1e-9:
        missing = [name for name, value in zip(
            ("spread", "depth", "execution"), components
        ) if value is None]
        return LiquidityScoreResult(None, None, spread_score, depth_score,
                                    execution_score, round(coverage, 6), 0,
                                    "Missing/invalid: " + ", ".join(missing))

    score = sum(w * s for w, s in zip(weights, components))
    score = round(_clamp(score / 100) * 100, 4)
    return LiquidityScoreResult(score, _label(score), spread_score, depth_score,
                                execution_score, 1.0, 1)
