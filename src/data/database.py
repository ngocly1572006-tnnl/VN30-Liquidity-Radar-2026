
"""
VN30 LIQUIDITY RADAR
File: src/data/database.py

SQLite database infrastructure.

Responsibilities:
- Create database connections
- Initialize schema
- Manage transactions
- Define database indexes
- Store database schema version

Does NOT:
- Call VPBankS API
- Fetch market data
- Calculate liquidity metrics
- Generate trading signals

All financial data is expected to be normalized
before being written to the database.
"""

import sqlite3

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional


# ============================================================
# 1. DATABASE SETTINGS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_DATABASE_PATH = (
    PROJECT_ROOT / "data" / "vn30_liquidity.db"
)

DATABASE_SCHEMA_VERSION = 1


# ============================================================
# 2. DATABASE CONNECTION
# ============================================================

def get_connection(
    database_path: Optional[str | Path] = None,
) -> sqlite3.Connection:
    """
    Open a SQLite connection.

    Features:
    - Row access by column name
    - Foreign key enforcement
    - WAL journal mode for file databases
    - Busy timeout for concurrent operations

    The caller must close the connection.
    """

    if database_path is None:
        path = DEFAULT_DATABASE_PATH
    else:
        path = Path(database_path)

    if str(path) != ":memory:":
        path = path.expanduser().resolve()
        path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

    connection = sqlite3.connect(
        str(path),
        timeout=30,
    )

    connection.row_factory = sqlite3.Row

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    connection.execute(
        "PRAGMA busy_timeout = 30000"
    )

    if str(path) != ":memory:":
        connection.execute(
            "PRAGMA journal_mode = WAL"
        )

    return connection


# ============================================================
# 3. CONNECTION CONTEXT MANAGER
# ============================================================

@contextmanager
def database_session(
    database_path: Optional[str | Path] = None,
) -> Iterator[sqlite3.Connection]:
    """
    Open a connection with automatic commit,
    rollback and close.

    Usage:
        with database_session() as conn:
            conn.execute(...)
    """

    connection = get_connection(database_path)

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ============================================================
# 4. DATABASE SCHEMA
# ============================================================

