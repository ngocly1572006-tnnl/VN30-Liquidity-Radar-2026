
"""
VN30 LIQUIDITY RADAR
File: src/data/repository.py

SQLite data access layer.

This module:
- Saves normalized market snapshots
- Saves calculated liquidity metrics
- Saves historical anomaly baselines
- Saves generated alerts
- Queries latest snapshots and rankings

No direct API calls.
No financial calculations.

Requires:
    src/data/database.py
"""

import sqlite3
import json

from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from math import isfinite
from typing import Any, Optional

import pandas as pd

from src.data.database import (
    database_session,
    initialize_database,
)


# ============================================================
# 1. DATABASE COLUMN DEFINITIONS
# ============================================================

SNAPSHOT_COLUMNS = (
    "symbol",
    "timestamp",
    "bid1",
    "bid2",
    "bid3",
    "ask1",
    "ask2",
    "ask3",
    "bid_volume1",
    "bid_volume2",
    "bid_volume3",
    "ask_volume1",
    "ask_volume2",
    "ask_volume3",
    "foreign_buy_volume",
    "foreign_sell_volume",
    "data_source",
    "snapshot_valid",
)

METRIC_COLUMNS = (
    "mid_price",
    "absolute_spread",
    "relative_spread_bps",
    "obi",
    "weighted_obi",
    "bid_depth_volume",
    "ask_depth_volume",
    "total_depth_volume",
    "bid_depth_value",
    "ask_depth_value",
    "total_depth_value",
    "depth_ratio",
    "depth_imbalance",
    "foreign_net_volume",
    "foreign_total_volume",
    "foreign_net_ratio",
    "slippage_bps",
    "slippage_fill_ratio",
    "slippage_fully_filled",
    "liquidity_score",
    "liquidity_label",
    "spread_score",
    "depth_score",
    "slippage_score",
    "weight_coverage",
    "liquidity_is_valid",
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

ALERT_COLUMNS = (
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
)

BOOLEAN_COLUMNS = {
    "snapshot_valid",
    "slippage_fully_filled",
    "liquidity_is_valid",
}

# Older Finance Engine output may contain this
# double-prefixed column. Accept both formats.
METRIC_ALIASES = {
    "slippage_slippage_bps": "slippage_bps",
}


# ============================================================
# 2. VALUE NORMALIZATION
# ============================================================

def _to_dict(record: Any) -> dict:
    if isinstance(record, dict):
        return dict(record)

    if is_dataclass(record):
        return asdict(record)

    if isinstance(record, pd.Series):
        return record.to_dict()

    raise TypeError(
        "Record must be a dictionary, dataclass "
        "or pandas Series."
    )


def _clean_value(value):
    """
    Convert pandas/numpy scalar values into
    SQLite-compatible Python values.
    """

    if value is None:
        return None

    if isinstance(value, (list, tuple, dict, set)):
        raise TypeError(
            "Nested values cannot be stored directly."
        )

    if isinstance(value, (datetime, pd.Timestamp)):
        return pd.Timestamp(value).isoformat()

    if isinstance(value, bool):
        return int(value)

    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass

    if hasattr(value, "item"):
        try:
            value = value.item()
        except (AttributeError, ValueError):
            pass

    if isinstance(value, float) and not isfinite(value):
        return None

    return value


def _prepare_record(
    record: Any,
    columns: tuple[str, ...],
    aliases: Optional[dict] = None,
) -> dict:
    data = _to_dict(record)

    for old_name, new_name in (aliases or {}).items():
        if (
            new_name not in data
            and old_name in data
        ):
            data[new_name] = data[old_name]

    output = {}

    for column in columns:
        if column in data:
            output[column] = _clean_value(
                data[column]
            )

    for column in BOOLEAN_COLUMNS:
        if column in output:
            value = output[column]

            if value is not None and value not in (0, 1):
                raise ValueError(
                    f"{column} must be boolean."
                )

    return output


def _normalize_symbol(symbol) -> str:
    if symbol is None:
        raise ValueError("Symbol is required.")

    result = str(symbol).strip().upper()

    if not result:
        raise ValueError("Symbol cannot be empty.")

    return result


def _normalize_timestamp(timestamp) -> str:
    """
    Store timestamps as UTC ISO 8601 strings.

    Naive timestamps are interpreted as
    Asia/Ho_Chi_Minh exchange-local time.

    This guarantees chronological ordering
    for SQLite text timestamps.
    """

    parsed = pd.to_datetime(
        timestamp,
        errors="coerce",
    )

    if pd.isna(parsed):
        raise ValueError(
            f"Invalid timestamp: {timestamp}"
        )

    if parsed.tzinfo is None:
        parsed = parsed.tz_localize(
            "Asia/Ho_Chi_Minh"
        )

    return parsed.tz_convert("UTC").isoformat()


def _normalize_snapshot(record: Any) -> dict:
    data = _prepare_record(
        record,
        SNAPSHOT_COLUMNS,
    )

    data["symbol"] = _normalize_symbol(
        data.get("symbol")
    )

    data["timestamp"] = _normalize_timestamp(
        data.get("timestamp")
    )

    data["data_source"] = str(
        data.get("data_source") or "UNKNOWN"
    ).strip().upper()

    if data.get("snapshot_valid") is None:
        data["snapshot_valid"] = 1

    return data


def _normalize_metric(record: Any) -> dict:
    return _prepare_record(
        record,
        METRIC_COLUMNS,
        aliases=METRIC_ALIASES,
    )


def _normalize_baseline(record: Any) -> dict:
    data = _prepare_record(
        record,
        BASELINE_COLUMNS,
    )

    data["symbol"] = _normalize_symbol(
        data.get("symbol")
    )

    for field in ("time_bucket", "metric"):
        value = data.get(field)

        if value is None or not str(value).strip():
            raise ValueError(
                f"{field} is required."
            )

        data[field] = str(value).strip()

    return data


def _normalize_alert(record: Any) -> dict:
    data = _prepare_record(
        record,
        ALERT_COLUMNS,
    )

    data["symbol"] = _normalize_symbol(
        data.get("symbol")
    )

    data["timestamp"] = _normalize_timestamp(
        data.get("timestamp")
    )

    data["data_source"] = str(
        data.get("data_source") or "UNKNOWN"
    ).strip().upper()

    return data


# ============================================================
# 3. GENERIC SQL HELPERS
# ============================================================

def _insert_sql(
    table: str,
    columns: tuple[str, ...],
    conflict_clause: str = "",
) -> str:
    """
    Build SQL using internally defined table
    and column names only.
    """

    names = ", ".join(columns)

    placeholders = ", ".join(
        "?" for _ in columns
    )

    return (
        f"INSERT INTO {table} ({names}) "
        f"VALUES ({placeholders}) "
        f"{conflict_clause}"
    )


def _fetch_dataframe(
    sql: str,
    params: tuple = (),
    database_path=None,
) -> pd.DataFrame:
    with database_session(database_path) as conn:
        return pd.read_sql_query(
            sql,
            conn,
            params=params,
        )


def _validate_limit(limit: int) -> int:
    if (
        isinstance(limit, bool)
        or not isinstance(limit, int)
        or limit < 1
    ):
        raise ValueError(
            "limit must be a positive integer."
        )

    return limit


# ============================================================
# 4. SAVE MARKET SNAPSHOT
# ============================================================

def save_market_snapshot(
    snapshot: Any,
    database_path=None,
) -> int:
    """
    Insert a normalized snapshot.

    Existing symbol + timestamp + source:
        return existing snapshot_id.

    Does not overwrite an existing snapshot,
    preserving previously calculated metrics.
    """

    data = _normalize_snapshot(snapshot)

    columns = tuple(data.keys())

    sql = _insert_sql(
        "market_snapshots",
        columns,
        """
        ON CONFLICT(symbol, timestamp, data_source)
        DO NOTHING
        """,
    )

    with database_session(database_path) as conn:

        conn.execute(
            sql,
            tuple(data.values()),
        )

        row = conn.execute(
            """
            SELECT snapshot_id
            FROM market_snapshots
            WHERE symbol = ?
              AND timestamp = ?
              AND data_source = ?
            """,
            (
                data["symbol"],
                data["timestamp"],
                data["data_source"],
            ),
        ).fetchone()

        if row is None:
            raise RuntimeError(
                "Snapshot was not persisted."
            )

        return int(row["snapshot_id"])


def save_market_snapshots(
    snapshots: pd.DataFrame,
    database_path=None,
) -> list[int]:
    """
    Save a batch of snapshots.

    Returns snapshot IDs in input order.
    """

    ids = []

    for record in snapshots.to_dict(
        orient="records"
    ):
        ids.append(
            save_market_snapshot(
                record,
                database_path=database_path,
            )
        )

    return ids


# ============================================================
# 5. SAVE LIQUIDITY METRICS
# ============================================================

def save_liquidity_metrics(
    snapshot_id: int,
    metrics: Any,
    database_path=None,
) -> None:
    """
    Insert or update calculated metrics
    for an existing snapshot.

    One metrics row per snapshot_id.
    """

    if snapshot_id < 1:
        raise ValueError(
            "snapshot_id must be positive."
        )

    data = _normalize_metric(metrics)

    if not data:
        raise ValueError(
            "No supported metric fields provided."
        )

    data = {
        "snapshot_id": snapshot_id,
        **data,
    }

    columns = tuple(data.keys())

    updates = ", ".join(
        f"{column} = excluded.{column}"
        for column in columns
        if column != "snapshot_id"
    )

    sql = _insert_sql(
        "liquidity_metrics",
        columns,
        f"""
        ON CONFLICT(snapshot_id)
        DO UPDATE SET {updates}
        """,
    )

    with database_session(database_path) as conn:
        conn.execute(
            sql,
            tuple(data.values()),
        )


# ============================================================
# 6. SAVE ANOMALY BASELINES
# ============================================================

def save_anomaly_baselines(
    baseline_df: pd.DataFrame,
    database_path=None,
) -> int:
    """
    Upsert anomaly baselines.

    Unique key:
        symbol + time_bucket + metric

    Returns number of input records.
    """

    required = set(BASELINE_COLUMNS)

    missing = required - set(
        baseline_df.columns
    )

    if missing:
        raise ValueError(
            f"Missing baseline columns: {sorted(missing)}"
        )

    records = baseline_df.to_dict(
        orient="records"
    )

    with database_session(database_path) as conn:

        for record in records:
            data = _normalize_baseline(
                record
            )

            columns = tuple(data.keys())

            updates = ", ".join(
                f"{column} = excluded.{column}"
                for column in columns
                if column not in (
                    "symbol",
                    "time_bucket",
                    "metric",
                )
            )

            sql = _insert_sql(
                "anomaly_baselines",
                columns,
                f"""
                ON CONFLICT(symbol, time_bucket, metric)
                DO UPDATE SET
                    {updates},
                    updated_at = strftime(
                        '%Y-%m-%dT%H:%M:%fZ', 'now'
                    )
                """,
            )

            conn.execute(
                sql,
                tuple(data.values()),
            )

    return len(records)


# ============================================================
# 7. SAVE ALERTS
# ============================================================

def save_liquidity_alerts(
    alerts,
    database_path=None,
) -> int:
    """
    Save generated alerts.

    Accepts:
        list[dict]
        list[LiquidityAlert]
        pandas DataFrame

    Deduplication must be performed by the
    alert engine before saving.

    Returns number of inserted records.
    """

    if isinstance(alerts, pd.DataFrame):
        records = alerts.to_dict(
            orient="records"
        )
    else:
        records = list(alerts)

    if not records:
        return 0

    with database_session(database_path) as conn:

        for record in records:
            data = _normalize_alert(
                record
            )

            required = (
                "rule",
                "severity",
                "metric",
                "title",
                "message",
                "alert_key",
            )

            missing = [
                field
                for field in required
                if not data.get(field)
            ]

            if missing:
                raise ValueError(
                    f"Missing alert fields: {missing}"
                )

            columns = tuple(data.keys())

            sql = _insert_sql(
                "liquidity_alerts",
                columns,
            )

            conn.execute(
                sql,
                tuple(data.values()),
            )

    return len(records)


# ============================================================
# 8. QUERY MARKET SNAPSHOTS
# ============================================================

def get_latest_market_snapshots(
    database_path=None,
    symbols: Optional[list[str]] = None,
) -> pd.DataFrame:
    """
    Return latest snapshot per symbol.

    Uses window functions supported by
    modern SQLite versions.
    """

    params = []
    condition = ""

    if symbols is not None:
        normalized = [
            _normalize_symbol(symbol)
            for symbol in symbols
        ]

        if not normalized:
            return pd.DataFrame()

        placeholders = ", ".join(
            "?" for _ in normalized
        )

        condition = (
            f"WHERE symbol IN ({placeholders})"
        )

        params.extend(normalized)

    sql = f"""
        WITH ranked AS (
            SELECT
                *,
                ROW_NUMBER() OVER (
                    PARTITION BY symbol
                    ORDER BY timestamp DESC,
                             snapshot_id DESC
                ) AS row_num
            FROM market_snapshots
            {condition}
        )
        SELECT *
        FROM ranked
        WHERE row_num = 1
        ORDER BY symbol
    """

    return _fetch_dataframe(
        sql,
        tuple(params),
        database_path,
    )


def get_symbol_history(
    symbol: str,
    *,
    limit: int = 500,
    database_path=None,
) -> pd.DataFrame:
    """
    Return most recent snapshots and metrics
    for one stock.
    """

    symbol = _normalize_symbol(symbol)
    limit = _validate_limit(limit)

    sql = """
        SELECT
            s.*,
            m.mid_price,
            m.relative_spread_bps,
            m.obi,
            m.weighted_obi,
            m.total_depth_value,
            m.foreign_net_volume,
            m.foreign_net_ratio,
            m.slippage_bps,
            m.slippage_fill_ratio,
            m.liquidity_score,
            m.liquidity_label,
            m.weight_coverage,
            m.liquidity_is_valid
        FROM market_snapshots AS s
        LEFT JOIN liquidity_metrics AS m
            ON s.snapshot_id = m.snapshot_id
        WHERE s.symbol = ?
        ORDER BY s.timestamp DESC,
                 s.snapshot_id DESC
        LIMIT ?
    """

    return _fetch_dataframe(
        sql,
        (symbol, limit),
        database_path,
    )


# ============================================================
# 9. QUERY LATEST LIQUIDITY RANKING
# ============================================================

def get_latest_liquidity_data(
    database_path=None,
) -> pd.DataFrame:
    """
    Return latest snapshot and metrics
    for every symbol.

    This is the primary Dashboard data source.

    Does not assign ranking positions;
    use src.analytics.ranking for that.
    """

    sql = """
        WITH latest AS (
            SELECT
                *,
                ROW_NUMBER() OVER (
                    PARTITION BY symbol
                    ORDER BY timestamp DESC,
                             snapshot_id DESC
                ) AS row_num
            FROM market_snapshots
        )
        SELECT
            s.symbol,
            s.timestamp,
            s.data_source,
            s.snapshot_valid,

            s.bid1,
            s.ask1,

            m.mid_price,
            m.absolute_spread,
            m.relative_spread_bps,

            m.obi,
            m.weighted_obi,

            m.total_depth_volume,
            m.total_depth_value,

            m.foreign_net_volume,
            m.foreign_total_volume,
            m.foreign_net_ratio,

            m.slippage_bps,
            m.slippage_fill_ratio,
            m.slippage_fully_filled,

            m.liquidity_score,
            m.liquidity_label,
            m.spread_score,
            m.depth_score,
            m.slippage_score,
            m.weight_coverage,
            m.liquidity_is_valid

        FROM latest AS s
        LEFT JOIN liquidity_metrics AS m
            ON s.snapshot_id = m.snapshot_id

        WHERE s.row_num = 1

        ORDER BY
            m.liquidity_score DESC,
            s.symbol ASC
    """

    return _fetch_dataframe(
        sql,
        database_path=database_path,
    )


# ============================================================
# 10. QUERY ANOMALY BASELINES
# ============================================================

def get_anomaly_baselines(
    database_path=None,
    symbol: Optional[str] = None,
) -> pd.DataFrame:
    """
    Return baseline statistics.

    Optional filter by stock symbol.
    """

    if symbol is None:
        sql = """
            SELECT *
            FROM anomaly_baselines
            ORDER BY symbol, time_bucket, metric
        """

        params = ()

    else:
        sql = """
            SELECT *
            FROM anomaly_baselines
            WHERE symbol = ?
            ORDER BY time_bucket, metric
        """

        params = (
            _normalize_symbol(symbol),
        )

    return _fetch_dataframe(
        sql,
        params,
        database_path,
    )


# ============================================================
# 11. QUERY ALERT HISTORY
# ============================================================

def get_recent_alerts(
    *,
    limit: int = 100,
    symbol: Optional[str] = None,
    severity: Optional[str] = None,
    database_path=None,
) -> pd.DataFrame:
    """
    Return recent alerts with optional filters.
    """

    limit = _validate_limit(limit)

    conditions = []
    params = []

    if symbol is not None:
        conditions.append(
            "symbol = ?"
        )
        params.append(
            _normalize_symbol(symbol)
        )

    if severity is not None:
        severity = severity.upper()

        if severity not in (
            "INFO",
            "WARNING",
            "CRITICAL",
        ):
            raise ValueError(
                "Invalid alert severity."
            )

        conditions.append(
            "severity = ?"
        )
        params.append(severity)

    where_clause = ""

    if conditions:
        where_clause = (
            "WHERE " + " AND ".join(conditions)
        )

    sql = f"""
        SELECT *
        FROM liquidity_alerts
        {where_clause}
        ORDER BY timestamp DESC, alert_id DESC
        LIMIT ?
    """

    params.append(limit)

    return _fetch_dataframe(
        sql,
        tuple(params),
        database_path,
    )


def get_last_alert_times(
    database_path=None,
) -> dict:
    """
    Return last emitted timestamp for each
    alert_key.

    Useful for restoring cooldown state
    after an application restart.
    """

    sql = """
        SELECT
            alert_key,
            MAX(timestamp) AS last_timestamp
        FROM liquidity_alerts
        GROUP BY alert_key
    """

    df = _fetch_dataframe(
        sql,
        database_path=database_path,
    )

    if df.empty:
        return {}

    return {
        row["alert_key"]: pd.to_datetime(
            row["last_timestamp"],
            utc=True,
        ).to_pydatetime()
        for _, row in df.iterrows()
    }


# ============================================================
# 12. DATABASE COUNTS
# ============================================================

def get_database_statistics(
    database_path=None,
) -> dict:
    """
    Return basic database statistics
    for Dashboard and diagnostics.
    """

    tables = (
        "market_snapshots",
        "liquidity_metrics",
        "anomaly_baselines",
        "liquidity_alerts",
    )

    with database_session(database_path) as conn:

        counts = {}

        for table in tables:
            row = conn.execute(
                f"SELECT COUNT(*) AS total FROM {table}"
            ).fetchone()

            counts[table] = int(
                row["total"]
            )

        symbols = conn.execute(
            """
            SELECT COUNT(DISTINCT symbol)
            AS total
            FROM market_snapshots
            """
        ).fetchone()

        counts["symbols"] = int(
            symbols["total"]
        )

    return counts


# ============================================================
# 13. SELF-TEST
# ============================================================

if __name__ == "__main__":

    import tempfile
    from pathlib import Path

    print("=" * 60)
    print("VN30 LIQUIDITY RADAR - REPOSITORY TEST")
    print("=" * 60)

    with tempfile.TemporaryDirectory() as temp_dir:

        db_path = Path(temp_dir) / "repository_test.db"

        initialize_database(db_path)

        snapshot = {
            "symbol": "FPT",
            "timestamp": "2026-11-06 09:30:00",
            "bid1": 100000,
            "ask1": 100100,
            "bid_volume1": 10000,
            "ask_volume1": 9000,
            "foreign_buy_volume": 20000,
            "foreign_sell_volume": 15000,
            "data_source": "SIMULATED",
        }

        snapshot_id = save_market_snapshot(
            snapshot,
            database_path=db_path,
        )

        duplicate_id = save_market_snapshot(
            snapshot,
            database_path=db_path,
        )

        assert snapshot_id == duplicate_id

        metrics = {
            "mid_price": 100050,
            "relative_spread_bps": 9.995,
            "obi": 0.0526,
            "total_depth_value": 5000000000,
            "foreign_net_volume": 5000,
            "foreign_total_volume": 35000,
            "foreign_net_ratio": 14.2857,
            "slippage_bps": 5.5,
            "slippage_fill_ratio": 1.0,
            "slippage_fully_filled": True,
            "liquidity_score": 83.5,
            "liquidity_label": "GOOD",
            "weight_coverage": 1.0,
            "liquidity_is_valid": True,
        }

        save_liquidity_metrics(
            snapshot_id,
            metrics,
            database_path=db_path,
        )

        latest = get_latest_liquidity_data(
            database_path=db_path
        )

        assert len(latest) == 1
        assert latest.iloc[0]["symbol"] == "FPT"
        assert latest.iloc[0]["liquidity_score"] == 83.5

        history = get_symbol_history(
            "FPT",
            database_path=db_path,
        )

        assert len(history) == 1

        baseline_df = pd.DataFrame(
            [
                {
                    "symbol": "FPT",
                    "time_bucket": "09:30",
                    "metric": "relative_spread_bps",
                    "baseline_mean": 12.0,
                    "baseline_std": 3.0,
                    "baseline_count": 25,
                    "trading_days": 25,
                }
            ]
        )

        count = save_anomaly_baselines(
            baseline_df,
            database_path=db_path,
        )

        assert count == 1

        alerts = [
            {
                "symbol": "FPT",
                "timestamp": "2026-11-06 09:30:00",
                "rule": "SPREAD_WIDENING",
                "severity": "WARNING",
                "metric": "relative_spread_bps",
                "value": 30.0,
                "threshold": 25.0,
                "title": "FPT - Spread widening",
                "message": "Spread above warning threshold.",
                "alert_key": "FPT:SPREAD_WIDENING",
                "data_source": "SIMULATED",
            }
        ]

        inserted = save_liquidity_alerts(
            alerts,
            database_path=db_path,
        )

        assert inserted == 1

        recent = get_recent_alerts(
            database_path=db_path,
        )

        assert len(recent) == 1

        last_times = get_last_alert_times(
            database_path=db_path,
        )

        assert "FPT:SPREAD_WIDENING" in last_times

        stats = get_database_statistics(
            database_path=db_path,
        )

        print("Snapshot ID:", snapshot_id)
        print("Latest data:")
        print(latest.to_string(index=False))
        print("Statistics:", stats)

        assert stats["market_snapshots"] == 1
        assert stats["liquidity_metrics"] == 1
        assert stats["anomaly_baselines"] == 1
        assert stats["liquidity_alerts"] == 1

    print("=" * 60)
    print("All repository checks passed.")


# ============================================================
# ATOMIC SSI SNAPSHOT + METRICS SAVE
# ============================================================

def save_snapshot_with_metrics(snapshot: Any, metrics: Any, database_path=None, *, record_ssi_event: bool = False, pipeline_received_at: str | None = None) -> int:
    """Persist both rows in ONE SQLite transaction; rollback both on failure.

    Existing snapshots are preserved (same semantics as save_market_snapshot).
    Existing metrics are updated (same semantics as save_liquidity_metrics).
    """
    snapshot_data = _normalize_snapshot(snapshot)
    metric_data = _normalize_metric(metrics)
    if not metric_data:
        raise ValueError("No supported metric fields provided.")

    columns = tuple(snapshot_data.keys())
    # SSI event mode keeps the per-second legacy snapshot aligned with its
    # latest metrics. Other callers retain the original DO NOTHING behavior.
    if record_ssi_event:
        update_columns = [c for c in columns if c not in
                          ("symbol", "timestamp", "data_source")]
        updates = ", ".join(f"{c} = excluded.{c}" for c in update_columns)
        conflict_clause = (
            "ON CONFLICT(symbol, timestamp, data_source) DO UPDATE SET " + updates
        ) if updates else "ON CONFLICT(symbol, timestamp, data_source) DO NOTHING"
    else:
        conflict_clause = "ON CONFLICT(symbol, timestamp, data_source) DO NOTHING"
    snapshot_sql = _insert_sql("market_snapshots", columns, conflict_clause)
    with database_session(database_path) as conn:
        conn.execute(snapshot_sql, tuple(snapshot_data.values()))
        row = conn.execute(
            """SELECT snapshot_id FROM market_snapshots
               WHERE symbol = ? AND timestamp = ? AND data_source = ?""",
            (snapshot_data["symbol"], snapshot_data["timestamp"], snapshot_data["data_source"]),
        ).fetchone()
        if row is None:
            raise RuntimeError("Snapshot was not persisted.")
        snapshot_id = int(row["snapshot_id"])
        values = {"snapshot_id": snapshot_id, **metric_data}
        metric_columns = tuple(values.keys())
        updates = ", ".join(
            f"{column} = excluded.{column}"
            for column in metric_columns if column != "snapshot_id"
        )
        metric_sql = _insert_sql(
            "liquidity_metrics", metric_columns,
            f"ON CONFLICT(snapshot_id) DO UPDATE SET {updates}",
        )
        conn.execute(metric_sql, tuple(values.values()))
        # Preserve every SSI quote as a separate append-only event, including
        # multiple changes with the same symbol and second-level timestamp.
        # The legacy market_snapshots table remains one row per symbol/second.
        if record_ssi_event:
            if snapshot_data["data_source"] != "SSI":
                raise ValueError("record_ssi_event requires data_source='SSI'")
            received = pipeline_received_at or datetime.now(timezone.utc).isoformat()
            received = _normalize_timestamp(received)
            conn.execute(
                """INSERT INTO ssi_quote_events
                   (symbol, timestamp, pipeline_received_at, snapshot_id,
                    snapshot_json, metrics_json)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (snapshot_data["symbol"], snapshot_data["timestamp"], received,
                 snapshot_id, json.dumps(snapshot_data, ensure_ascii=False, allow_nan=False),
                 json.dumps(metric_data, ensure_ascii=False, allow_nan=False)),
            )
        # Verify both records before the transaction is committed.
        if conn.execute(
            "SELECT 1 FROM liquidity_metrics WHERE snapshot_id = ?",
            (snapshot_id,),
        ).fetchone() is None:
            raise RuntimeError("Metrics were not persisted.")
    return snapshot_id
