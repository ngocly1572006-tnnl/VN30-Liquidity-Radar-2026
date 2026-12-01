"""Run from repository root: python run_ssi_stream.py"""
from src.ssi_api.websocket import capture_vn30

if __name__ == '__main__':
    print('Listening to SSI VN30 market stream. Press Ctrl+C to stop.')
    print('Output: data/ssi_vn30_stream.jsonl')
    capture_vn30()