SCHEMA_SQL = """

-- ==========================================================
-- TABLE 1: MARKET SNAPSHOTS
-- ==========================================================

CREATE TABLE IF NOT EXISTS market_snapshots (

    snapshot_id INTEGER PRIMARY KEY AUTOINCREMENT,

    symbol TEXT NOT NULL,

    timestamp TEXT NOT NULL,

    bid1 REAL,
    bid2 REAL,
    bid3 REAL,

    ask1 REAL,
    ask2 REAL,
    ask3 REAL,

    bid_volume1 INTEGER,
    bid_volume2 INTEGER,
    bid_volume3 INTEGER,

    ask_volume1 INTEGER,
    ask_volume2 INTEGER,
    ask_volume3 INTEGER,

    foreign_buy_volume INTEGER,
    foreign_sell_volume INTEGER,

    data_source TEXT NOT NULL DEFAULT 'UNKNOWN',

    snapshot_valid INTEGER NOT NULL DEFAULT 1
        CHECK (snapshot_valid IN (0, 1)),

    collected_at TEXT NOT NULL DEFAULT (
        strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
    ),

    UNIQUE(symbol, timestamp, data_source)

);


-- ==========================================================
-- TABLE 2: LIQUIDITY METRICS
-- ==========================================================

CREATE TABLE IF NOT EXISTS liquidity_metrics (

    metric_id INTEGER PRIMARY KEY AUTOINCREMENT,

    snapshot_id INTEGER NOT NULL UNIQUE,

    mid_price REAL,

    absolute_spread REAL,
    relative_spread_bps REAL,

    obi REAL,
    weighted_obi REAL,

    bid_depth_volume REAL,
    ask_depth_volume REAL,
    total_depth_volume REAL,

    bid_depth_value REAL,
    ask_depth_value REAL,
    total_depth_value REAL,

    depth_ratio REAL,
    depth_imbalance REAL,

    foreign_net_volume REAL,
    foreign_total_volume REAL,
    foreign_net_ratio REAL,

    slippage_bps REAL,
    slippage_fill_ratio REAL,
    slippage_fully_filled INTEGER
        CHECK (
            slippage_fully_filled IN (0, 1)
            OR slippage_fully_filled IS NULL
        ),

    liquidity_score REAL
        CHECK (
            liquidity_score BETWEEN 0 AND 100
            OR liquidity_score IS NULL
        ),

    liquidity_label TEXT,

    spread_score REAL,
    depth_score REAL,
    slippage_score REAL,

    weight_coverage REAL
        CHECK (
            weight_coverage BETWEEN 0 AND 1
            OR weight_coverage IS NULL
        ),

    liquidity_is_valid INTEGER
        CHECK (
            liquidity_is_valid IN (0, 1)
            OR liquidity_is_valid IS NULL
        ),

    calculated_at TEXT NOT NULL DEFAULT (
        strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
    ),

    FOREIGN KEY (snapshot_id)
        REFERENCES market_snapshots(snapshot_id)
        ON DELETE CASCADE

);


-- ==========================================================
-- TABLE 3: ANOMALY BASELINES
-- ==========================================================

CREATE TABLE IF NOT EXISTS anomaly_baselines (

    baseline_id INTEGER PRIMARY KEY AUTOINCREMENT,

    symbol TEXT NOT NULL,

    time_bucket TEXT NOT NULL,

    metric TEXT NOT NULL,

    baseline_mean REAL NOT NULL,
    baseline_std REAL,

    baseline_count INTEGER NOT NULL
        CHECK (baseline_count >= 0),

    trading_days INTEGER NOT NULL
        CHECK (trading_days >= 0),

    updated_at TEXT NOT NULL DEFAULT (
        strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
    ),

    UNIQUE(symbol, time_bucket, metric)

);


-- ==========================================================
-- TABLE 4: LIQUIDITY ALERTS
-- ==========================================================

CREATE TABLE IF NOT EXISTS liquidity_alerts (

    alert_id INTEGER PRIMARY KEY AUTOINCREMENT,

    symbol TEXT NOT NULL,

    timestamp TEXT NOT NULL,

    rule TEXT NOT NULL,

    severity TEXT NOT NULL
        CHECK (
            severity IN (
                'INFO',
                'WARNING',
                'CRITICAL'
            )
        ),

    metric TEXT NOT NULL,

    value REAL,
    threshold REAL,

    title TEXT NOT NULL,
    message TEXT NOT NULL,

    alert_key TEXT NOT NULL,

    data_source TEXT NOT NULL DEFAULT 'UNKNOWN',

    created_at TEXT NOT NULL DEFAULT (
        strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
    )

);


-- ==========================================================
-- APPEND-ONLY SSI QUOTE EVENTS (schema-compatible extension)
-- ==========================================================
CREATE TABLE IF NOT EXISTS ssi_quote_events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    pipeline_received_at TEXT NOT NULL,
    snapshot_id INTEGER NOT NULL,
    snapshot_json TEXT NOT NULL,
    metrics_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY (snapshot_id) REFERENCES market_snapshots(snapshot_id)
);
CREATE INDEX IF NOT EXISTS idx_ssi_events_symbol_time
ON ssi_quote_events(symbol, timestamp DESC, event_id DESC);
CREATE INDEX IF NOT EXISTS idx_ssi_events_snapshot
ON ssi_quote_events(snapshot_id);

-- ==========================================================
-- TABLE 5: DATABASE METADATA
-- ==========================================================

CREATE TABLE IF NOT EXISTS database_metadata (

    key TEXT PRIMARY KEY,
    value TEXT NOT NULL

);


-- ==========================================================
-- INDEXES
-- ==========================================================

CREATE INDEX IF NOT EXISTS
idx_snapshots_symbol_time
ON market_snapshots(symbol, timestamp DESC);

CREATE INDEX IF NOT EXISTS
idx_snapshots_timestamp
ON market_snapshots(timestamp DESC);

CREATE INDEX IF NOT EXISTS
idx_metrics_liquidity_score
ON liquidity_metrics(liquidity_score DESC);

CREATE INDEX IF NOT EXISTS
idx_baselines_symbol_bucket
ON anomaly_baselines(symbol, time_bucket);

CREATE INDEX IF NOT EXISTS
idx_alerts_symbol_time
ON liquidity_alerts(symbol, timestamp DESC);

CREATE INDEX IF NOT EXISTS
idx_alerts_severity_time
ON liquidity_alerts(severity, timestamp DESC);

CREATE INDEX IF NOT EXISTS
idx_alerts_key_time
ON liquidity_alerts(alert_key, timestamp DESC);

"""


# ============================================================
# 5. INITIALIZE DATABASE
# ============================================================

