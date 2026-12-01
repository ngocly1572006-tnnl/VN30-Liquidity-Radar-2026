
"""
VN30 LIQUIDITY RADAR
Module: config/settings.py

Purpose:
- Load environment variables securely
- Configure DEMO and LIVE modes
- Manage API, database, dashboard and logging settings
- Validate application configuration

This module DOES NOT connect to VPBankS NEO API.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
from zoneinfo import ZoneInfo

from dotenv import load_dotenv


# ============================================================
# 1. PROJECT PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

ENV_FILE = BASE_DIR / ".env"

load_dotenv(dotenv_path=ENV_FILE, override=False)


# ============================================================
# 2. HELPER FUNCTIONS
# ============================================================

def get_env_bool(name: str, default: bool = False) -> bool:
    """Read a boolean environment variable safely."""
    value = os.getenv(name)

    if value is None:
        return default

    normalized = value.strip().lower()

    if normalized in {"true", "1", "yes", "on"}:
        return True

    if normalized in {"false", "0", "no", "off"}:
        return False

    raise ValueError(
        f"Invalid boolean value for {name}. "
        "Use true/false, 1/0, yes/no or on/off."
    )


def get_env_int(
    name: str,
    default: int,
    minimum: int = 0
) -> int:
    """Read an integer environment variable with validation."""
    raw_value = os.getenv(name, str(default))

    try:
        value = int(raw_value)
    except ValueError as exc:
        raise ValueError(
            f"{name} must be an integer."
        ) from exc

    if value < minimum:
        raise ValueError(
            f"{name} must be >= {minimum}."
        )

    return value


def resolve_project_path(value: str) -> Path:
    """Resolve a local path relative to the project root."""
    path = Path(value).expanduser()

    if not path.is_absolute():
        path = BASE_DIR / path

    return path.resolve()


# ============================================================
# 3. APPLICATION SETTINGS
# ============================================================

@dataclass(frozen=True)
class AppSettings:
    app_name: str = field(
        default_factory=lambda: os.getenv(
            "APP_NAME",
            "VN30 Liquidity Radar"
        )
    )

    environment: str = field(
        default_factory=lambda: os.getenv(
            "APP_ENV",
            "development"
        ).strip().lower()
    )

    timezone_name: str = field(
        default_factory=lambda: os.getenv(
            "APP_TIMEZONE",
            "Asia/Ho_Chi_Minh"
        )
    )

    demo_mode: bool = field(
        default_factory=lambda: get_env_bool(
            "DEMO_MODE",
            True
        )
    )

    offline_mode: bool = field(
        default_factory=lambda: get_env_bool(
            "OFFLINE_MODE",
            False
        )
    )

    @property
    def mode(self) -> str:
        if self.offline_mode:
            return "OFFLINE"
        return "DEMO" if self.demo_mode else "LIVE"

    @property
    def timezone(self) -> ZoneInfo:
        return ZoneInfo(self.timezone_name)


# ============================================================
# 4. VPBANKS NEO API SETTINGS
# ============================================================

@dataclass(frozen=True)
class APISettings:
    username: Optional[str] = field(
        default_factory=lambda: os.getenv(
            "VPBANKS_USERNAME"
        )
    )

    password: Optional[str] = field(
        default_factory=lambda: os.getenv(
            "VPBANKS_PASSWORD"
        )
    )

    base_url: str = field(
        default_factory=lambda: os.getenv(
            "NEO_API_BASE_URL",
            "https://external.vpbanks.com.vn"
        ).rstrip("/")
    )

    timeout: int = field(
        default_factory=lambda: get_env_int(
            "NEO_API_TIMEOUT",
            15,
            minimum=1
        )
    )

    max_retries: int = field(
        default_factory=lambda: get_env_int(
            "NEO_API_MAX_RETRIES",
            3,
            minimum=0
        )
    )

    ws_url: str = field(
        default_factory=lambda: os.getenv(
            "NEO_WS_URL",
            ""
        ).strip()
    )

    ws_reconnect_delay: int = field(
        default_factory=lambda: get_env_int(
            "NEO_WS_RECONNECT_DELAY",
            5,
            minimum=1
        )
    )

    def validate_live_credentials(self) -> None:
        """Check selected provider credentials in LIVE mode."""
        provider = os.getenv("MARKET_DATA_PROVIDER", "SSI").strip().upper()
        if provider == "SSI":
            if not os.getenv("SSI_API_KEY") or not os.getenv("SSI_API_SECRET"):
                raise ValueError("LIVE mode requires SSI_API_KEY and SSI_API_SECRET")
        elif provider == "VPBANKS":
            if not self.username or not self.password:
                raise ValueError("LIVE mode requires VPBANKS_USERNAME and VPBANKS_PASSWORD")
        else:
            raise ValueError("MARKET_DATA_PROVIDER must be SSI or VPBANKS")


# ============================================================
# 5. DATABASE SETTINGS
# ============================================================

@dataclass(frozen=True)
class DatabaseSettings:
    path: Path = field(
        default_factory=lambda: resolve_project_path(
            os.getenv(
                "DATABASE_PATH",
                "data/vn30_liquidity.db"
            )
        )
    )

    @property
    def directory(self) -> Path:
        return self.path.parent


# ============================================================
# 6. DATA COLLECTION SETTINGS
# ============================================================

@dataclass(frozen=True)
class CollectionSettings:
    interval_seconds: int = field(
        default_factory=lambda: get_env_int(
            "COLLECTION_INTERVAL_SECONDS",
            5,
            minimum=1
        )
    )

    enabled: bool = field(
        default_factory=lambda: get_env_bool(
            "ENABLE_DATA_COLLECTION",
            True
        )
    )


# ============================================================
# 7. DASHBOARD SETTINGS
# ============================================================

@dataclass(frozen=True)
class DashboardSettings:
    refresh_seconds: int = field(
        default_factory=lambda: get_env_int(
            "DASHBOARD_REFRESH_SECONDS",
            10,
            minimum=1
        )
    )


# ============================================================
# 8. LOGGING SETTINGS
# ============================================================

@dataclass(frozen=True)
class LoggingSettings:
    level: str = field(
        default_factory=lambda: os.getenv(
            "LOG_LEVEL",
            "INFO"
        ).strip().upper()
    )


# ============================================================
# 9. CENTRAL CONFIGURATION
# ============================================================

@dataclass(frozen=True)
class Settings:
    app: AppSettings = field(default_factory=AppSettings)
    api: APISettings = field(default_factory=APISettings)
    database: DatabaseSettings = field(
        default_factory=DatabaseSettings
    )
    collection: CollectionSettings = field(
        default_factory=CollectionSettings
    )
    dashboard: DashboardSettings = field(
        default_factory=DashboardSettings
    )
    logging: LoggingSettings = field(
        default_factory=LoggingSettings
    )

    def validate(self) -> None:
        """Validate configuration without making API requests."""

        if self.app.environment not in {
            "development",
            "testing",
            "production"
        }:
            raise ValueError(
                "APP_ENV must be development, testing "
                "or production."
            )

        # Check timezone
        _ = self.app.timezone

        if self.logging.level not in {
            "DEBUG",
            "INFO",
            "WARNING",
            "ERROR",
            "CRITICAL"
        }:
            raise ValueError(
                "Invalid LOG_LEVEL."
            )

        if self.app.offline_mode:
            if self.collection.enabled:
                raise ValueError(
                    "OFFLINE mode requires "
                    "ENABLE_DATA_COLLECTION=false"
                )
        elif not self.app.demo_mode:
            self.api.validate_live_credentials()


# Shared settings object
settings = Settings()
settings.validate()


# ============================================================
# 10. SAFE CONFIGURATION SUMMARY
# ============================================================

def get_safe_config_summary() -> dict:
    """
    Return non-sensitive settings only.
    Never include passwords, JWT tokens or credentials.
    """
    return {
        "app_name": settings.app.app_name,
        "environment": settings.app.environment,
        "mode": settings.app.mode,
        "timezone": settings.app.timezone_name,
        "market_data_provider": os.getenv("MARKET_DATA_PROVIDER", "SSI").upper(),
        "database_path": str(settings.database.path),
        "collection_enabled": settings.collection.enabled,
        "collection_interval_seconds": (
            settings.collection.interval_seconds
        ),
        "dashboard_refresh_seconds": (
            settings.dashboard.refresh_seconds
        ),
        "log_level": settings.logging.level,
    }


# ============================================================
# 11. LOCAL CONFIGURATION CHECK
# ============================================================

if __name__ == "__main__":
    print("=" * 50)
    print("VN30 LIQUIDITY RADAR - CONFIGURATION CHECK")
    print("=" * 50)

    for key, value in get_safe_config_summary().items():
        print(f"{key}: {value}")

    print("=" * 50)
    print("Configuration loaded successfully.")
