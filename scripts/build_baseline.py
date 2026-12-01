
"""
VN30 LIQUIDITY RADAR
File: scripts/build_baseline.py

Build historical intraday anomaly baselines
from calculated liquidity metrics in SQLite.

Run:
    python -m scripts.build_baseline

Optional:
    python -m scripts.build_baseline --cutoff 2026-11-06
    python -m scripts.build_baseline --dry-run
"""

import argparse
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd

from src.analytics.anomaly import (
    build_anomaly_baseline,
)
from src.analytics.liquidity_score import (
    load_liquidity_config,
)
from src.data.database import (
    DEFAULT_DATABASE_PATH,
    database_session,
)
from src.data.repository import (
    save_anomaly_baselines,
)


VIETNAM_TZ = ZoneInfo("Asia/Ho_Chi_Minh")


# ============================================================
# 1. ARGUMENTS
# ============================================================

def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Build VN30 anomaly baselines."
    )

    parser.add_argument(
        "--database",
        default=str(DEFAULT_DATABASE_PATH),
        help="SQLite database path.",
    )

    parser.add_argument(
        "--cutoff",
        default=None,
        help=(
            "Exclusive cutoff date (YYYY-MM-DD). "
            "Only earlier sessions are included."
        ),
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Calculate without saving baselines.",
    )

    return parser.parse_args()


# ============================================================
# 2. LOAD HISTORICAL METRICS
# ============================================================

def load_historical_metrics(
    database_path,
    cutoff_date=None,
) -> pd.DataFrame:
    """
    Load normalized snapshots and metrics.

    The cutoff is applied after converting
    timestamps to Vietnam exchange-local time.

    Only completed sessions before the cutoff
    are eligible for the baseline.
    """

    sql = """
        SELECT
            s.symbol,
            s.timestamp,
            s.snapshot_valid,

            m.relative_spread_bps,
            m.total_depth_value,
            m.obi,
            m.slippage_bps

        FROM market_snapshots AS s

        INNER JOIN liquidity_metrics AS m
            ON s.snapshot_id = m.snapshot_id

        WHERE s.snapshot_valid = 1

        ORDER BY s.timestamp ASC
    """

    with database_session(database_path) as conn:
        df = pd.read_sql_query(sql, conn)

    if df.empty:
        return df

    timestamps = pd.to_datetime(
        df["timestamp"],
        utc=True,
        errors="coerce",
    )

    df = df.loc[
        timestamps.notna()
    ].copy()

    timestamps = timestamps.loc[df.index]

    df["timestamp"] = (
        timestamps
        .dt.tz_convert(VIETNAM_TZ)
        .dt.tz_localize(None)
    )

    if cutoff_date is not None:
        cutoff = pd.Timestamp(
            cutoff_date
        ).date()

        df = df[
            df["timestamp"].dt.date < cutoff
        ].copy()

    return df.reset_index(drop=True)


# ============================================================
# 3. BUILD BASELINES
# ============================================================

def build_baselines(
    database_path,
    cutoff_date=None,
    dry_run=False,
) -> pd.DataFrame:
    """
    Build and optionally save anomaly baselines.

    Historical input:
        market_snapshots + liquidity_metrics

    Output:
        anomaly_baselines table
    """

    config = load_liquidity_config()

    history = load_historical_metrics(
        database_path,
        cutoff_date=cutoff_date,
    )

    if history.empty:
        print(
            "No historical liquidity metrics found."
        )
        return pd.DataFrame()

    baseline = build_anomaly_baseline(
        history,
        config=config,
    )

    if baseline.empty:
        print(
            "No valid baseline groups were created."
        )
        return baseline

    minimum_observations = int(
        config["anomaly"]["baseline"][
            "minimum_observations"
        ]
    )

    minimum_days = int(
        config["anomaly"]["baseline"][
            "minimum_trading_days"
        ]
    )

    # Retain only baselines meeting the
    # minimum history requirements.
    eligible = baseline[
        (
            baseline["baseline_count"]
            >= minimum_observations
        )
        & (
            baseline["trading_days"]
            >= minimum_days
        )
    ].copy()

    print(
        f"Historical rows: {len(history):,}"
    )

    print(
        f"Baseline groups: {len(baseline):,}"
    )

    print(
        f"Eligible baseline groups: "
        f"{len(eligible):,}"
    )

    if eligible.empty:
        print(
            "INSUFFICIENT_HISTORY: "
            "Not enough completed trading sessions."
        )
        return eligible

    if not dry_run:
        saved = save_anomaly_baselines(
            eligible,
            database_path=database_path,
        )

        print(
            f"Saved baseline groups: {saved:,}"
        )
    else:
        print(
            "DRY RUN: No database changes made."
        )

    return eligible


# ============================================================
# 4. MAIN
# ============================================================

def main():
    args = parse_arguments()

    # Default cutoff is the current VN date.
    # This excludes the ongoing session.
    cutoff_date = (
        args.cutoff
        or datetime.now(
            VIETNAM_TZ
        ).date().isoformat()
    )

    print("=" * 60)
    print("VN30 LIQUIDITY RADAR")
    print("ANOMALY BASELINE BUILDER")
    print("=" * 60)

    print("Database:", args.database)
    print("Cutoff (exclusive):", cutoff_date)
    print("Dry run:", args.dry_run)

    try:
        baseline = build_baselines(
            args.database,
            cutoff_date=cutoff_date,
            dry_run=args.dry_run,
        )

        if not baseline.empty:
            print("\nBASELINE PREVIEW")
            print("-" * 60)

            print(
                baseline.head(10).to_string(
                    index=False
                )
            )

        print("\nBaseline process completed.")
        return 0

    except Exception as exc:
        print(
            f"Baseline error: {exc}",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
