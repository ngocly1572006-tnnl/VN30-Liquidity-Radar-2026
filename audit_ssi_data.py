"""Read-only audit of VN30 Liquidity Radar SSI data. Run from project root."""
from __future__ import annotations
import argparse
import json
import sqlite3
from collections import Counter
from pathlib import Path
from datetime import date


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--db', default='data/vn30_liquidity.db')
    ap.add_argument('--jsonl', default='data/ssi_vn30_stream.jsonl')
    args = ap.parse_args()
    db = Path(args.db)
    if not db.is_file():
        print(f'[AUDIT] Database not found: {db.resolve()}')
        return 1
    from config.vn30_symbols import get_vn30_symbols
    expected = set(get_vn30_symbols(date.today()))
    conn = sqlite3.connect(db.resolve().as_uri() + '?mode=ro', uri=True, timeout=15)
    conn.row_factory = sqlite3.Row
    try:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for t in ('market_snapshots', 'liquidity_metrics'):
            if t not in tables:
                print(f'[AUDIT] Missing table: {t}')
                return 2
        s_cols = {r[1] for r in conn.execute('PRAGMA table_info(market_snapshots)')}
        m_cols = {r[1] for r in conn.execute('PRAGMA table_info(liquidity_metrics)')}
        print('[AUDIT] READ-ONLY; no collector files or database rows modified')
        print('[AUDIT] Database:', db.resolve())
        counts = conn.execute('''SELECT (SELECT COUNT(*) FROM market_snapshots) s,
           (SELECT COUNT(*) FROM liquidity_metrics) m,
           (SELECT COUNT(*) FROM market_snapshots WHERE data_source='SSI') ssi''').fetchone()
        print(f'[AUDIT] Rows: snapshots={counts["s"]}, SSI_snapshots={counts["ssi"]}, metrics={counts["m"]}')
        coverage = {r['symbol']: r['n'] for r in conn.execute('''SELECT symbol, COUNT(*) n FROM market_snapshots
           WHERE data_source='SSI' GROUP BY symbol ORDER BY symbol''')}
        observed = set(coverage)
        print(f'[AUDIT] VN30 coverage: {len(expected & observed)}/{len(expected)}')
        print('[AUDIT] Missing VN30 symbols:', ', '.join(sorted(expected - observed)) or 'NONE')
        print('[AUDIT] Unexpected SSI symbols:', ', '.join(sorted(observed - expected)) or 'NONE')
        print('[AUDIT] SSI rows per symbol:', ', '.join(f'{s}={coverage[s]}' for s in sorted(coverage)))
        times = conn.execute("SELECT MIN(timestamp) lo, MAX(timestamp) hi FROM market_snapshots WHERE data_source='SSI'").fetchone()
        print('[AUDIT] SSI timestamp range (UTC):', times['lo'], 'to', times['hi'])
        orphan = conn.execute('''SELECT COUNT(*) FROM market_snapshots s LEFT JOIN liquidity_metrics m
           ON s.snapshot_id=m.snapshot_id WHERE s.data_source='SSI' AND m.snapshot_id IS NULL''').fetchone()[0]
        print('[AUDIT] SSI snapshots without metrics:', orphan)
        invalid_conditions = []
        if {'bid1','ask1'}.issubset(s_cols):
            invalid_conditions += ["bid1 IS NULL OR ask1 IS NULL", 'bid1 <= 0 OR ask1 <= 0', 'bid1 > ask1']
        for i in range(1,4):
            for side in ('bid','ask'):
                name = f'{side}_volume{i}'
                if name in s_cols:
                    invalid_conditions.append(f'{name} IS NULL OR {name} < 0')
        if invalid_conditions:
            invalid = conn.execute("SELECT COUNT(*) FROM market_snapshots WHERE data_source='SSI' AND (" + ' OR '.join('('+x+')' for x in invalid_conditions) + ')').fetchone()[0]
            print('[AUDIT] SSI rows with invalid/missing basic book values:', invalid)
        if {'bid1','ask1'}.issubset(s_cols):
            vals = conn.execute("SELECT MIN(bid1), MAX(bid1), MIN(ask1), MAX(ask1) FROM market_snapshots WHERE data_source='SSI'").fetchone()
            print('[AUDIT] Raw stored price range (unit NOT verified):', tuple(vals))
        if 'relative_spread_bps' in m_cols:
            row = conn.execute('''SELECT COUNT(*) n, MIN(m.relative_spread_bps) lo, MAX(m.relative_spread_bps) hi
              FROM market_snapshots s JOIN liquidity_metrics m ON s.snapshot_id=m.snapshot_id
              WHERE s.data_source='SSI' AND m.relative_spread_bps IS NOT NULL''').fetchone()
            print('[AUDIT] Spread bps count/min/max:', row['n'], row['lo'], row['hi'])
        for metric in ('obi','total_depth_volume','total_depth_value','slippage_bps','liquidity_is_valid'):
            if metric in m_cols:
                row = conn.execute(f'''SELECT COUNT(m.{metric}) n, MIN(m.{metric}) lo, MAX(m.{metric}) hi
                 FROM market_snapshots s JOIN liquidity_metrics m ON s.snapshot_id=m.snapshot_id
                 WHERE s.data_source='SSI' ''').fetchone()
                print(f'[AUDIT] {metric}: count={row["n"]}, min={row["lo"]}, max={row["hi"]}')
        p = Path(args.jsonl)
        if p.exists():
            total = malformed = 0
            kinds = Counter()
            with p.open('r', encoding='utf-8') as fh:
                for line in fh:
                    if not line.strip():
                        continue
                    total += 1
                    try:
                        item = json.loads(line)
                        kinds[str(item.get('event', item.get('kind', 'unknown'))) if isinstance(item, dict) else 'non_dict'] += 1
                    except (json.JSONDecodeError, UnicodeDecodeError):
                        malformed += 1
            print(f'[AUDIT] JSONL: lines={total}, malformed={malformed}, event_types={dict(kinds)}')
            print('[AUDIT] Note: JSONL line count may differ from SQLite because SQLite deduplicates symbol+timestamp+source.')
        else:
            print('[AUDIT] JSONL file not found:', p)
        print('[AUDIT] Price multiplier and metric formulas still require independent validation.')
        return 0
    finally:
        conn.close()

if __name__ == '__main__':
    raise SystemExit(main())
