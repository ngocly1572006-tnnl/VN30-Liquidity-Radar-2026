"""SSI read-only market event -> validated SQLite snapshot + finance metrics.

No synthetic LIVE data. Incomplete books are skipped, not filled with guesses.
Set SSI_PRICE_MULTIPLIER only after confirming the actual SSI price unit.

Liquidity Score V2 is EXPERIMENTAL, calibrated to pooled observations from
2026-11-19. liquidity_is_valid indicates complete formula inputs ONLY; it does
not certify that the calibration, SSI units, or model have been validated.
Set SSI_ENABLE_EXPERIMENTAL_SCORE=0 to disable score calculation.
"""
from __future__ import annotations

import os
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from math import isfinite
from src.data.collector import normalize_snapshot
from src.data.database import initialize_database
from src.data.repository import save_snapshot_with_metrics
from src.finance.spread import calculate_spread
from src.finance.obi import calculate_obi
from src.finance.depth import calculate_depth
from src.finance.slippage import calculate_slippage
from src.finance.liquidity_score_v2 import calculate_liquidity_score_v2

FIELDS = ('symbol', 'timestamp', 'bid1', 'bid2', 'bid3', 'ask1', 'ask2', 'ask3',
          'bid_volume1', 'bid_volume2', 'bid_volume3', 'ask_volume1', 'ask_volume2', 'ask_volume3')
PRICE_FIELDS = ('bid1', 'bid2', 'bid3', 'ask1', 'ask2', 'ask3')


def make_snapshot(quote: dict, multiplier: float = 1.0) -> dict | None:
    """Validate a complete order book; return None for incomplete/unusable frames."""
    if not isfinite(multiplier) or multiplier <= 0:
        raise ValueError('Price multiplier must be positive and finite')
    if not isinstance(quote, dict) or any(quote.get(k) is None for k in FIELDS):
        return None
    raw = dict(quote)
    try:
        for k in PRICE_FIELDS:
            raw[k] = float(raw[k]) * multiplier
        return normalize_snapshot(raw, {k: k for k in FIELDS}, 'SSI')
    except (ValueError, TypeError, OverflowError):
        return None


def calculate_metrics(snapshot: dict, order_volume: int = 1000,
                      *, enable_experimental_score: bool = True) -> dict:
    bids = [snapshot[f'bid{i}'] for i in range(1, 4)]
    asks = [snapshot[f'ask{i}'] for i in range(1, 4)]
    bvol = [snapshot[f'bid_volume{i}'] for i in range(1, 4)]
    avol = [snapshot[f'ask_volume{i}'] for i in range(1, 4)]
    spread = calculate_spread(bids[0], asks[0])
    obi = calculate_obi(bvol, avol)
    depth = calculate_depth(bids, asks, bvol, avol)
    slip = calculate_slippage('BUY', order_volume, bids, asks, bvol, avol)
    if not all((spread.is_valid, obi.is_valid, depth.is_valid, slip.is_valid)):
        raise ValueError('Invalid finance metrics')

    metrics = {
        'mid_price': spread.mid_price, 'absolute_spread': spread.absolute_spread,
        'relative_spread_bps': spread.relative_spread_bps,
        'obi': obi.obi, 'weighted_obi': obi.weighted_obi,
        'bid_depth_volume': depth.bid_depth_volume, 'ask_depth_volume': depth.ask_depth_volume,
        'total_depth_volume': depth.total_depth_volume,
        'bid_depth_value': depth.bid_depth_value, 'ask_depth_value': depth.ask_depth_value,
        'total_depth_value': depth.total_depth_value,
        'depth_ratio': depth.depth_ratio, 'depth_imbalance': depth.depth_imbalance,
        'slippage_bps': slip.slippage_bps, 'slippage_fill_ratio': slip.fill_ratio,
        'slippage_fully_filled': int(slip.fully_filled),
    }
    if enable_experimental_score:
        # Experimental score, not a validated investment/trading signal.
        result = calculate_liquidity_score_v2(metrics)
        metrics.update(result.as_metrics())
    else:
        metrics.update({
            'liquidity_score': None, 'liquidity_label': None,
            'spread_score': None, 'depth_score': None, 'slippage_score': None,
            'weight_coverage': 0.0, 'liquidity_is_valid': 0,
        })
    return metrics


