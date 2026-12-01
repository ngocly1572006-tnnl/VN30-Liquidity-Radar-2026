"""SSI FastConnect V3 read-only VN30 collector with safe subscription diagnostics.

No trading operations. No tokens or full raw frames are printed.
"""
from __future__ import annotations

import json
import os
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import websocket

from .auth import SSIAuthenticator
from config.vn30_symbols import get_vn30_symbols
from .normalizer import normalize_ssi_quote, normalize_ssi_trade, normalize_ssi_room

# Working SSI FastConnect V3 endpoint; environment override is optional.
STREAM_URL = os.getenv('SSI_STREAM_URL', 'wss://stream.ssi.com.vn/ws/v3')
# Individual @tick quote topics have been verified with FPT.
VN30_SYMBOLS = tuple(get_vn30_symbols())
INCLUDE_TRADES = os.getenv('SSI_INCLUDE_TRADES', '0').strip().lower() in ('1', 'true', 'yes')
TOPICS = tuple(f'quote.{symbol}@tick' for symbol in VN30_SYMBOLS) + (
    tuple(f'trade.{symbol}@tick' for symbol in VN30_SYMBOLS) if INCLUDE_TRADES else ()
)
TZ = ZoneInfo('Asia/Ho_Chi_Minh')
IDLE_WARNING_SECONDS = 60
IDLE_RECONNECT_SECONDS = 180


def subscribe_message(topics=TOPICS):
    if not topics or not all(isinstance(t, str) and t.startswith(('quote.', 'trade.', 'room.')) for t in topics):
        raise ValueError('Only market DATA topics are supported')
    return {'method': 'SUBSCRIBE', 'channel': 'DATA', 'topics': list(topics)}


def parse_frame(frame):
    """Return (kind, normalized_data), heartbeat, or None for control/unknown frames."""
    try:
        payload = json.loads(frame) if isinstance(frame, (str, bytes)) else frame
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(payload, dict):
        return None
    if payload.get('method') == 'PING' and payload.get('channel') == 'HEARTBEAT':
        return ('heartbeat', payload)
    data = payload.get('data', payload)
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except ValueError:
            return None
    if not isinstance(data, dict) or not data.get('s'):
        return None
    topic = str(payload.get('topic', payload.get('type', ''))).lower()
    if topic.startswith('quote') or ('bids' in data and 'asks' in data):
        return ('quote', normalize_ssi_quote(data))
    if topic.startswith('room') or ('bq' in data and 'sq' in data):
        return ('room', normalize_ssi_room(data))
    if topic.startswith('trade') or ('p' in data and 'q' in data):
        return ('trade', normalize_ssi_trade(data))
    return None


def _safe_summary(raw):
    """Control-frame diagnostics without credentials, full payloads, or account data."""
    try:
        obj = json.loads(raw) if isinstance(raw, (str, bytes)) else raw
    except (ValueError, UnicodeDecodeError, TypeError):
        return {'format': 'non-JSON'}
    if not isinstance(obj, dict):
        return {'format': type(obj).__name__}
    summary = {k: str(obj[k])[:60] for k in ('method', 'channel', 'topic', 'type', 'status', 'code') if k in obj}
    if 'message' in obj:
        # Do not print arbitrary server message: could contain account/authorization details.
        summary['message_present'] = True
    if str(obj.get('method', '')).upper() == 'LIST_SUBSCRIPTION':
        # Subscription contents can contain account identifiers: print counts only.
        for container in (obj, obj.get('data'), obj.get('message')):
            if isinstance(container, dict):
                for key in ('data', 'trading', 'DATA', 'TRADING'):
                    if isinstance(container.get(key), list):
                        summary[f'{key.lower()}_topic_count'] = len(container[key])
        summary['response_keys'] = sorted(str(k) for k in obj.keys())[:15]
    else:
        data = obj.get('data')
        if isinstance(data, dict):
            summary['data_keys'] = sorted(str(k) for k in data.keys())[:25]
        elif isinstance(data, list):
            summary['data_items'] = len(data)
        else:
            summary['top_level_keys'] = sorted(str(k) for k in obj.keys())[:25]
    return summary


