
from pathlib import Path
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import csv
import random

from config.vn30_symbols import get_vn30_symbols


# ==========================================
# VN30 LIQUIDITY RADAR - DEMO DATA GENERATOR
# ==========================================

random.seed(42)

OUTPUT_PATH = Path("data_sample/sample_snapshots.csv")
OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

SYMBOLS = get_vn30_symbols()
TIMEZONE = ZoneInfo("Asia/Ho_Chi_Minh")

# Example trading session for simulated data
TRADING_DATE = datetime(2026, 11, 6, tzinfo=TIMEZONE)

TIME_BUCKETS = [
    (9, 15),
    (9, 30),
    (10, 0),
    (10, 30),
    (11, 0),
    (13, 15),
    (13, 30),
    (14, 0),
    (14, 15),
]

FIELDS = [
    "timestamp",
    "symbol",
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
]

rows = []

for symbol in SYMBOLS:
    # Synthetic reference price in VND
    reference_price = random.randrange(
        15000, 120001, 100
    )

    for hour, minute in TIME_BUCKETS:
        timestamp = TRADING_DATE.replace(
            hour=hour,
            minute=minute,
            second=0
        )

        mid = reference_price + random.randint(
            -15, 15
        ) * 100

        bid1 = mid - 100
        bid2 = mid - 200
        bid3 = mid - 300

        ask1 = mid + 100
        ask2 = mid + 200
        ask3 = mid + 300

        row = {
            "timestamp": timestamp.isoformat(),
            "symbol": symbol,
            "bid1": bid1,
            "bid2": bid2,
            "bid3": bid3,
            "ask1": ask1,
            "ask2": ask2,
            "ask3": ask3,
            "bid_volume1": random.randint(100, 5000),
            "bid_volume2": random.randint(100, 5000),
            "bid_volume3": random.randint(100, 5000),
            "ask_volume1": random.randint(100, 5000),
            "ask_volume2": random.randint(100, 5000),
            "ask_volume3": random.randint(100, 5000),
            "foreign_buy_volume": random.randint(
                0, 20000
            ),
            "foreign_sell_volume": random.randint(
                0, 20000
            ),
            "data_source": "SIMULATED",
        }

        rows.append(row)

with OUTPUT_PATH.open(
    "w",
    newline="",
    encoding="utf-8-sig"
) as file:
    writer = csv.DictWriter(
        file,
        fieldnames=FIELDS
    )

    writer.writeheader()
    writer.writerows(rows)

print("=" * 50)
print("VN30 LIQUIDITY RADAR - DEMO DATA")
print("=" * 50)
print(f"Symbols: {len(SYMBOLS)}")
print(f"Time buckets: {len(TIME_BUCKETS)}")
print(f"Total snapshots: {len(rows)}")
print(f"Output: {OUTPUT_PATH}")
print("Data source: SIMULATED")
print("=" * 50)
