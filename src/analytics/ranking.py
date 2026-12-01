
"""
VN30 LIQUIDITY RADAR
File: src/analytics/ranking.py

Rank VN30 stocks using their latest valid
Liquidity Score.

Features:
- Latest snapshot per symbol
- Competition ranking (1, 2, 2, 4)
- Missing-score handling
- Top / bottom rankings
- Ranking summary
- DEMO / LIVE compatible

This module does not call market APIs.
"""

from dataclasses import dataclass
from typing import Optional

import pandas as pd


# ============================================================
# 1. CONSTANTS
# ============================================================

DEFAULT_SYMBOL_COLUMN = "symbol"
DEFAULT_TIME_COLUMN = "timestamp"
DEFAULT_SCORE_COLUMN = "liquidity_score"

VALID_SCORE_MIN = 0.0
VALID_SCORE_MAX = 100.0


# ============================================================
# 2. RESULT STRUCTURE
# ============================================================

@dataclass(frozen=True)
class RankingSummary:
    total_symbols: int
    ranked_symbols: int
    unranked_symbols: int

    average_score: Optional[float]
    median_score: Optional[float]

    highest_score: Optional[float]
    lowest_score: Optional[float]

    top_symbol: Optional[str]
    bottom_symbol: Optional[str]


# ============================================================
# 3. DATA VALIDATION
# ============================================================

def _validate_columns(
    df: pd.DataFrame,
    required_columns: tuple[str, ...],
) -> None:
    missing = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}"
        )