def _subscription_shape(obj):
    """Summarize the observed {data, trading} response without leaking contents."""
    if not isinstance(obj, dict) or not {'data', 'trading'}.issubset(obj):
        return None
    # Do not mistake a market-data message for a subscription listing.
    if any(k in obj for k in ('topic', 's', 'method', 'type')):
        return None
    summary = {'response_keys': sorted(str(k) for k in obj.keys())[:15]}
    for key in ('data', 'trading'):
        value = obj[key]
        summary[f'{key}_type'] = type(value).__name__
        if isinstance(value, (list, dict)):
            summary[f'{key}_count'] = len(value)
            if isinstance(value, dict):
                summary[f'{key}_value_types'] = sorted(set(type(v).__name__ for v in value.values()))[:5]
        elif isinstance(value, str):
            summary[f'{key}_length'] = len(value)
            if key == 'data':
                # Match complete topic identifiers, not arbitrary substrings.
                # This is evidence from the observed server response, but not
                # a guarantee that a market-data feed will publish events.
                import re
                observed = set(re.findall(r'[A-Za-z]+\.[A-Za-z0-9_.@-]+', value.lower()))
                summary['requested_topic_count'] = len(TOPICS)
                summary['matched_requested_topic_count'] = sum(topic.lower() in observed for topic in TOPICS)
                summary['missing_requested_topics'] = [topic for topic in TOPICS if topic.lower() not in observed][:10]
        elif value is None:
            summary[f'{key}_is_null'] = True
    return summary


def _market_session():
    now = datetime.now(TZ)
    minute = now.hour * 60 + now.minute
    return now.weekday() < 5 and 9 * 60 <= minute <= 15 * 60


