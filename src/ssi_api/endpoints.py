"""Verified read-only VPBankS NeoAPI market-data endpoints."""
AUTH_URL = "https://external.vpbanks.com.vn/auth/token"
MARKET_BASE_URL = "https://neoapi.vpbanks.com.vn/neo-api"
STOCK_DETAIL_PATH = "/stock/stockDetail"
MARKET_STATUS_PATH = "/market/marketStatus"


def stock_detail_path() -> str:
    """Compatibility helper for earlier code."""
    return STOCK_DETAIL_PATH