def _prepare_latest_snapshots(
    df: pd.DataFrame,
    symbol_col: str,
    timestamp_col: str,
) -> pd.DataFrame:
    """
    Keep the latest snapshot for each symbol.

    Important:
    If the latest snapshot is invalid, do NOT
    silently fall back to an older valid score.
    """

    _validate_columns(
        df,
        (symbol_col, timestamp_col),
    )

    output = df.copy()

    output[symbol_col] = (
        output[symbol_col]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    output = output[
        output[symbol_col].notna()
        & output[symbol_col].ne("")
    ].copy()

    output["_ranking_timestamp"] = pd.to_datetime(
        output[timestamp_col],
        errors="coerce",
        utc=True,
    )

    # Invalid timestamps cannot establish recency.
    output = output[
        output["_ranking_timestamp"].notna()
    ].copy()

    if output.empty:
        return output.drop(
            columns=["_ranking_timestamp"]
        )

    # Stable sort: when two snapshots have the
    # same timestamp, the last input row wins.
    output = output.sort_values(
        by="_ranking_timestamp",
        kind="mergesort",
    )

    output = output.drop_duplicates(
        subset=[symbol_col],
        keep="last",
    )

    return output.drop(
        columns=["_ranking_timestamp"]
    )


# ============================================================
# 4. BUILD RANKING
# ============================================================

def build_liquidity_ranking(
    df: pd.DataFrame,
    *,
    symbol_col: str = DEFAULT_SYMBOL_COLUMN,
    timestamp_col: str = DEFAULT_TIME_COLUMN,
    score_col: str = DEFAULT_SCORE_COLUMN,
    latest_only: bool = True,
) -> pd.DataFrame:
    """
    Rank stocks by Liquidity Score.

    Output columns added:
        ranking_score
        liquidity_rank
        ranking_status

    ranking_status:
        RANKED
        INSUFFICIENT_DATA

    Competition ranking:
        1, 2, 2, 4

    When latest_only=False, input must already
    contain at most one row per symbol.
    """

    _validate_columns(
        df,
        (symbol_col, timestamp_col, score_col),
    )

    if latest_only:
        output = _prepare_latest_snapshots(
            df,
            symbol_col,
            timestamp_col,
        )
    else:
        output = df.copy()

        output[symbol_col] = (
            output[symbol_col]
            .astype("string")
            .str.strip()
            .str.upper()
        )

        if (
            output[symbol_col].isna().any()
            or output[symbol_col].eq("").any()
        ):
            raise ValueError(
                "Symbols cannot be missing or empty."
            )

        if output[symbol_col].duplicated().any():
            raise ValueError(
                "Duplicate symbols detected. "
                "Use latest_only=True or aggregate "
                "the input before ranking."
            )

    output["ranking_score"] = pd.to_numeric(
        output[score_col],
        errors="coerce",
    )

    valid_score = (
        output["ranking_score"].notna()
        & output["ranking_score"].between(
            VALID_SCORE_MIN,
            VALID_SCORE_MAX,
        )
    )

    # Respect explicit validity flags when present.
    if "liquidity_is_valid" in output.columns:
        valid_score = (
            valid_score
            & output["liquidity_is_valid"].eq(True)
        )

    # Invalid scores remain missing, never zero.
    output.loc[
        ~valid_score,
        "ranking_score",
    ] = float("nan")

    output["ranking_status"] = "INSUFFICIENT_DATA"

    output.loc[
        valid_score,
        "ranking_status",
    ] = "RANKED"

    output["liquidity_rank"] = (
        output["ranking_score"]
        .rank(
            method="min",
            ascending=False,
        )
        .astype("Int64")
    )

    # Sort ranked rows first; unranked last.
    output = output.sort_values(
        by=["ranking_score", symbol_col],
        ascending=[False, True],
        na_position="last",
        kind="mergesort",
    )

    return output.reset_index(drop=True)


# ============================================================
# 5. TOP AND BOTTOM RANKINGS
# ============================================================

def get_top_liquidity_stocks(
    ranking_df: pd.DataFrame,
    n: int = 10,
) -> pd.DataFrame:
    """
    Return the top N ranked rows.

    N means number of rows, not number of
    distinct ranks. Ties at the cutoff may
    therefore be split.
    """

    if n < 1:
        raise ValueError("n must be >= 1.")

    _validate_columns(
        ranking_df,
        ("ranking_score", "liquidity_rank"),
    )

    valid = ranking_df[
        ranking_df["liquidity_rank"].notna()
    ]

    return (
        valid.sort_values(
            by=["liquidity_rank", "ranking_score"],
            ascending=[True, False],
            kind="mergesort",
        )
        .head(n)
        .copy()
        .reset_index(drop=True)
    )


def get_bottom_liquidity_stocks(
    ranking_df: pd.DataFrame,
    n: int = 10,
) -> pd.DataFrame:
    """
    Return N lowest-scoring ranked rows.

    Stocks with missing scores are excluded.
    """

    if n < 1:
        raise ValueError("n must be >= 1.")

    _validate_columns(
        ranking_df,
        ("ranking_score", "liquidity_rank"),
    )

    valid = ranking_df[
        ranking_df["liquidity_rank"].notna()
    ]

    return (
        valid.sort_values(
            by="ranking_score",
            ascending=True,
            kind="mergesort",
        )
        .head(n)
        .copy()
        .reset_index(drop=True)
    )


# ============================================================
# 6. RANKING SUMMARY
# ============================================================

def summarize_liquidity_ranking(
    ranking_df: pd.DataFrame,
    symbol_col: str = DEFAULT_SYMBOL_COLUMN,
) -> RankingSummary:
    """
    Summarize the ranked universe.

    Highest and lowest symbol are selected
    deterministically when scores tie.
    """

    _validate_columns(
        ranking_df,
        (
            symbol_col,
            "ranking_score",
            "liquidity_rank",
        ),
    )

    ranked = ranking_df[
        ranking_df["liquidity_rank"].notna()
    ].copy()

    total = int(ranking_df[symbol_col].nunique())
    ranked_count = int(ranked[symbol_col].nunique())

    if ranked.empty:
        return RankingSummary(
            total_symbols=total,
            ranked_symbols=0,
            unranked_symbols=total,
            average_score=None,
            median_score=None,
            highest_score=None,
            lowest_score=None,
            top_symbol=None,
            bottom_symbol=None,
        )

    ranked = ranked.sort_values(
        by=["ranking_score", symbol_col],
        ascending=[False, True],
        kind="mergesort",
    )

    top_symbol = str(
        ranked.iloc[0][symbol_col]
    )

    bottom = ranked.sort_values(
        by=["ranking_score", symbol_col],
        ascending=[True, True],
        kind="mergesort",
    )

    bottom_symbol = str(
        bottom.iloc[0][symbol_col]
    )

    return RankingSummary(
        total_symbols=total,
        ranked_symbols=ranked_count,
        unranked_symbols=total - ranked_count,
        average_score=float(
            ranked["ranking_score"].mean()
        ),
        median_score=float(
            ranked["ranking_score"].median()
        ),
        highest_score=float(
            ranked["ranking_score"].max()
        ),
        lowest_score=float(
            ranked["ranking_score"].min()
        ),
        top_symbol=top_symbol,
        bottom_symbol=bottom_symbol,
    )


# ============================================================
# 7. SELF-TEST
# ============================================================

if __name__ == "__main__":

    sample = pd.DataFrame(
        [
            {
                "symbol": "FPT",
                "timestamp": "2026-11-06 09:15:00",
                "liquidity_score": 88.5,
                "liquidity_is_valid": True,
            },
            {
                "symbol": "HPG",
                "timestamp": "2026-11-06 09:15:00",
                "liquidity_score": 82.0,
                "liquidity_is_valid": True,
            },
            {
                "symbol": "VCB",
                "timestamp": "2026-11-06 09:15:00",
                "liquidity_score": 82.0,
                "liquidity_is_valid": True,
            },
            {
                "symbol": "TCB",
                "timestamp": "2026-11-06 09:15:00",
                "liquidity_score": 74.5,
                "liquidity_is_valid": True,
            },
            {
                "symbol": "VIC",
                "timestamp": "2026-11-06 09:15:00",
                "liquidity_score": None,
                "liquidity_is_valid": False,
            },
        ]
    )

    ranking = build_liquidity_ranking(sample)

    print(
        ranking[
            [
                "symbol",
                "ranking_score",
                "liquidity_rank",
                "ranking_status",
            ]
        ].to_string(index=False)
    )

    assert ranking.loc[0, "symbol"] == "FPT"
    assert ranking.loc[0, "liquidity_rank"] == 1

    assert ranking.loc[1, "liquidity_rank"] == 2
    assert ranking.loc[2, "liquidity_rank"] == 2
    assert ranking.loc[3, "liquidity_rank"] == 4

    assert pd.isna(
        ranking.loc[4, "liquidity_rank"]
    )

    top = get_top_liquidity_stocks(ranking, n=3)
    bottom = get_bottom_liquidity_stocks(
        ranking,
        n=2,
    )

    summary = summarize_liquidity_ranking(
        ranking
    )

    assert len(top) == 3
    assert len(bottom) == 2

    assert summary.total_symbols == 5
    assert summary.ranked_symbols == 4
    assert summary.unranked_symbols == 1

    print("\nSummary:", summary)
    print("\nAll ranking checks passed.")