class SSIPipeline:
    def __init__(self, database_path=None, price_multiplier: float | None = None):
        self.database_path = database_path
        self.multiplier = (float(os.getenv('SSI_PRICE_MULTIPLIER', '1'))
                           if price_multiplier is None else float(price_multiplier))
        if not isfinite(self.multiplier) or self.multiplier <= 0:
            raise ValueError('Invalid SSI_PRICE_MULTIPLIER')
        score_setting = os.getenv('SSI_ENABLE_EXPERIMENTAL_SCORE', '1').strip().lower()
        if score_setting not in ('1', '0', 'true', 'false', 'yes', 'no', 'on', 'off'):
            raise ValueError('SSI_ENABLE_EXPERIMENTAL_SCORE must be true or false')
        self.enable_experimental_score = score_setting in ('1', 'true', 'yes', 'on')
        initialize_database(database_path)
        self.stats = {'quotes': 0, 'saved': 0, 'skipped': 0, 'other_events': 0, 'errors': 0}
        self.skip_reasons = Counter()
        self.reject_log = Path('data/ssi_rejected_quotes.jsonl')
        print('[PIPELINE] Experimental Liquidity Score V2: '
              + ('ENABLED (not model-validated)' if self.enable_experimental_score else 'DISABLED'),
              flush=True)

    def _record_issue(self, reason: str, data: dict, *, error: bool = False):
        """Durably log rejected normalized quotes for offline diagnosis/replay."""
        self.skip_reasons[reason] += 1
        self.reject_log.parent.mkdir(parents=True, exist_ok=True)
        record = {
            'recorded_at': datetime.now(timezone.utc).isoformat(),
            'reason': reason,
            'symbol': data.get('symbol') if isinstance(data, dict) else None,
            'field_keys': sorted(str(k) for k in data) if isinstance(data, dict) else [],
            'missing_fields': [k for k in FIELDS if not isinstance(data, dict) or data.get(k) is None],
        }
        with self.reject_log.open('a', encoding='utf-8') as fp:
            fp.write(json.dumps(record, ensure_ascii=False) + '\n')
        count = self.stats['errors' if error else 'skipped']
        if count <= 5 or count % 100 == 0:
            print(f'[PIPELINE] {"ERROR" if error else "SKIPPED"} #{count}: {reason}; '
                  f'missing={record["missing_fields"]}; symbol={record["symbol"]}', flush=True)

    def handle_event(self, kind: str, data: dict):
        if kind != 'quote':
            self.stats['other_events'] += 1
            return
        self.stats['quotes'] += 1
        snapshot = make_snapshot(data, self.multiplier)
        if snapshot is None:
            self.stats['skipped'] += 1
            self._record_issue('missing_fields' if any(data.get(k) is None for k in FIELDS) else
                               'invalid_book_or_units', data)
            return
        try:
            # Compute before persisting, so invalid metrics never create orphan snapshots.
            metrics = calculate_metrics(snapshot,
                                        enable_experimental_score=self.enable_experimental_score)
            save_snapshot_with_metrics(
                snapshot, metrics, database_path=self.database_path,
                record_ssi_event=True,
                pipeline_received_at=datetime.now(timezone.utc).isoformat(),
            )
        except Exception as exc:
            self.stats['errors'] += 1
            self._record_issue(f'{type(exc).__name__}: {str(exc)[:160]}', data, error=True)
            raise  # WebSocket layer records this failure; the event remains in JSONL.
        self.stats['saved'] += 1
        if self.stats['saved'] <= 5 or self.stats['saved'] % 100 == 0:
            print(f'[PIPELINE] SQLITE SAVED #{self.stats["saved"]}: {snapshot["symbol"]}', flush=True)
