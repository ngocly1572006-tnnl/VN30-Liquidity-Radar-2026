"""Experimental soft-tail VN30 liquidity score V2; no database writes.

P10/P90 anchor scores near 90/10 (spread) and 10/90 (depth).
Calibration and weights match V1; labels remain provisional.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import exp, isfinite, log, log1p
from typing import Mapping, Optional


@dataclass(frozen=True)
class ScoreCalibrationV2:
    spread_p10_bps: float = 10.6213
    spread_p90_bps: float = 37.1058
    depth_p10: float = 1_868_200_000.0
    depth_p90: float = 34_499_915_000.0
    slippage_cap_bps: float = 10.0
    spread_weight: float = 0.45
    depth_weight: float = 0.45
    execution_weight: float = 0.10


@dataclass(frozen=True)
class LiquidityScoreV2Result:
    liquidity_score: Optional[float]
    liquidity_label: Optional[str]
    spread_score: Optional[float]
    depth_score: Optional[float]
    slippage_score: Optional[float]
    weight_coverage: float
    liquidity_is_valid: int
    error: Optional[str] = None

    def as_metrics(self) -> dict:
        return {key: getattr(self, key) for key in (
            'liquidity_score', 'liquidity_label', 'spread_score', 'depth_score',
            'slippage_score', 'weight_coverage', 'liquidity_is_valid')}


def _number(value: object) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return result if isfinite(result) else None


def _sigmoid(z: float) -> float:
    if z >= 0:
        return 1.0 / (1.0 + exp(-z))
    e = exp(z)
    return e / (1.0 + e)


def _soft_score(value: float, p10: float, p90: float, higher_better: bool) -> float:
    # At P10 and P90 scores are ~10 and ~90 (reverse for spread).
    mid = (p10 + p90) / 2.0
    z = (value - mid) * (2.0 * log(9.0) / (p90 - p10))
    return 100.0 * _sigmoid(z if higher_better else -z)


def _label(score: float) -> str:
    if score >= 80:
        return 'VERY_HIGH'
    if score >= 60:
        return 'HIGH'
    if score >= 40:
        return 'MODERATE'
    if score >= 20:
        return 'LOW'
    return 'VERY_LOW'


def calculate_liquidity_score_v2(
    metrics: Mapping[str, object],
    calibration: ScoreCalibrationV2 = ScoreCalibrationV2(),
) -> LiquidityScoreV2Result:
    c = calibration
    weights = (c.spread_weight, c.depth_weight, c.execution_weight)
    if (not all(isfinite(w) and w >= 0 for w in weights)
            or abs(sum(weights) - 1.0) > 1e-9
            or not (0 <= c.spread_p10_bps < c.spread_p90_bps)
            or not (0 <= c.depth_p10 < c.depth_p90)
            or not isfinite(c.slippage_cap_bps) or c.slippage_cap_bps <= 0):
        raise ValueError('Invalid V2 calibration')

    spread = _number(metrics.get('relative_spread_bps'))
    depth = _number(metrics.get('total_depth_value'))
    slip = _number(metrics.get('slippage_bps'))
    fill = _number(metrics.get('slippage_fill_ratio'))

    s = (_soft_score(spread, c.spread_p10_bps, c.spread_p90_bps, False)
         if spread is not None and spread >= 0 else None)
    d = (_soft_score(log1p(depth), log1p(c.depth_p10), log1p(c.depth_p90), True)
         if depth is not None and depth >= 0 else None)
    e = None
    if fill is not None and 0 <= fill <= 1:
        if fill == 0:
            e = 0.0
        elif slip is not None and slip >= 0:
            e = 100.0 * fill * (1.0 - min(1.0, slip / c.slippage_cap_bps))

    scores = (s, d, e)
    coverage = sum(w for w, value in zip(weights, scores) if value is not None)
    if coverage < 1 - 1e-9:
        missing = [name for name, value in zip(('spread', 'depth', 'execution'), scores)
                   if value is None]
        return LiquidityScoreV2Result(None, None, s, d, e, round(coverage, 6), 0,
                                      'Missing/invalid: ' + ', '.join(missing))
    total = round(sum(w * value for w, value in zip(weights, scores)), 4)
    return LiquidityScoreV2Result(total, _label(total), s, d, e, 1.0, 1)
