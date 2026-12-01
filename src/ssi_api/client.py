"""SSI FastConnect V3 read-only market-data REST client."""
from __future__ import annotations
import requests
from .auth import SSIAuthenticator

BASE_URL = 'https://api.ssi.com.vn'
PATHS = {'securities': '/api/v3/data/securitiesByBoard',
         'summary': '/api/v3/data/securitiesSummary',
         'ohlc': '/api/v3/data/ohlc',
         'indices': '/api/v3/data/indexList'}

class SSIDataError(RuntimeError):
    pass

class SSIReadOnlyClient:
    def __init__(self, auth=None, session=None, timeout=15):
        self.auth = auth if auth is not None else SSIAuthenticator()
        self.session = session if session is not None else requests.Session()
        self.timeout = timeout

    def _get(self, endpoint, params=None):
        if endpoint not in PATHS:
            raise ValueError('Unsupported read-only market endpoint')
        for attempt in range(2):
            try:
                response = self.session.get(BASE_URL + PATHS[endpoint],
                    params=params, headers={**self.auth.authorization_headers(),
                    'Accept': 'application/json'}, timeout=self.timeout,
                    allow_redirects=False)
            except requests.RequestException as exc:
                raise SSIDataError('Cannot connect to SSI Market Data') from exc
            if response.status_code == 401 and attempt == 0:
                self.auth.invalidate()
                continue
            if response.status_code != 200:
                raise SSIDataError(f'SSI Market Data HTTP {response.status_code}')
            try:
                return response.json()
            except ValueError as exc:
                raise SSIDataError('SSI Market Data returned invalid JSON') from exc
        raise SSIDataError('Authentication retry failed')

    def securities_by_index(self, index='VN30'):
        return self._get('securities', {'index': index})

    def securities_by_board(self, board='HOSE'):
        return self._get('securities', {'board': board})

    def securities_summary(self, symbol, from_date, to_date, page_number=1, page_size=100):
        return self._get('summary', {'symbol': symbol, 'from': from_date,
            'to': to_date, 'pageNumber': page_number, 'pageSize': page_size})

    def ohlc(self, symbol, from_date, to_date, timeframe='1d'):
        if timeframe not in ('1m','3m','5m','15m','30m','1h','1d'):
            raise ValueError('Invalid OHLC timeframe')
        return self._get('ohlc', {'symbol': symbol, 'from': from_date,
            'to': to_date, 'timeFrame': timeframe})

    def index_list(self):
        return self._get('indices')
