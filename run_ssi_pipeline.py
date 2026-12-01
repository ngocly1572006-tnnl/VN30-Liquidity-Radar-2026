"""Run from project root: python -u run_ssi_pipeline.py

Collect SSI WebSocket market events, save JSONL, persist valid 3-level books
and calculate Spread/OBI/Depth/BUY slippage in the existing SQLite database.
Stop with Ctrl+C. Requires valid SSI credentials in .env.
"""
from src.ssi_api.websocket import capture_vn30
from ssi_pipeline import SSIPipeline


def main():
    pipeline = SSIPipeline()
    print('[PIPELINE] SSI live collector started. Stop with Ctrl+C.', flush=True)
    print('[PIPELINE] Price unit must be verified before trusting monetary metrics.', flush=True)
    try:
        capture_vn30(on_event=pipeline.handle_event)
    finally:
        print('[PIPELINE] Summary:', pipeline.stats, flush=True)


if __name__ == '__main__':
    main()
