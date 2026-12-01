"""Compare V1 and V2 on recent SQLite rows. Read-only; never edits collector."""
from __future__ import annotations

import argparse
import sqlite3
from collections import defaultdict
from statistics import pstdev

from src.finance.liquidity_score import calculate_liquidity_score
from src.finance.liquidity_score_v2 import calculate_liquidity_score_v2

FIELDS = ('relative_spread_bps', 'total_depth_value', 'slippage_bps', 'slippage_fill_ratio')


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', default='data/vn30_liquidity.db')
    parser.add_argument('--limit', type=int, default=200, help='Most recent rows per symbol')
    args = parser.parse_args()
    if args.limit < 2:
        parser.error('--limit must be >= 2')

    # Use SQLite window functions so sampling is limited per symbol, not globally.
    sql = '''
    WITH ranked AS (
      SELECT s.symbol, s.timestamp, m.relative_spread_bps, m.total_depth_value,
             m.slippage_bps, m.slippage_fill_ratio,
             ROW_NUMBER() OVER (
                 PARTITION BY s.symbol ORDER BY s.timestamp DESC, s.snapshot_id DESC
             ) AS rn
      FROM market_snapshots s
      JOIN liquidity_metrics m ON m.snapshot_id = s.snapshot_id
      WHERE s.data_source = 'SSI'
    )
    SELECT symbol, timestamp, relative_spread_bps, total_depth_value,
           slippage_bps, slippage_fill_ratio
    FROM ranked WHERE rn <= ?
    ORDER BY symbol, timestamp DESC
    '''
    with sqlite3.connect(f'file:{args.db}?mode=ro', uri=True) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(sql, (args.limit,)).fetchall()

    by_symbol = defaultdict(list)
    for row in rows:
        metrics = {field: row[field] for field in FIELDS}
        v1 = calculate_liquidity_score(metrics)
        v2 = calculate_liquidity_score_v2(metrics)
        by_symbol[row['symbol']].append((row['timestamp'], v1, v2))

    print('VN30 LIQUIDITY SCORE V1 vs V2 — READ ONLY')
    print('Experimental soft-tail V2; same weights, same pooled calibration anchors.')
    print('Latest rows per symbol are not synchronized. No SQLite writes.\n')
    print(f"{'Symbol':<7} {'N':>4} {'V1':>7} {'V2':>7} {'Delta':>7} "
          f"{'Std V1':>8} {'Std V2':>8} {'S0/100 V1':>10} {'D0/100 V1':>10}")
    print('-' * 90)
    valid_total = 0
    for symbol, records in sorted(by_symbol.items()):
        valid = [(a, b) for _, a, b in records
                 if a.liquidity_is_valid and b.liquidity_is_valid]
        if not valid:
            print(f'{symbol:<7} NO VALID SAMPLES')
            continue
        valid_total += len(valid)
        latest_v1, latest_v2 = valid[0]
        x = [a.liquidity_score for a, _ in valid]
        y = [b.liquidity_score for _, b in valid]
        spread_clip = sum(a.spread_score in (0, 100) for a, _ in valid)
        depth_clip = sum(a.depth_score in (0, 100) for a, _ in valid)
        print(f'{symbol:<7} {len(valid):>4} {latest_v1.liquidity_score:>7.2f} '
              f'{latest_v2.liquidity_score:>7.2f} '
              f'{latest_v2.liquidity_score-latest_v1.liquidity_score:>+7.2f} '
              f'{pstdev(x):>8.2f} {pstdev(y):>8.2f} '
              f'{spread_clip:>4}/{len(valid):<5} {depth_clip:>4}/{len(valid):<5}')
    print(f'\nSymbols: {len(by_symbol)} | Valid paired observations: {valid_total}')
    print('NOTE: V2 soft tails reduce hard clipping; they do not guarantee a better signal.')
    print('Check LPB, GAS, MBB and SHB before selecting a production score.')


if __name__ == '__main__':
    main()
