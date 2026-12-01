
"""
VN30 LIQUIDITY RADAR
File: config/vn30_symbols.py

Manage VN30 constituent lists by effective date.
No API connection required.
"""

from dataclasses import dataclass
from datetime import date
from typing import Optional


@dataclass(frozen=True)
class VN30Snapshot:
    symbols: tuple[str, ...]
    effective_date: date
    source: str
    end_date: Optional[date] = None

    def __post_init__(self):
        normalized = tuple(
            symbol.strip().upper()
            for symbol in self.symbols
        )

        if len(normalized) != 30:
            raise ValueError("VN30 must contain 30 symbols.")

        if len(set(normalized)) != 30:
            raise ValueError("Duplicate VN30 symbols.")

        if any(
            len(s) != 3 or not s.isalpha()
            for s in normalized
        ):
            raise ValueError("Invalid stock symbol.")

        if not self.source.strip():
            raise ValueError("Source is required.")

        if self.end_date and self.end_date < self.effective_date:
            raise ValueError("Invalid effective date range.")

        object.__setattr__(self, "symbols", normalized)


# ==================================================
# VN30 - EFFECTIVE FROM 03/08/2026
# ==================================================

VN30_2026_08 = VN30Snapshot(
    symbols=(
        "ACB", "BID", "BSR", "CTG", "FPT",
        "GAS", "GVR", "HDB", "HPG", "LPB",
        "MBB", "MCH", "MSN", "MWG", "SAB",
        "SHB", "SSB", "SSI", "STB", "TCB",
        "TCX", "VCB", "VHM", "VIB", "VIC",
        "VJC", "VNM", "VPB", "VPL", "VRE",
    ),
    effective_date=date(2026, 8, 3),
    source=(
        "HOSE VN30 review July 2026; "
        "cross-checked with VN30 ETF June 2026 list. "
        "Added MCH, TCX; removed PLX, TPB."
    ),
)


# Add future official snapshots here.
VN30_SNAPSHOTS = (
    VN30_2026_08,
)


# ==================================================
# SYMBOL FUNCTIONS
# ==================================================

def normalize_symbol(symbol: str) -> str:
    if not isinstance(symbol, str):
        raise TypeError("Symbol must be a string.")

    result = symbol.strip().upper()

    if len(result) != 3 or not result.isalpha():
        raise ValueError(f"Invalid symbol: {symbol!r}")

    return result


def normalize_symbols(symbols) -> tuple[str, ...]:
    return tuple(
        dict.fromkeys(
            normalize_symbol(s) for s in symbols
        )
    )


def get_vn30_snapshot(
    as_of_date: Optional[date] = None
) -> VN30Snapshot:

    target = as_of_date or date.today()

    candidates = [
        snapshot
        for snapshot in VN30_SNAPSHOTS
        if snapshot.effective_date <= target
        and (
            snapshot.end_date is None
            or target <= snapshot.end_date
        )
    ]

    if not candidates:
        raise LookupError(
            f"No VN30 snapshot for {target}."
        )

    return max(
        candidates,
        key=lambda s: s.effective_date
    )


def get_vn30_symbols(
    as_of_date: Optional[date] = None
) -> list[str]:
    return list(get_vn30_snapshot(as_of_date).symbols)


def get_vn30_count(
    as_of_date: Optional[date] = None
) -> int:
    return len(get_vn30_symbols(as_of_date))


def is_vn30_symbol(
    symbol: str,
    as_of_date: Optional[date] = None
) -> bool:
    return (
        normalize_symbol(symbol)
        in get_vn30_symbols(as_of_date)
    )


def filter_vn30_symbols(
    symbols,
    as_of_date: Optional[date] = None
) -> list[str]:

    valid = set(get_vn30_symbols(as_of_date))

    return [
        s for s in normalize_symbols(symbols)
        if s in valid
    ]


def get_vn30_metadata(
    as_of_date: Optional[date] = None
) -> dict:

    snapshot = get_vn30_snapshot(as_of_date)

    return {
        "index": "VN30",
        "count": len(snapshot.symbols),
        "effective_date": snapshot.effective_date.isoformat(),
        "end_date": (
            snapshot.end_date.isoformat()
            if snapshot.end_date else None
        ),
        "source": snapshot.source,
        "symbols": list(snapshot.symbols),
    }


# ==================================================
# LOCAL TEST
# ==================================================

if __name__ == "__main__":

    metadata = get_vn30_metadata(
        date(2026, 11, 7)
    )

    print("=" * 50)
    print("VN30 LIQUIDITY RADAR")
    print("=" * 50)

    print("Index:", metadata["index"])
    print("Count:", metadata["count"])
    print("Effective:", metadata["effective_date"])
    print("Symbols:", ", ".join(metadata["symbols"]))

    print("FPT in VN30:", is_vn30_symbol("FPT"))
    print("PLX in VN30:", is_vn30_symbol("PLX"))

    assert metadata["count"] == 30
    assert is_vn30_symbol("MCH")
    assert is_vn30_symbol("TCX")
    assert not is_vn30_symbol("PLX")
    assert not is_vn30_symbol("TPB")

    print("All checks passed.")
