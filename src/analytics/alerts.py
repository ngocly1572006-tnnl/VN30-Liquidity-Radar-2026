
"""
VN30 LIQUIDITY RADAR
File: src/analytics/alerts.py

Liquidity monitoring alert engine.

Supports:
- Bid-ask spread alerts
- Order book depth alerts
- OBI pressure alerts
- Foreign investor flow alerts
- Simulated slippage alerts
- Intraday Z-score anomaly alerts
- Snapshot freshness checks
- Alert deduplication with cooldown

No API connection required.

IMPORTANT:
Alerts describe liquidity conditions.
They are NOT buy/sell recommendations.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from math import isfinite
from typing import Optional
from zoneinfo import ZoneInfo

import pandas as pd

from src.analytics.liquidity_score import (
    load_liquidity_config,
)


# ============================================================
# 1. CONSTANTS
# ============================================================

VIETNAM_TZ = ZoneInfo("Asia/Ho_Chi_Minh")

SEVERITY_ORDER = {
    "INFO": 1,
    "WARNING": 2,
    "CRITICAL": 3,
}

ALERT_RULES = {
    "SPREAD_WIDENING": "spread_widening",
    "DEPTH_DETERIORATION": "depth_deterioration",
    "ORDER_BOOK_IMBALANCE": "order_book_imbalance",
    "FOREIGN_FLOW_IMBALANCE": "foreign_flow_imbalance",
    "SLIPPAGE_STRESS": "slippage_stress",
    "INTRADAY_ANOMALY": "intraday_anomaly",
}


# ============================================================
# 2. ALERT STRUCTURE
# ============================================================

@dataclass(frozen=True)
class LiquidityAlert:
    symbol: str
    timestamp: datetime

    rule: str
    severity: str

    metric: str
    value: Optional[float]
    threshold: Optional[float]

    title: str
    message: str

    alert_key: str
    data_source: str = "UNKNOWN"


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


def _parse_timestamp(value) -> Optional[datetime]:
    """
    Parse timestamp to timezone-aware datetime.

    Naive timestamps are interpreted as
    Asia/Ho_Chi_Minh exchange-local time.
    """

    if value is None:
        return None

    try:
        parsed = pd.to_datetime(
            value,
            errors="coerce",
        )
    except (TypeError, ValueError, OverflowError):
        return None

    if pd.isna(parsed):
        return None

    if parsed.tzinfo is None:
        return parsed.to_pydatetime().replace(
            tzinfo=VIETNAM_TZ
        )

    return parsed.to_pydatetime().astimezone(
        VIETNAM_TZ
    )


def _normalize_symbol(value) -> str:
    if value is None:
        return ""

    return str(value).strip().upper()


def _is_enabled(config: dict, rule: str) -> bool:
    alerts_cfg = config.get("alerts", {})

    if not alerts_cfg.get("enabled", True):
        return False

    rule_name = ALERT_RULES.get(rule)

    if rule_name is None:
        return False

    return alerts_cfg.get(
        "rules", {}
    ).get(rule_name, False) is True


def _make_alert(
    *,
    symbol: str,
    timestamp: datetime,
    rule: str,
    severity: str,
    metric: str,
    value: Optional[float],
    threshold: Optional[float],
    title: str,
    message: str,
    data_source: str,
    direction: str = "",
) -> LiquidityAlert:

    # Direction separates buy-side and sell-side
    # pressure alerts for deduplication.
    key_parts = [symbol, rule, direction]

    alert_key = ":".join(
        part for part in key_parts if part
    )

    return LiquidityAlert(
        symbol=symbol,
        timestamp=timestamp,
        rule=rule,
        severity=severity,
        metric=metric,
        value=value,
        threshold=threshold,
        title=title,
        message=message,
        alert_key=alert_key,
        data_source=data_source,
    )


# ============================================================
# 4. SNAPSHOT VALIDATION
# ============================================================

def _validate_snapshot(
    snapshot: dict,
    config: dict,
    now: Optional[datetime],
) -> tuple[bool, str, Optional[datetime]]:
    """
    Check symbol, timestamp and freshness.

    A stale or invalid snapshot does not generate
    market-condition alerts.
    """

    symbol = _normalize_symbol(
        snapshot.get("symbol")
    )

    if not symbol:
        return False, "INVALID_SYMBOL", None

    timestamp = _parse_timestamp(
        snapshot.get("timestamp")
    )

    if timestamp is None:
        return False, "INVALID_TIMESTAMP", None

    quality = config.get(
        "alerts", {}
    ).get("data_quality", {})

    if quality.get(
        "require_valid_snapshot", True
    ):
        # If an upstream snapshot_valid flag is
        # supplied, it must explicitly be True.
        if (
            "snapshot_valid" in snapshot
            and snapshot["snapshot_valid"] is not True
        ):
            return False, "INVALID_SNAPSHOT", timestamp

    if now is not None:
        current_time = _parse_timestamp(now)

        if current_time is None:
            raise ValueError(
                "now must be a valid timestamp."
            )

        age_seconds = (
            current_time - timestamp
        ).total_seconds()

        maximum_age = float(
            quality.get(
                "maximum_snapshot_age_seconds",
                30,
            )
        )

        if age_seconds < 0:
            return (
                False,
                "FUTURE_TIMESTAMP",
                timestamp,
            )

        if age_seconds > maximum_age:
            return False, "STALE_DATA", timestamp

    return True, "VALID", timestamp


# ============================================================
# 5. SPREAD ALERT
# ============================================================

def _check_spread(
    snapshot: dict,
    config: dict,
    symbol: str,
    timestamp: datetime,
    source: str,
) -> list[LiquidityAlert]:

    if not _is_enabled(
        config, "SPREAD_WIDENING"
    ):
        return []

    if snapshot.get("spread_valid") is not True:
        return []

    value = _safe_number(
        snapshot.get("relative_spread_bps")
    )

    if value is None or value < 0:
        return []

    cfg = config["spread"]["alerts"]

    if not cfg.get("enabled", True):
        return []

    warning = float(
        cfg["warning_above_bps"]
    )
    critical = float(
        cfg["critical_above_bps"]
    )

    if value > critical:
        severity = "CRITICAL"
        threshold = critical
    elif value > warning:
        severity = "WARNING"
        threshold = warning
    else:
        return []

    return [
        _make_alert(
            symbol=symbol,
            timestamp=timestamp,
            rule="SPREAD_WIDENING",
            severity=severity,
            metric="relative_spread_bps",
            value=value,
            threshold=threshold,
            title=f"{symbol} - Spread widening",
            message=(
                f"Bid-ask spread is {value:.2f} bps, "
                f"above {threshold:.2f} bps."
            ),
            data_source=source,
        )
    ]


# ============================================================
# 6. DEPTH ALERT
# ============================================================

def _check_depth(
    snapshot: dict,
    config: dict,
    symbol: str,
    timestamp: datetime,
    source: str,
) -> list[LiquidityAlert]:

    if not _is_enabled(
        config, "DEPTH_DETERIORATION"
    ):
        return []

    if snapshot.get("depth_valid") is not True:
        return []

    value = _safe_number(
        snapshot.get("total_depth_value")
    )

    if value is None or value < 0:
        return []

    cfg = config["depth"]["alerts"]

    if not cfg.get("enabled", True):
        return []

    warning = float(
        cfg["warning_below_vnd"]
    )

    if value == 0 and cfg.get(
        "critical_at_zero", True
    ):
        severity = "CRITICAL"
        threshold = 0.0
    elif value < warning:
        severity = "WARNING"
        threshold = warning
    else:
        return []

    return [
        _make_alert(
            symbol=symbol,
            timestamp=timestamp,
            rule="DEPTH_DETERIORATION",
            severity=severity,
            metric="total_depth_value",
            value=value,
            threshold=threshold,
            title=f"{symbol} - Low order book depth",
            message=(
                f"Displayed depth is {value:,.0f} VND."
            ),
            data_source=source,
        )
    ]


# ============================================================
# 7. ORDER BOOK IMBALANCE ALERT
# ============================================================

def _check_obi(
    snapshot: dict,
    config: dict,
    symbol: str,
    timestamp: datetime,
    source: str,
) -> list[LiquidityAlert]:

    if not _is_enabled(
        config, "ORDER_BOOK_IMBALANCE"
    ):
        return []

    if snapshot.get("obi_valid") is not True:
        return []

    value = _safe_number(
        snapshot.get("obi")
    )

    if value is None or not -1 <= value <= 1:
        return []

    cfg = config["obi"]["alerts"]

    if not cfg.get("enabled", True):
        return []

    warning = float(
        cfg["warning_abs_above"]
    )
    critical = float(
        cfg["critical_abs_above"]
    )

    if abs(value) > critical:
        severity = "CRITICAL"
        threshold = critical
    elif abs(value) > warning:
        severity = "WARNING"
        threshold = warning
    else:
        return []

    direction = (
        "BUY_PRESSURE"
        if value > 0
        else "SELL_PRESSURE"
    )

    return [
        _make_alert(
            symbol=symbol,
            timestamp=timestamp,
            rule="ORDER_BOOK_IMBALANCE",
            severity=severity,
            metric="obi",
            value=value,
            threshold=threshold,
            title=f"{symbol} - {direction}",
            message=(
                f"Order book imbalance is {value:.3f}."
            ),
            data_source=source,
            direction=direction,
        )
    ]


# ============================================================
# 8. FOREIGN FLOW ALERT
# ============================================================

def _check_foreign_flow(
    snapshot: dict,
    config: dict,
    symbol: str,
    timestamp: datetime,
    source: str,
) -> list[LiquidityAlert]:

    if not _is_enabled(
        config, "FOREIGN_FLOW_IMBALANCE"
    ):
        return []

    if snapshot.get(
        "foreign_flow_valid"
    ) is not True:
        return []

    ratio = _safe_number(
        snapshot.get("foreign_net_ratio")
    )

    total_volume = _safe_number(
        snapshot.get("foreign_total_volume")
    )

    if (
        ratio is None
        or total_volume is None
        or not -100 <= ratio <= 100
    ):
        return []

    cfg = config["foreign_flow"]["alerts"]

    if not cfg.get("enabled", True):
        return []

    minimum_volume = float(
        cfg["minimum_total_volume"]
    )

    if total_volume < minimum_volume:
        return []

    warning = float(
        cfg["warning_abs_above_percent"]
    )
    critical = float(
        cfg["critical_abs_above_percent"]
    )

    if abs(ratio) > critical:
        severity = "CRITICAL"
        threshold = critical
    elif abs(ratio) > warning:
        severity = "WARNING"
        threshold = warning
    else:
        return []

    direction = (
        "NET_BUY"
        if ratio > 0
        else "NET_SELL"
    )

    return [
        _make_alert(
            symbol=symbol,
            timestamp=timestamp,
            rule="FOREIGN_FLOW_IMBALANCE",
            severity=severity,
            metric="foreign_net_ratio",
            value=ratio,
            threshold=threshold,
            title=f"{symbol} - Foreign {direction}",
            message=(
                f"Foreign net ratio is {ratio:.2f}%."
            ),
            data_source=source,
            direction=direction,
        )
    ]


# ============================================================
# 9. SLIPPAGE ALERT
# ============================================================

def _check_slippage(
    snapshot: dict,
    config: dict,
    symbol: str,
    timestamp: datetime,
    source: str,
) -> list[LiquidityAlert]:

    if not _is_enabled(
        config, "SLIPPAGE_STRESS"
    ):
        return []

    if snapshot.get(
        "slippage_is_valid"
    ) is not True:
        return []

    cfg = config["slippage"]["alerts"]

    if not cfg.get("enabled", True):
        return []

    alerts = []

    if (
        cfg.get("partial_fill_warning", True)
        and snapshot.get(
            "slippage_fully_filled"
        ) is False
    ):
        fill_ratio = _safe_number(
            snapshot.get("slippage_fill_ratio")
        )

        alerts.append(
            _make_alert(
                symbol=symbol,
                timestamp=timestamp,
                rule="SLIPPAGE_STRESS",
                severity="WARNING",
                metric="slippage_fill_ratio",
                value=fill_ratio,
                threshold=1.0,
                title=(
                    f"{symbol} - Insufficient book liquidity"
                ),
                message=(
                    "Simulated order cannot be "
                    "fully filled within three levels."
                ),
                data_source=source,
                direction="PARTIAL_FILL",
            )
        )

    value = _safe_number(
        snapshot.get("slippage_bps")
    )

    if value is None or value < 0:
        return alerts

    warning = float(
        cfg["warning_above_bps"]
    )
    critical = float(
        cfg["critical_above_bps"]
    )

    if value > critical:
        severity = "CRITICAL"
        threshold = critical
    elif value > warning:
        severity = "WARNING"
        threshold = warning
    else:
        return alerts

    alerts.append(
        _make_alert(
            symbol=symbol,
            timestamp=timestamp,
            rule="SLIPPAGE_STRESS",
            severity=severity,
            metric="slippage_bps",
            value=value,
            threshold=threshold,
            title=f"{symbol} - High simulated slippage",
            message=(
                f"Estimated slippage is {value:.2f} bps."
            ),
            data_source=source,
            direction="HIGH_SLIPPAGE",
        )
    )

    return alerts


# ============================================================
# 10. INTRADAY ANOMALY ALERT
# ============================================================

def _check_anomaly(
    snapshot: dict,
    config: dict,
    symbol: str,
    timestamp: datetime,
    source: str,
) -> list[LiquidityAlert]:
    """
    Expects anomaly results attached to the
    snapshot using these optional fields:

        anomaly_metric
        anomaly_zscore
        anomaly_severity
        anomaly_is_valid

    A snapshot may contain one anomaly metric.
    For multiple metrics, call the anomaly
    alert builder separately for each result.
    """

    if not _is_enabled(
        config, "INTRADAY_ANOMALY"
    ):
        return []

    if snapshot.get(
        "anomaly_is_valid"
    ) is not True:
        return []

    severity = snapshot.get(
        "anomaly_severity"
    )

    if severity not in {"WARNING", "CRITICAL"}:
        return []

    metric = str(
        snapshot.get("anomaly_metric", "")
    ).strip()

    zscore = _safe_number(
        snapshot.get("anomaly_zscore")
    )

    if not metric or zscore is None:
        return []

    threshold = float(
        config["anomaly"]["zscore"][
            "critical_abs_at_least"
            if severity == "CRITICAL"
            else "warning_abs_at_least"
        ]
    )

    direction = (
        "ABOVE_BASELINE"
        if zscore > 0
        else "BELOW_BASELINE"
    )

    return [
        _make_alert(
            symbol=symbol,
            timestamp=timestamp,
            rule="INTRADAY_ANOMALY",
            severity=severity,
            metric=metric,
            value=zscore,
            threshold=threshold,
            title=f"{symbol} - Abnormal {metric}",
            message=(
                f"{metric} Z-score is {zscore:.2f} "
                f"({direction})."
            ),
            data_source=source,
            direction=f"{metric}:{direction}",
        )
    ]


# ============================================================
# 11. MAIN ALERT BUILDER
# ============================================================

def generate_liquidity_alerts(
    snapshot: dict,
    *,
    config: Optional[dict] = None,
    now: Optional[datetime] = None,
) -> list[LiquidityAlert]:
    """
    Generate alerts for one normalized snapshot.

    The caller can pass now to enforce freshness.
    If now is None, freshness is not checked,
    which is useful for historical backtesting.

    For live operation, ALWAYS supply now.
    """

    if config is None:
        config = load_liquidity_config()

    if not config.get(
        "alerts", {}
    ).get("enabled", True):
        return []

    valid, _, timestamp = _validate_snapshot(
        snapshot,
        config,
        now,
    )

    if not valid or timestamp is None:
        return []

    symbol = _normalize_symbol(
        snapshot.get("symbol")
    )

    source = str(
        snapshot.get("data_source", "UNKNOWN")
    )

    checks = (
        _check_spread,
        _check_depth,
        _check_obi,
        _check_foreign_flow,
        _check_slippage,
        _check_anomaly,
    )

    alerts = []

    for check in checks:
        alerts.extend(
            check(
                snapshot,
                config,
                symbol,
                timestamp,
                source,
            )
        )

    return sorted(
        alerts,
        key=lambda alert: (
            -SEVERITY_ORDER.get(
                alert.severity, 0
            ),
            alert.symbol,
            alert.rule,
        ),
    )


# ============================================================
# 12. ALERT DEDUPLICATION
# ============================================================

def deduplicate_alerts(
    alerts: list[LiquidityAlert],
    *,
    previous_alert_times: Optional[dict] = None,
    config: Optional[dict] = None,
) -> tuple[list[LiquidityAlert], dict]:
    """
    Suppress repeated alerts within a cooldown.

    previous_alert_times:
        {alert_key: last_emitted_datetime}

    The returned dictionary should be persisted
    by the caller between processing cycles.

    This function does not use a global cache.
    """

    if config is None:
        config = load_liquidity_config()

    state = dict(previous_alert_times or {})

    dedup_cfg = config.get(
        "alerts", {}
    ).get("deduplication", {})

    if not dedup_cfg.get("enabled", True):
        return list(alerts), state

    cooldown = timedelta(
        seconds=float(
            dedup_cfg.get(
                "cooldown_seconds",
                300,
            )
        )
    )

    emitted = []

    # Process chronologically to avoid comparing
    # earlier events against future events.
    ordered = sorted(
        alerts,
        key=lambda alert: alert.timestamp,
    )

    for alert in ordered:
        key = alert.alert_key

        previous = state.get(key)

        if previous is not None:
            previous_time = _parse_timestamp(
                previous
            )

            if previous_time is not None:
                elapsed = (
                    alert.timestamp - previous_time
                )

                if timedelta(0) <= elapsed < cooldown:
                    continue

        emitted.append(alert)
        state[key] = alert.timestamp

    return emitted, state


# ============================================================
# 13. DATAFRAME OUTPUT
# ============================================================

def alerts_to_dataframe(
    alerts: list[LiquidityAlert],
) -> pd.DataFrame:
    """
    Convert alerts into a Dashboard-friendly table.
    """

    columns = [
        "symbol",
        "timestamp",
        "rule",
        "severity",
        "metric",
        "value",
        "threshold",
        "title",
        "message",
        "alert_key",
        "data_source",
    ]

    records = [
        {
            column: getattr(alert, column)
            for column in columns
        }
        for alert in alerts
    ]

    return pd.DataFrame(
        records,
        columns=columns,
    )


# ============================================================
# 14. SELF-TEST
# ============================================================

if __name__ == "__main__":

    config = load_liquidity_config()

    current_time = datetime.now(
        tz=VIETNAM_TZ
    )

    sample_snapshot = {
        "symbol": "FPT",
        "timestamp": current_time.isoformat(),
        "data_source": "SIMULATED",
        "snapshot_valid": True,

        "spread_valid": True,
        "relative_spread_bps": 55.0,

        "depth_valid": True,
        "total_depth_value": 800000000,

        "obi_valid": True,
        "obi": -0.65,

        "foreign_flow_valid": True,
        "foreign_net_ratio": -45.0,
        "foreign_total_volume": 50000,

        "slippage_is_valid": True,
        "slippage_bps": 18.0,
        "slippage_fully_filled": True,
        "slippage_fill_ratio": 1.0,

        "anomaly_is_valid": True,
        "anomaly_metric": "relative_spread_bps",
        "anomaly_zscore": 3.2,
        "anomaly_severity": "CRITICAL",
    }

    alerts = generate_liquidity_alerts(
        sample_snapshot,
        config=config,
        now=current_time,
    )

    assert len(alerts) >= 5

    for alert in alerts:
        print(
            f"[{alert.severity}] "
            f"{alert.symbol} | "
            f"{alert.rule} | "
            f"{alert.message}"
        )

    first, state = deduplicate_alerts(
        alerts,
        config=config,
    )

    second, _ = deduplicate_alerts(
        alerts,
        previous_alert_times=state,
        config=config,
    )

    assert len(first) == len(alerts)
    assert len(second) == 0

    df = alerts_to_dataframe(first)

    assert not df.empty

    print("\nAll alert checks passed.")
