
"""
VN30 LIQUIDITY RADAR
File: src/analytics/anomaly.py

Intraday liquidity anomaly detection using Z-score.

Features:
- Symbol-specific historical baselines
- Time-of-day buckets
- Multiple liquidity metrics
- Insufficient-history handling
- Zero-standard-deviation handling
- DataFrame batch evaluation

No market API connection required.

IMPORTANT:
Baselines must come from historical observations,
not from the current snapshot being evaluated.
"""

from dataclasses import dataclass
from datetime import datetime
from math import isfinite
from typing import Optional

import pandas as pd

from src.analytics.liquidity_score import (
    load_liquidity_config,
)


# ============================================================
# 1. CONSTANTS
# ============================================================

DEFAULT_METRICS = (
    "relative_spread_bps",
    "total_depth_value",
    "obi",
    "slippage_bps",
)

BASELINE_COLUMNS = (
    "symbol",
    "time_bucket",
    "metric",
    "baseline_mean",
    "baseline_std",
    "baseline_count",
    "trading_days",
)


# ============================================================
# 2. RESULT STRUCTURE
# ============================================================

@dataclass(frozen=True)
class AnomalyResult:
    symbol: str
    metric: str
    time_bucket: str

    observed_value: Optional[float]
    baseline_mean: Optional[float]
    baseline_std: Optional[float]

    zscore: Optional[float]
    absolute_zscore: Optional[float]

    severity: str
    status: str

    is_anomaly: bool
    is_valid: bool
    error: Optional[str] = None


# ============================================================
# 3. HELPERS
# ============================================================

def _safe_number(value) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None

    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None

    return number if isfinite(number) else None


def _normalize_symbol(symbol) -> str:
    if symbol is None:
        return ""

    return str(symbol).strip().upper()


def _get_anomaly_config(config=None) -> dict:
    if config is None:
        config = load_liquidity_config()

    if "anomaly" not in config:
        raise ValueError(
            "Missing anomaly configuration."
        )

    return config["anomaly"]


def get_time_bucket(
    timestamp,
    bucket_minutes: int = 15,
) -> str:
    """
    Convert a timestamp to an HH:MM time bucket.

    The timestamp must already represent
    the intended exchange-local time.

    Example:
        09:37 with 15-minute buckets -> 09:30

    For API data, normalize timestamps to
    Asia/Ho_Chi_Minh before calling this.
    """

    if (
        isinstance(bucket_minutes, bool)
        or not isinstance(bucket_minutes, int)
        or bucket_minutes < 1
        or 60 % bucket_minutes != 0
    ):
        raise ValueError(
            "bucket_minutes must be a positive "
            "integer divisor of 60."
        )

    parsed = pd.to_datetime(
        timestamp,
        errors="coerce",
    )

    if pd.isna(parsed):
        raise ValueError(
            f"Invalid timestamp: {timestamp}"
        )

    minute = (
        parsed.minute // bucket_minutes
    ) * bucket_minutes

    return f"{parsed.hour:02d}:{minute:02d}"


# ============================================================
# 4. BUILD HISTORICAL BASELINES
# ============================================================