def capture_vn30(output_path='data/ssi_vn30_stream.jsonl', *,
                 auth=None, max_messages=None, reconnect=True, on_event=None):
    auth = auth or SSIAuthenticator()
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    saved = 0
    callback_errors = 0
    reconnect_delay = 2
    while True:
        ws = None
        received = 0
        ignored = 0
        try:
            token = auth.get_access_token()
            ws = websocket.create_connection(
                STREAM_URL, header=[f'Authorization: Bearer {token}'], timeout=10
            )
            print('[SSI] CONNECTED:', STREAM_URL, flush=True)
            ws.send(json.dumps(subscribe_message()))
            print(f'[SSI] SUBSCRIBE SENT: {len(TOPICS)} per-symbol topics; quotes={len(VN30_SYMBOLS)}, trades={len(TOPICS) - len(VN30_SYMBOLS)}', flush=True)
            ws.send(json.dumps({'method': 'LIST_SUBSCRIPTION'}))
            print('[SSI] LIST_SUBSCRIPTION SENT (checking server-side subscriptions)', flush=True)
            reconnect_delay = 2
            last_frame_at = time.monotonic()
            warned = False
            while True:
                try:
                    raw = ws.recv()
                except websocket.WebSocketTimeoutException:
                    idle = time.monotonic() - last_frame_at
                    print(f'[SSI] WAITING: received={received}, ignored={ignored}, '
                          f'jsonl_saved={saved}, pipeline_errors={callback_errors}, idle={int(idle)}s', flush=True)
                    if idle >= IDLE_WARNING_SECONDS and not warned:
                        print('[SSI] DIAGNOSTIC: no frames after subscribe. Check LIST_SUBSCRIPTION '
                              'response, API scopes, stream endpoint and market session.', flush=True)
                        warned = True
                    if idle >= IDLE_RECONNECT_SECONDS and _market_session():
                        print('[SSI] SILENT CONNECTION during market session; reconnecting and resubscribing', flush=True)
                        raise ConnectionError('No WebSocket frames during market session')
                    continue
                if raw is None or raw == '':
                    raise ConnectionError('WebSocket closed')
                received += 1
                last_frame_at = time.monotonic()
                warned = False
                try:
                    obj = json.loads(raw) if isinstance(raw, (str, bytes)) else raw
                except (ValueError, UnicodeDecodeError):
                    obj = None
                method = str(obj.get('method', '')).upper() if isinstance(obj, dict) else ''
                subscription_shape = _subscription_shape(obj)
                if subscription_shape is not None:
                    ignored += 1
                    print('[SSI] SUBSCRIPTION LIST CANDIDATE:', subscription_shape, flush=True)
                    print('[SSI] NOTE: shape resembles a subscription listing; '
                          'not proof that all requested topics are active.', flush=True)
                    continue
                if method in ('SUBSCRIBE', 'LIST_SUBSCRIPTION', 'UNSUBSCRIBE'):
                    ignored += 1
                    print(f'[SSI] {method} RESPONSE:', _safe_summary(obj), flush=True)
                    if str(obj.get('status', '')).lower() == 'error':
                        print('[SSI] WARNING: server rejected a subscription/control request; '
                              'verify account permissions and topic syntax', flush=True)
                    continue
                try:
                    parsed = parse_frame(obj if obj is not None else raw)
                except (ValueError, TypeError, KeyError, IndexError) as exc:
                    ignored += 1
                    print(f'[SSI] NORMALIZER REJECTED FRAME #{ignored}: {type(exc).__name__}; '
                          f'metadata={_safe_summary(obj if obj is not None else raw)}', flush=True)
                    continue
                if parsed is None:
                    ignored += 1
                    if ignored <= 5 or ignored % 20 == 0:
                        print(f'[SSI] UNRECOGNIZED FRAME #{ignored}:', _safe_summary(obj if obj is not None else raw), flush=True)
                    continue
                kind, data = parsed
                if kind == 'heartbeat':
                    ws.send(json.dumps({'method': 'PONG', 'channel': 'HEARTBEAT',
                                        'time': data.get('time')}))
                    if received <= 5:
                        print('[SSI] HEARTBEAT handled', flush=True)
                    continue
                with output.open('a', encoding='utf-8') as fp:
                    fp.write(json.dumps({'event': kind,
                                         'received_at': datetime.now(TZ).isoformat(),
                                         'data': data}, ensure_ascii=False) + '\n')
                saved += 1
                if on_event is not None:
                    try:
                        on_event(kind, data)
                    except Exception as exc:
                        callback_errors += 1
                        failure = {'received_at': datetime.now(TZ).isoformat(),
                                   'event': kind, 'error_type': type(exc).__name__,
                                   'error': str(exc)[:300], 'data': data}
                        error_path = output.with_name(output.stem + '_pipeline_errors.jsonl')
                        with error_path.open('a', encoding='utf-8') as err_fp:
                            err_fp.write(json.dumps(failure, ensure_ascii=False) + '\n')
                        print(f'[SSI] PIPELINE ERROR #{callback_errors}: {type(exc).__name__}; '
                              f'event backed up in {error_path}', flush=True)
                if saved <= 5 or saved % 100 == 0:
                    print(f'[SSI] JSONL SAVED #{saved}: event={kind}; file={output}; '
                          f'pipeline_errors={callback_errors}', flush=True)
                if max_messages is not None and saved >= max_messages:
                    return saved
        except KeyboardInterrupt:
            print(f'\n[SSI] STOPPED: received={received}, ignored={ignored}, saved={saved}', flush=True)
            return saved
        except (OSError, ConnectionError, websocket.WebSocketException) as exc:
            status = getattr(exc, 'status_code', None)
            print(f'[SSI] DISCONNECTED: {type(exc).__name__}'
                  f'{f" HTTP {status}" if status else ""}; received={received}, '
                  f'ignored={ignored}, saved={saved}', flush=True)
            auth.invalidate()
            if not reconnect:
                raise
            try:
                time.sleep(reconnect_delay)
            except KeyboardInterrupt:
                print(f'\n[SSI] STOPPED: saved={saved}', flush=True)
                return saved
            reconnect_delay = min(reconnect_delay * 2, 60)
        finally:
            if ws is not None:
                ws.close()


