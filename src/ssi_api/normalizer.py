"""Normalize documented SSI V3 quote, trade, and foreign-room payloads.

Prices are left in SSI's published units; do not scale without verifying
actual payloads. Missing order-book levels are None, not fabricated zeros.
"""
from __future__ import annotations
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo('Asia/Ho_Chi_Minh')

def _number(value):
    if value is None or value == '':
        return None
    return float(value)

def _timestamp(record):
    raw = record.get('t')
    if raw:
        try:
            return datetime.strptime(raw, '%Y/%m/%d %H:%M:%S').replace(tzinfo=TZ).isoformat()
        except ValueError:
            pass
    return datetime.now(TZ).isoformat()

def normalize_ssi_quote(record):
    if not isinstance(record, dict) or not record.get('s'):
        raise ValueError('Quote must contain symbol s')
    result = {'symbol': str(record['s']).upper(), 'timestamp': _timestamp(record), 'source': 'SSI'}
    for side, prefix in (('bids','bid'),('asks','ask')):
        levels = record.get(side) or []
        if not isinstance(levels, list):
            raise ValueError(f'{side} must be a list')
        for i in range(3):
            level = levels[i] if i < len(levels) else None
            if level is not None and (not isinstance(level, (list, tuple)) or len(level) < 2):
                raise ValueError(f'Invalid {side} level {i+1}')
            result[f'{prefix}{i+1}'] = _number(level[0]) if level else None
            result[f'{prefix}_volume{i+1}'] = _number(level[1]) if level else None
    return result

def normalize_ssi_trade(record):
    return {'symbol': str(record['s']).upper(), 'timestamp': _timestamp(record),
            'source': 'SSI', 'last_price': _number(record.get('p')),
            'last_volume': _number(record.get('q')),
            'total_volume': _number(record.get('v')),
            'trade_side': record.get('si')}

def normalize_ssi_room(record):
    return {'symbol': str(record['s']).upper(), 'timestamp': _timestamp(record),
            'source': 'SSI', 'foreign_buy_volume': _number(record.get('bq')),
            'foreign_sell_volume': _number(record.get('sq')),
            'foreign_buy_value': _number(record.get('bv')),
            'foreign_sell_value': _number(record.get('sv'))}