def build_anomaly_baseline(
    historical_df: pd.DataFrame,
    *,
    config: Optional[dict] = None,
    metrics: Optional[tuple[str, ...]] = None,
) -> pd.DataFrame:
    """
    Build baselines by:
        symbol + time_bucket + metric

    The input should contain observations from
    completed historical trading sessions.

    Required columns:
        symbol
        timestamp
        selected metric columns

    One observation per symbol, trading day,
    time bucket and metric is used.

    Multiple snapshots inside one bucket are
    represented by their median, preventing
    fast-sampled periods from dominating.

    The caller is responsible for excluding
    the session currently being evaluated.
    """

    anomaly_cfg = _get_anomaly_config(config)

    baseline_cfg = anomaly_cfg["baseline"]

    bucket_minutes = int(
        baseline_cfg["time_bucket_minutes"]
    )

    selected_metrics = tuple(
        metrics
        if metrics is not None
        else anomaly_cfg.get(
            "monitored_metrics",
            DEFAULT_METRICS,
        )
    )

    required = (
        "symbol",
        "timestamp",
        *selected_metrics,
    )

    missing = [
        column
        for column in required
        if column not in historical_df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing historical columns: {missing}"
        )

    output = historical_df.copy()

    output["symbol"] = (
        output["symbol"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    output["_timestamp"] = pd.to_datetime(
        output["timestamp"],
        errors="coerce",
    )

    output = output[
        output["_timestamp"].notna()
        & output["symbol"].notna()
        & output["symbol"].ne("")
    ].copy()

    if output.empty:
        return pd.DataFrame(
            columns=BASELINE_COLUMNS
        )

    output["_trading_day"] = (
        output["_timestamp"].dt.date
    )

    output["time_bucket"] = (
        output["_timestamp"]
        .apply(
            lambda value: get_time_bucket(
                value,
                bucket_minutes,
            )
        )
    )

    records = []

    for metric in selected_metrics:
        temp = output[
            [
                "symbol",
                "_trading_day",
                "time_bucket",
                metric,
            ]
        ].copy()

        temp[metric] = pd.to_numeric(
            temp[metric],
            errors="coerce",
        )

        temp = temp[
            temp[metric].notna()
            & temp[metric].map(isfinite)
        ]

        if temp.empty:
            continue

        # One median observation per day/bucket.
        daily = (
            temp.groupby(
                [
                    "symbol",
                    "_trading_day",
                    "time_bucket",
                ],
                as_index=False,
            )[metric]
            .median()
        )

        grouped = daily.groupby(
            ["symbol", "time_bucket"]
        )[metric]

        stats = grouped.agg(
            baseline_mean="mean",
            baseline_std="std",
            baseline_count="count",
        ).reset_index()

        stats["metric"] = metric

        # One daily observation per group.
        stats["trading_days"] = (
            stats["baseline_count"]
        )

        records.append(stats)

    if not records:
        return pd.DataFrame(
            columns=BASELINE_COLUMNS
        )

    baseline = pd.concat(
        records,
        ignore_index=True,
    )

    return baseline[
        list(BASELINE_COLUMNS)
    ].sort_values(
        by=["symbol", "time_bucket", "metric"],
        kind="mergesort",
    ).reset_index(drop=True)


# ============================================================
# 5. EVALUATE ONE OBSERVATION
# ============================================================

def detect_anomaly(
    *,
    symbol: str,
    metric: str,
    timestamp,
    observed_value,
    baseline_mean,
    baseline_std,
    baseline_count,
    trading_days,
    config: Optional[dict] = None,
) -> AnomalyResult:
    """
    Compare one observation with its
    historical baseline.

    Missing or insufficient baseline:
        INSUFFICIENT_HISTORY

    Zero standard deviation:
        UNDEFINED_ZSCORE

    Invalid observed value:
        INVALID_OBSERVATION
    """

    anomaly_cfg = _get_anomaly_config(config)

    bucket_minutes = int(
        anomaly_cfg["baseline"][
            "time_bucket_minutes"
        ]
    )

    time_bucket = get_time_bucket(
        timestamp,
        bucket_minutes,
    )

    normalized_symbol = _normalize_symbol(symbol)

    observed = _safe_number(observed_value)
    mean = _safe_number(baseline_mean)
    std = _safe_number(baseline_std)
    count = _safe_number(baseline_count)
    days = _safe_number(trading_days)

    def make_result(
        *,
        zscore=None,
        severity="UNKNOWN",
        status="UNKNOWN",
        is_anomaly=False,
        is_valid=False,
        error=None,
    ):
        return AnomalyResult(
            symbol=normalized_symbol,
            metric=metric,
            time_bucket=time_bucket,
            observed_value=observed,
            baseline_mean=mean,
            baseline_std=std,
            zscore=zscore,
            absolute_zscore=(
                abs(zscore)
                if zscore is not None
                else None
            ),
            severity=severity,
            status=status,
            is_anomaly=is_anomaly,
            is_valid=is_valid,
            error=error,
        )

    if not normalized_symbol:
        return make_result(
            status="INVALID_SYMBOL",
            error="Symbol is missing.",
        )

    if observed is None:
        return make_result(
            status="INVALID_OBSERVATION",
            error="Observed value is invalid.",
        )

    baseline_cfg = anomaly_cfg["baseline"]

    min_count = int(
        baseline_cfg["minimum_observations"]
    )

    min_days = int(
        baseline_cfg["minimum_trading_days"]
    )

    if (
        mean is None
        or std is None
        or count is None
        or days is None
        or count < min_count
        or days < min_days
    ):
        return make_result(
            status="INSUFFICIENT_HISTORY",
            error="Historical baseline is insufficient.",
        )

    if std < 0:
        return make_result(
            status="INVALID_BASELINE",
            error="Baseline standard deviation is negative.",
        )

    if std == 0:
        return make_result(
            status="UNDEFINED_ZSCORE",
            error="Baseline standard deviation is zero.",
        )

    zscore = (observed - mean) / std

    if not isfinite(zscore):
        return make_result(
            status="INVALID_ZSCORE",
            error="Computed Z-score is not finite.",
        )

    abs_z = abs(zscore)

    warning = float(
        anomaly_cfg["zscore"][
            "warning_abs_at_least"
        ]
    )

    critical = float(
        anomaly_cfg["zscore"][
            "critical_abs_at_least"
        ]
    )

    if abs_z >= critical:
        severity = "CRITICAL"
    elif abs_z >= warning:
        severity = "WARNING"
    else:
        severity = "NORMAL"

    return make_result(
        zscore=zscore,
        severity=severity,
        status="EVALUATED",
        is_anomaly=severity in {
            "WARNING",
            "CRITICAL",
        },
        is_valid=True,
    )


# ============================================================
# 6. EVALUATE DATAFRAME
# ============================================================

def detect_anomalies_dataframe(
    snapshots_df: pd.DataFrame,
    baseline_df: pd.DataFrame,
    *,
    config: Optional[dict] = None,
    metrics: Optional[tuple[str, ...]] = None,
) -> pd.DataFrame:
    """
    Detect anomalies for every snapshot and metric.

    Output is in long format:
        one row per snapshot and metric.

    The input is not modified.
    """

    anomaly_cfg = _get_anomaly_config(config)

    selected_metrics = tuple(
        metrics
        if metrics is not None
        else anomaly_cfg.get(
            "monitored_metrics",
            DEFAULT_METRICS,
        )
    )

    required = [
        "symbol",
        "timestamp",
        *selected_metrics,
    ]

    missing = [
        column
        for column in required
        if column not in snapshots_df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing snapshot columns: {missing}"
        )

    missing_baseline = [
        column
        for column in BASELINE_COLUMNS
        if column not in baseline_df.columns
    ]

    if missing_baseline:
        raise ValueError(
            f"Missing baseline columns: {missing_baseline}"
        )

    output = snapshots_df.copy()

    output["symbol"] = (
        output["symbol"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    bucket_minutes = int(
        anomaly_cfg["baseline"][
            "time_bucket_minutes"
        ]
    )

    output["time_bucket"] = output[
        "timestamp"
    ].apply(
        lambda value: get_time_bucket(
            value,
            bucket_minutes,
        )
    )

    long_df = output.melt(
        id_vars=[
            column
            for column in output.columns
            if column not in selected_metrics
        ],
        value_vars=list(selected_metrics),
        var_name="metric",
        value_name="observed_value",
    )

    baseline = baseline_df.copy()

    baseline["symbol"] = (
        baseline["symbol"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    merged = long_df.merge(
        baseline,
        on=["symbol", "time_bucket", "metric"],
        how="left",
        validate="many_to_one",
    )

    results = []

    for row in merged.to_dict(orient="records"):
        result = detect_anomaly(
            symbol=row["symbol"],
            metric=row["metric"],
            timestamp=row["timestamp"],
            observed_value=row["observed_value"],
            baseline_mean=row.get(
                "baseline_mean"
            ),
            baseline_std=row.get(
                "baseline_std"
            ),
            baseline_count=row.get(
                "baseline_count"
            ),
            trading_days=row.get(
                "trading_days"
            ),
            config=config,
        )

        results.append(result)

    merged["anomaly_zscore"] = [
        result.zscore for result in results
    ]

    merged["anomaly_abs_zscore"] = [
        result.absolute_zscore
        for result in results
    ]

    merged["anomaly_severity"] = [
        result.severity for result in results
    ]

    merged["anomaly_status"] = [
        result.status for result in results
    ]

    merged["anomaly_is_anomaly"] = [
        result.is_anomaly for result in results
    ]

    merged["anomaly_is_valid"] = [
        result.is_valid for result in results
    ]

    merged["anomaly_error"] = [
        result.error for result in results
    ]

    return merged


# ============================================================
# 7. SELF-TEST
# ============================================================

if __name__ == "__main__":

    config = load_liquidity_config()

    # Build 25 completed historical sessions.
    history = []

    for day in range(1, 26):
        history.append(
            {
                "symbol": "FPT",
                "timestamp": (
                    f"2026-10-{day:02d} 09:30:00"
                ),
                "relative_spread_bps": 10 + day % 5,
                "total_depth_value": (
                    5000000000 + day * 100000000
                ),
                "obi": (day % 5 - 2) / 10,
                "slippage_bps": 4 + day % 4,
            }
        )

    historical_df = pd.DataFrame(history)

    baseline = build_anomaly_baseline(
        historical_df,
        config=config,
    )

    print("Baseline rows:", len(baseline))
    print(baseline.to_string(index=False))

    spread_baseline = baseline[
        baseline["metric"] == "relative_spread_bps"
    ].iloc[0]

    result = detect_anomaly(
        symbol="FPT",
        metric="relative_spread_bps",
        timestamp="2026-11-06 09:35:00",
        observed_value=30,
        baseline_mean=spread_baseline[
            "baseline_mean"
        ],
        baseline_std=spread_baseline[
            "baseline_std"
        ],
        baseline_count=spread_baseline[
            "baseline_count"
        ],
        trading_days=spread_baseline[
            "trading_days"
        ],
        config=config,
    )

    print("\nAnomaly result:", result)

    assert result.is_valid
    assert result.is_anomaly
    assert result.severity == "CRITICAL"
    assert result.zscore > 3

    print("\nAll anomaly checks passed.")
