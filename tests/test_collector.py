import sqlite3
from src.data.collector import ingest_snapshot, normalize_snapshot


def test_ingest_and_deduplicate(tmp_path):
    raw = {'ticker': 'FPT', 'time': '2026-11-18T09:30:00+07:00'}
    fields = ['bid1','bid2','bid3','ask1','ask2','ask3', 'bid_volume1','bid_volume2','bid_volume3','ask_volume1','ask_volume2','ask_volume3']
    vals = [100000,99900,99800,100100,100200,100300,100,200,300,200,300,400]
    raw.update(zip(fields, vals))
    mapping = {'symbol':'ticker', 'timestamp':'time', **{k:k for k in fields}}
    db = tmp_path/'test.db'
    first = ingest_snapshot(raw, mapping, 'VPBANKS', db)
    assert first == ingest_snapshot(raw, mapping, 'VPBANKS', db)
    with sqlite3.connect(db) as conn:
        assert conn.execute('select count(*) from market_snapshots').fetchone()[0] == 1
    assert normalize_snapshot(raw, mapping, 'SSI')['data_source'] == 'SSI'