def initialize_database(
    database_path: Optional[str | Path] = None,
) -> None:
    """
    Create all database tables and indexes.

    Safe to call repeatedly on the same schema.

    Note:
    CREATE TABLE IF NOT EXISTS does not migrate
    an existing table when columns change.
    """

    with database_session(database_path) as conn:

        conn.executescript(SCHEMA_SQL)

        existing = conn.execute(
            """
            SELECT value
            FROM database_metadata
            WHERE key = 'schema_version'
            """
        ).fetchone()

        if existing is not None:
            current_version = int(
                existing["value"]
            )

            if current_version != DATABASE_SCHEMA_VERSION:
                raise RuntimeError(
                    "Database schema version mismatch. "
                    f"Expected {DATABASE_SCHEMA_VERSION}, "
                    f"found {current_version}. "
                    "Run a database migration before "
                    "using this schema."
                )

        else:
            conn.execute(
                """
                INSERT INTO database_metadata
                    (key, value)
                VALUES
                    ('schema_version', ?)
                """,
                (
                    str(DATABASE_SCHEMA_VERSION),
                ),
            )


# ============================================================
# 6. DATABASE INSPECTION
# ============================================================

def get_database_tables(
    database_path: Optional[str | Path] = None,
) -> list[str]:
    """
    Return user-defined database table names.
    """

    with database_session(database_path) as conn:

        rows = conn.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """
        ).fetchall()

    return [
        row["name"]
        for row in rows
    ]


def get_database_version(
    database_path: Optional[str | Path] = None,
) -> Optional[int]:
    """
    Read stored database schema version.
    """

    with database_session(database_path) as conn:

        table_exists = conn.execute(
            """
            SELECT 1
            FROM sqlite_master
            WHERE type = 'table'
              AND name = 'database_metadata'
            """
        ).fetchone()

        if table_exists is None:
            return None

        row = conn.execute(
            """
            SELECT value
            FROM database_metadata
            WHERE key = 'schema_version'
            """
        ).fetchone()

    if row is None:
        return None

    return int(row["value"])


# ============================================================
# 7. DATABASE HEALTH CHECK
# ============================================================

def check_database_health(
    database_path: Optional[str | Path] = None,
) -> dict:
    """
    Return a basic database health report.
    """

    with database_session(database_path) as conn:

        integrity = conn.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        foreign_key_issues = conn.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        tables = conn.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """
        ).fetchall()

    return {
        "integrity_check": integrity,
        "foreign_key_issues": len(
            foreign_key_issues
        ),
        "table_count": len(tables),
        "tables": [
            row["name"]
            for row in tables
        ],
        "healthy": (
            integrity == "ok"
            and len(foreign_key_issues) == 0
        ),
    }


# ============================================================
# 8. SELF-TEST
# ============================================================

if __name__ == "__main__":

    import tempfile

    print("=" * 60)
    print("VN30 LIQUIDITY RADAR - DATABASE TEST")
    print("=" * 60)

    # Use a temporary database, not the
    # production database.

    with tempfile.TemporaryDirectory() as temp_dir:

        test_path = (
            Path(temp_dir) / "test_liquidity.db"
        )

        initialize_database(test_path)

        tables = get_database_tables(test_path)

        version = get_database_version(test_path)

        health = check_database_health(test_path)

        print("Database:", test_path)
        print("Tables:", tables)
        print("Schema version:", version)
        print("Health:", health)

        assert len(tables) == 6
        assert version == DATABASE_SCHEMA_VERSION
        assert health["healthy"]

        # Repeated initialization must be safe.
        initialize_database(test_path)

        # Test a committed transaction.
        with database_session(test_path) as conn:
            conn.execute(
                """
                INSERT INTO market_snapshots (
                    symbol,
                    timestamp,
                    data_source
                )
                VALUES (?, ?, ?)
                """,
                (
                    "FPT",
                    "2026-11-06T09:30:00+07:00",
                    "SIMULATED",
                ),
            )

        with database_session(test_path) as conn:
            row = conn.execute(
                """
                SELECT symbol
                FROM market_snapshots
                WHERE symbol = ?
                """,
                ("FPT",),
            ).fetchone()

        assert row is not None
        assert row["symbol"] == "FPT"

        # Test rollback on exception.
        try:
            with database_session(test_path) as conn:
                conn.execute(
                    """
                    INSERT INTO market_snapshots (
                        symbol,
                        timestamp,
                        data_source
                    )
                    VALUES (?, ?, ?)
                    """,
                    (
                        "HPG",
                        "2026-11-06T09:30:00+07:00",
                        "SIMULATED",
                    ),
                )

                raise RuntimeError(
                    "Intentional rollback test"
                )

        except RuntimeError:
            pass

        with database_session(test_path) as conn:
            row = conn.execute(
                """
                SELECT snapshot_id
                FROM market_snapshots
                WHERE symbol = ?
                """,
                ("HPG",),
            ).fetchone()

        assert row is None

    print("=" * 60)
    print("All database checks passed.")
