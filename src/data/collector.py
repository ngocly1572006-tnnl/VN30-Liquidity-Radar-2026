"""Provider-neutral snapshot ingestion for VN30 Liquidity Radar.

Feed this with payloads from an authenticated VPBankS/SSI client after verifying
provider field names and units. No trading endpoints are used.
"""
from __future__ import annotations

from datetime import datetime
from math import isfinite
from zoneinfo import ZoneInfo
from typing import Mapping

from src.data.database import initialize_database
from src.data.repository import save_market_snapshot

VN_TZ = ZoneInfo('Asia/Ho_Chi_Minh')
PRICES = ('bid1','bid2','bid3','ask1','ask2','ask3')
VOLUMES = ('bid_volume1','bid_volume2','bid_volume3','ask_volume1','ask_volume2','ask_volume3')
OPTIONAL = ('foreign_buy_volume','foreign_sell_volume')


def normalize_snapshot(raw: Mapping, mapping: Mapping[str, str], source: str) -> dict:
    """Map verified provider fields into the existing SQLite snapshot schema.

    mapping keys are canonical field names; values are raw provider field names.
    Timestamp must contain timezone info, or is interpreted as Vietnam local time.
    Provider prices MUST already be converted to VND/share, volumes to shares.
    """
    if source.upper() not in ('VPBANKS', 'SSI'):
        raise ValueError('source must be VPBANKS or SSI')
    required = ('symbol', 'timestamp', *PRICES, *VOLUMES)
    missing = [key for key in required if key not in mapping or mapping[key] not in raw]
    if missing:
        raise ValueError(f'Missing mapped fields: {missing}')
    from pandas import Timestamp
    ts = Timestamp(raw[mapping['timestamp']])
    if ts is Timestamp('NaT') or ts is None or str(ts) == 'NaT':
        raise ValueError('Invalid timestamp')
    if ts.tzinfo is None:
        ts = ts.tz_localize(VN_TZ)
    ts = ts.tz_convert(VN_TZ)
    out = {'symbol': str(raw[mapping['symbol']]).strip().upper(),
           'timestamp': ts.isoformat(), 'data_source': source.upper(), 'snapshot_valid': 1}
    if not out['symbol']:
        raise ValueError('Empty symbol')
    for key in (*PRICES, *VOLUMES):
        value = raw[mapping[key]]
        if isinstance(value, bool):
            raise ValueError(f'Invalid {key}')
        try:
            number = float(value)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(f'Invalid {key}') from exc
        if not isfinite(number) or number < 0 or (key in PRICES and number == 0):
            raise ValueError(f'Invalid {key}')
        if key in VOLUMES and not number.is_integer():
            raise ValueError(f'{key} must be whole shares')
        out[key] = int(number) if key in VOLUMES else number
    if not (out['bid1'] > out['bid2'] > out['bid3'] and out['ask1'] < out['ask2'] < out['ask3'] and out['bid1'] <= out['ask1']):
        raise ValueError('Invalid or crossed 3-level order book')
    if sum(out[k] for k in VOLUMES) == 0:
        raise ValueError('Empty order book')
    for key in OPTIONAL:
        if key in mapping and mapping[key] in raw:
            value = float(raw[mapping[key]])
            if not isfinite(value) or value < 0 or not value.is_integer():
                raise ValueError(f'Invalid {key}')
            out[key] = int(value)
    return out


def ingest_snapshot(raw: Mapping, mapping: Mapping[str, str], source: str, database_path=None) -> int:
    """Validate then persist. Existing repository deduplicates by symbol/time/source."""
    normalized = normalize_snapshot(raw, mapping, source)
    initialize_database(database_path)
    return save_market_snapshot(normalized, database_path=database_path)
