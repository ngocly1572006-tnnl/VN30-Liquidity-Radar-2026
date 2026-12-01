
"""
VN30 LIQUIDITY RADAR
File: scripts/init_database.py

Initialize and inspect the SQLite database.

Features:
- Create database tables and indexes
- Check schema version
- Verify database integrity
- Display table names
- Display basic database statistics

No VPBankS API connection required.

Run from the project root:
    python -m scripts.init_database
"""

import argparse
import sys
from pathlib import Path

from src.data.database import (
    DEFAULT_DATABASE_PATH,
    DATABASE_SCHEMA_VERSION,
    initialize_database,
    get_database_tables,
    get_database_version,
    check_database_health,
)

from src.data.repository import (
    get_database_statistics,
)


# ============================================================
# 1. COMMAND LINE ARGUMENTS
# ============================================================

def parse_arguments():
    parser = argparse.ArgumentParser(
        description=(
            "Initialize and inspect the VN30 "
            "Liquidity Radar SQLite database."
        )
    )

    parser.add_argument(
        "--database",
        type=str,
        default=None,
        help=(
            "Optional SQLite database path. "
            "Defaults to data/vn30_liquidity.db."
        ),
    )

    parser.add_argument(
        "--check-only",
        action="store_true",
        help=(
            "Inspect an existing database "
            "without initializing it."
        ),
    )

    return parser.parse_args()


# ============================================================
# 2. DATABASE REPORT
# ============================================================

def print_database_report(database_path):
    """
    Print schema, table counts and health status.
    """

    tables = get_database_tables(
        database_path
    )

    version = get_database_version(
        database_path
    )

    health = check_database_health(
        database_path
    )

    statistics = get_database_statistics(
        database_path
    )

    print("\nDATABASE INFORMATION")
    print("-" * 60)

    print(f"Path: {database_path}")
    print(f"Schema version: {version}")
    print(
        f"Expected version: "
        f"{DATABASE_SCHEMA_VERSION}"
    )

    print("\nTABLES")
    print("-" * 60)

    for table in tables:
        print(f"  - {table}")

    print("\nRECORD COUNTS")
    print("-" * 60)

    for name, count in statistics.items():
        print(f"  {name}: {count}")

    print("\nDATABASE HEALTH")
    print("-" * 60)

    print(
        f"Integrity check: "
        f"{health['integrity_check']}"
    )

    print(
        f"Foreign key issues: "
        f"{health['foreign_key_issues']}"
    )

    print(
        f"Healthy: {health['healthy']}"
    )

    return (
        health["healthy"]
        and version == DATABASE_SCHEMA_VERSION
    )


# ============================================================
# 3. MAIN
# ============================================================

def main():
    args = parse_arguments()

    database_path = (
        Path(args.database).expanduser().resolve()
        if args.database
        else DEFAULT_DATABASE_PATH
    )

    print("=" * 60)
    print("VN30 LIQUIDITY RADAR")
    print("SQLITE DATABASE INITIALIZATION")
    print("=" * 60)

    try:
        if args.check_only:

            if not database_path.is_file():
                print(
                    "\nERROR: Database does not exist."
                )
                return 1

            print("\nMode: CHECK ONLY")

        else:
            print("\nMode: INITIALIZE")

            initialize_database(
                database_path
            )

            print(
                "Database initialized successfully."
            )

        healthy = print_database_report(
            database_path
        )

        if not healthy:
            print(
                "\nERROR: Database health check failed."
            )
            return 1

        print("\n" + "=" * 60)
        print("DATABASE READY")
        print("=" * 60)

        return 0

    except Exception as exc:
        print(
            f"\nDATABASE ERROR: {exc}",
            file=sys.stderr,
        )
        return 1


# ============================================================
# 4. ENTRY POINT
# ============================================================

if __name__ == "__main__":
    sys.exit(main())
