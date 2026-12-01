
"""
VN30 LIQUIDITY RADAR
File: src/dashboard/charts.py

Reusable Plotly charts for Streamlit dashboards.

Responsibilities:
- Liquidity ranking chart
- Liquidity score history
- Bid-ask spread history
- Order book imbalance history
- Three-level market depth
- Foreign trading flow
- Slippage history
- Anomaly Z-score chart

Input:
    Normalized pandas DataFrames or dictionaries.

No API calls.
No database access.
No financial metric recalculation.
"""

from typing import Any, Optional

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


# ============================================================
# 1. CHART SETTINGS
# ============================================================

COLORS = {
    "primary": "#2563EB",
    "secondary": "#64748B",
    "buy": "#16A34A",
    "sell": "#DC2626",
    "warning": "#F59E0B",
    "critical": "#DC2626",
    "neutral": "#94A3B8",
    "background": "rgba(0,0,0,0)",
}

DEFAULT_HEIGHT = 380


def _apply_layout(
    fig: go.Figure,
    title: str,
    *,
    height: int = DEFAULT_HEIGHT,
) -> go.Figure:
    """
    Apply consistent styling to Plotly figures.
    """

    fig.update_layout(
        title={
            "text": title,
            "x": 0.02,
            "xanchor": "left",
        },
        height=height,
        template="plotly_white",
        paper_bgcolor=COLORS["background"],
        plot_bgcolor=COLORS["background"],
        margin=dict(
            l=35,
            r=25,
            t=65,
            b=40,
        ),
        hovermode="x unified",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
        ),
    )

    fig.update_xaxes(
        showgrid=False,
        zeroline=False,
    )

    fig.update_yaxes(
        gridcolor="rgba(148,163,184,0.18)",
        zeroline=False,
    )

    return fig


def _empty_figure(
    title: str,
    message: str = "Chưa có dữ liệu để hiển thị",
) -> go.Figure:
    """
    Return an informative empty chart.
    """

    fig = go.Figure()

    fig.add_annotation(
        text=message,
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
        font=dict(
            size=14,
            color=COLORS["secondary"],
        ),
    )

    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)

    return _apply_layout(fig, title)


def _prepare_history(
    df: Optional[pd.DataFrame],
    required_columns: list[str],
) -> pd.DataFrame:
    """
    Validate columns, parse timestamps and sort.

    Invalid timestamps are excluded.
    The original DataFrame is not modified.
    """

    if df is None or df.empty:
        return pd.DataFrame()

    if not set(required_columns).issubset(
        df.columns
    ):
        return pd.DataFrame()

    result = df.copy()

    if "timestamp" in required_columns:
        result["timestamp"] = pd.to_datetime(
            result["timestamp"],
            errors="coerce",
            utc=True,
        )

        result = result.dropna(
            subset=["timestamp"]
        )

        result = result.sort_values(
            "timestamp"
        )

    for column in required_columns:
        if column == "timestamp":
            continue

        result[column] = pd.to_numeric(
            result[column],
            errors="coerce",
        )

    return result


# ============================================================
# 2. LIQUIDITY RANKING
# ============================================================

def create_liquidity_ranking_chart(
    ranking_df: pd.DataFrame,
    *,
    top_n: int = 15,
) -> go.Figure:
    """
    Horizontal bar chart of liquidity scores.

    Ranking must be calculated beforehand
    by src.analytics.ranking.
    """

    title = "Xếp hạng điểm thanh khoản VN30"

    if (
        ranking_df is None
        or ranking_df.empty
        or not {
            "symbol",
            "liquidity_score",
        }.issubset(ranking_df.columns)
    ):
        return _empty_figure(title)

    data = ranking_df[
        ["symbol", "liquidity_score"]
    ].copy()

    data["liquidity_score"] = (
        pd.to_numeric(
            data["liquidity_score"],
            errors="coerce",
        )
    )

    data = data.dropna(
        subset=["symbol", "liquidity_score"]
    )

    data = data[
        data["liquidity_score"].between(0, 100)
    ]

    data = (
        data.sort_values(
            "liquidity_score",
            ascending=False,
        )
        .head(top_n)
        .sort_values("liquidity_score")
    )

    if data.empty:
        return _empty_figure(title)

    bar_colors = [
        (
            COLORS["buy"]
            if score >= 70
            else COLORS["warning"]
            if score >= 50
            else COLORS["sell"]
        )
        for score in data["liquidity_score"]
    ]

    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            x=data["liquidity_score"],
            y=data["symbol"],
            orientation="h",
            marker_color=bar_colors,
            text=data["liquidity_score"].round(1),
            textposition="outside",
            hovertemplate=(
                "Mã: %{y}"
                "<br>Score: %{x:.1f}/100"
                "<extra></extra>"
            ),
        )
    )

    fig.update_xaxes(
        title="Liquidity Score",
        range=[0, 110],
    )

    fig.update_yaxes(
        title=None,
        type="category",
    )

    return _apply_layout(
        fig,
        title,
        height=max(380, len(data) * 29 + 110),
    )


# ============================================================
# 3. LIQUIDITY SCORE HISTORY
# ============================================================

def create_liquidity_score_chart(
    history_df: pd.DataFrame,
    *,
    symbol: Optional[str] = None,
) -> go.Figure:
    """
    Time-series chart for liquidity scores.
    """

    title = (
        f"Diễn biến Liquidity Score - {symbol}"
        if symbol
        else "Diễn biến Liquidity Score"
    )

    data = _prepare_history(
        history_df,
        ["timestamp", "liquidity_score"],
    )

    if data.empty:
        return _empty_figure(title)

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=data["timestamp"],
            y=data["liquidity_score"],
            mode="lines+markers",
            name="Liquidity Score",
            line=dict(
                color=COLORS["primary"],
                width=2,
            ),
            marker=dict(size=5),
            hovertemplate=(
                "%{x}<br>"
                "Score: %{y:.1f}/100"
                "<extra></extra>"
            ),
        )
    )

    fig.add_hline(
        y=70,
        line_dash="dash",
        line_color=COLORS["buy"],
        annotation_text="Good ≥ 70",
    )

    fig.add_hline(
        y=50,
        line_dash="dash",
        line_color=COLORS["warning"],
        annotation_text="Moderate ≥ 50",
    )

    fig.update_yaxes(
        title="Điểm thanh khoản",
        range=[0, 105],
    )

    return _apply_layout(fig, title)


# ============================================================
# 4. BID-ASK SPREAD
# ============================================================

def create_spread_chart(
    history_df: pd.DataFrame,
    *,
    symbol: Optional[str] = None,
    warning_bps: float = 25.0,
    critical_bps: float = 50.0,
) -> go.Figure:
    """
    Time-series spread in basis points.

    Thresholds should be supplied from
    config/thresholds.yaml when integrated.
    """

    title = (
        f"Bid-Ask Spread - {symbol}"
        if symbol
        else "Bid-Ask Spread"
    )

    data = _prepare_history(
        history_df,
        ["timestamp", "relative_spread_bps"],
    )

    if data.empty:
        return _empty_figure(title)

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=data["timestamp"],
            y=data["relative_spread_bps"],
            mode="lines",
            name="Spread",
            line=dict(
                color=COLORS["primary"],
                width=2,
            ),
            hovertemplate=(
                "%{x}<br>"
                "Spread: %{y:.2f} bps"
                "<extra></extra>"
            ),
        )
    )

    fig.add_hline(
        y=warning_bps,
        line_dash="dash",
        line_color=COLORS["warning"],
        annotation_text="Warning",
    )

    fig.add_hline(
        y=critical_bps,
        line_dash="dash",
        line_color=COLORS["critical"],
        annotation_text="Critical",
    )

    fig.update_yaxes(
        title="Spread (bps)",
        rangemode="tozero",
    )

    return _apply_layout(fig, title)


# ============================================================
# 5. ORDER BOOK IMBALANCE
# ============================================================

def create_obi_chart(
    history_df: pd.DataFrame,
    *,
    symbol: Optional[str] = None,
    use_weighted: bool = False,
) -> go.Figure:
    """
    OBI history in [-1, 1].

    Positive OBI:
        More displayed bid volume.

    Negative OBI:
        More displayed ask volume.
    """

    metric = (
        "weighted_obi"
        if use_weighted
        else "obi"
    )

    title = (
        f"{'Weighted ' if use_weighted else ''}"
        f"Order Book Imbalance"
        f"{' - ' + symbol if symbol else ''}"
    )

    data = _prepare_history(
        history_df,
        ["timestamp", metric],
    )

    if data.empty:
        return _empty_figure(title)

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=data["timestamp"],
            y=data[metric],
            mode="lines",
            name="OBI",
            line=dict(
                color=COLORS["primary"],
                width=2,
            ),
            fill="tozeroy",
            fillcolor="rgba(37,99,235,0.10)",
            hovertemplate=(
                "%{x}<br>"
                "OBI: %{y:.3f}"
                "<extra></extra>"
            ),
        )
    )

    fig.add_hline(
        y=0,
        line_color=COLORS["neutral"],
    )

    fig.add_hline(
        y=0.5,
        line_dash="dot",
        line_color=COLORS["buy"],
    )

    fig.add_hline(
        y=-0.5,
        line_dash="dot",
        line_color=COLORS["sell"],
    )

    fig.update_yaxes(
        title="OBI",
        range=[-1.05, 1.05],
    )

    return _apply_layout(fig, title)


# ============================================================
# 6. THREE-LEVEL MARKET DEPTH
# ============================================================

def create_market_depth_chart(
    snapshot: dict[str, Any],
    *,
    symbol: Optional[str] = None,
) -> go.Figure:
    """
    Compare bid and ask volumes at 3 levels.

    Volumes are displayed in shares.

    This chart does not estimate the full
    order book beyond the available levels.
    """

    title = (
        f"Độ sâu sổ lệnh - {symbol}"
        if symbol
        else "Độ sâu sổ lệnh (3 mức giá)"
    )

    if not isinstance(snapshot, dict):
        return _empty_figure(title)

    required = [
        "bid_volume1",
        "bid_volume2",
        "bid_volume3",
        "ask_volume1",
        "ask_volume2",
        "ask_volume3",
    ]

    if not all(
        column in snapshot
        for column in required
    ):
        return _empty_figure(title)

    try:
        bids = [
            float(snapshot[f"bid_volume{i}"])
            for i in range(1, 4)
        ]

        asks = [
            float(snapshot[f"ask_volume{i}"])
            for i in range(1, 4)
        ]

    except (TypeError, ValueError):
        return _empty_figure(title)

    if any(
        not pd.notna(value) or value < 0
        for value in bids + asks
    ):
        return _empty_figure(title)

    levels = ["Mức 1", "Mức 2", "Mức 3"]

    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            x=levels,
            y=bids,
            name="Dư mua",
            marker_color=COLORS["buy"],
            hovertemplate=(
                "%{x}<br>"
                "Dư mua: %{y:,.0f} cp"
                "<extra></extra>"
            ),
        )
    )

    fig.add_trace(
        go.Bar(
            x=levels,
            y=asks,
            name="Dư bán",
            marker_color=COLORS["sell"],
            hovertemplate=(
                "%{x}<br>"
                "Dư bán: %{y:,.0f} cp"
                "<extra></extra>"
            ),
        )
    )

    fig.update_layout(
        barmode="group",
    )

    fig.update_yaxes(
        title="Khối lượng (cổ phiếu)",
    )

    return _apply_layout(fig, title)


# ============================================================
# 7. FOREIGN FLOW
# ============================================================

def create_foreign_flow_chart(
    history_df: pd.DataFrame,
    *,
    symbol: Optional[str] = None,
) -> go.Figure:
    """
    Foreign net volume over time.

    IMPORTANT:
    This chart displays each recorded
    foreign_net_volume observation.

    It does not sum snapshots because the
    API may provide cumulative daily values.
    """

    title = (
        f"Giao dịch ròng khối ngoại - {symbol}"
        if symbol
        else "Giao dịch ròng khối ngoại"
    )

    data = _prepare_history(
        history_df,
        ["timestamp", "foreign_net_volume"],
    )

    if data.empty:
        return _empty_figure(title)

    data = data.dropna(
        subset=["foreign_net_volume"]
    )

    if data.empty:
        return _empty_figure(title)

    colors = [
        (
            COLORS["buy"]
            if value >= 0
            else COLORS["sell"]
        )
        for value in data["foreign_net_volume"]
    ]

    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            x=data["timestamp"],
            y=data["foreign_net_volume"],
            marker_color=colors,
            name="Foreign Net",
            hovertemplate=(
                "%{x}<br>"
                "Net: %{y:,.0f} cp"
                "<extra></extra>"
            ),
        )
    )

    fig.add_hline(
        y=0,
        line_color=COLORS["neutral"],
    )

    fig.update_yaxes(
        title="Khối lượng ròng (cổ phiếu)",
    )

    return _apply_layout(fig, title)


# ============================================================
# 8. SLIPPAGE HISTORY
# ============================================================

def create_slippage_chart(
    history_df: pd.DataFrame,
    *,
    symbol: Optional[str] = None,
    warning_bps: float = 15.0,
    critical_bps: float = 30.0,
) -> go.Figure:
    """
    Slippage in basis points.

    Values are calculated by the
    Finance Engine for a specified
    order size and execution side.
    """

    title = (
        f"Slippage giả định - {symbol}"
        if symbol
        else "Slippage giả định"
    )

    data = _prepare_history(
        history_df,
        ["timestamp", "slippage_bps"],
    )

    if data.empty:
        return _empty_figure(title)

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=data["timestamp"],
            y=data["slippage_bps"],
            mode="lines+markers",
            name="Slippage",
            line=dict(
                color=COLORS["primary"],
                width=2,
            ),
            marker=dict(size=4),
            hovertemplate=(
                "%{x}<br>"
                "Slippage: %{y:.2f} bps"
                "<extra></extra>"
            ),
        )
    )

    fig.add_hline(
        y=warning_bps,
        line_dash="dash",
        line_color=COLORS["warning"],
        annotation_text="Warning",
    )

    fig.add_hline(
        y=critical_bps,
        line_dash="dash",
        line_color=COLORS["critical"],
        annotation_text="Critical",
    )

    fig.update_yaxes(
        title="Slippage (bps)",
        rangemode="tozero",
    )

    return _apply_layout(fig, title)


# ============================================================
# 9. ANOMALY Z-SCORE
# ============================================================

def create_anomaly_chart(
    anomaly_df: pd.DataFrame,
    *,
    symbol: Optional[str] = None,
    metric: Optional[str] = None,
    warning_z: float = 2.0,
    critical_z: float = 3.0,
) -> go.Figure:
    """
    Display anomaly Z-scores.

    Expected columns:
        timestamp
        metric
        anomaly_zscore

    A Z-score can be positive or negative.
    Both directions may indicate anomalies.
    """

    title = (
        f"Anomaly Z-score - {symbol}"
        if symbol
        else "Anomaly Z-score"
    )

    if anomaly_df is None or anomaly_df.empty:
        return _empty_figure(title)

    data = anomaly_df.copy()

    if (
        metric is not None
        and "metric" in data.columns
    ):
        data = data[
            data["metric"] == metric
        ].copy()

    if (
        symbol is not None
        and "symbol" in data.columns
    ):
        data = data[
            data["symbol"] == symbol
        ].copy()

    data = _prepare_history(
        data,
        ["timestamp", "anomaly_zscore"],
    )

    if data.empty:
        return _empty_figure(title)

    if metric is None and "metric" in data.columns:
        distinct_metrics = (
            data["metric"].dropna().unique()
        )

        if len(distinct_metrics) > 1:
            return _empty_figure(
                title,
                "Hãy chọn một chỉ tiêu anomaly.",
            )

    values = data["anomaly_zscore"]

    colors = [
        (
            COLORS["critical"]
            if abs(value) >= critical_z
            else COLORS["warning"]
            if abs(value) >= warning_z
            else COLORS["primary"]
        )
        if pd.notna(value)
        else COLORS["neutral"]
        for value in values
    ]

    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            x=data["timestamp"],
            y=values,
            marker_color=colors,
            name="Z-score",
            hovertemplate=(
                "%{x}<br>"
                "Z-score: %{y:.2f}"
                "<extra></extra>"
            ),
        )
    )

    for threshold, color in (
        (warning_z, COLORS["warning"]),
        (-warning_z, COLORS["warning"]),
        (critical_z, COLORS["critical"]),
        (-critical_z, COLORS["critical"]),
    ):
        fig.add_hline(
            y=threshold,
            line_dash="dash",
            line_color=color,
        )

    fig.update_yaxes(
        title="Z-score",
    )

    return _apply_layout(fig, title)


# ============================================================
# 10. SCORE COMPONENT BREAKDOWN
# ============================================================

def create_score_breakdown_chart(
    snapshot: dict[str, Any],
    *,
    symbol: Optional[str] = None,
) -> go.Figure:
    """
    Display component scores.

    These are normalized component scores,
    not their weighted contributions.
    """

    title = (
        f"Thành phần Liquidity Score - {symbol}"
        if symbol
        else "Thành phần Liquidity Score"
    )

    if not isinstance(snapshot, dict):
        return _empty_figure(title)

    fields = [
        ("Spread", "spread_score"),
        ("Depth", "depth_score"),
        ("Slippage", "slippage_score"),
    ]

    labels = []
    values = []

    for label, field in fields:
        value = pd.to_numeric(
            snapshot.get(field),
            errors="coerce",
        )

        if pd.notna(value) and 0 <= value <= 100:
            labels.append(label)
            values.append(float(value))

    if not values:
        return _empty_figure(title)

    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            x=labels,
            y=values,
            marker_color=[
                COLORS["primary"],
                COLORS["buy"],
                COLORS["warning"],
            ][:len(values)],
            text=[
                f"{value:.1f}"
                for value in values
            ],
            textposition="outside",
        )
    )

    fig.update_yaxes(
        title="Điểm thành phần",
        range=[0, 110],
    )

    return _apply_layout(fig, title)


# ============================================================
# 11. STREAMLIT DISPLAY HELPER
# ============================================================

def render_plotly_chart(
    fig: go.Figure,
    *,
    key: Optional[str] = None,
) -> None:
    """
    Render a Plotly figure in Streamlit.
    """

    import streamlit as st

    st.plotly_chart(
        fig,
        use_container_width=True,
        key=key,
    )


# ============================================================
# 12. SELF-TEST
# ============================================================

if __name__ == "__main__":

    import numpy as np

    times = pd.date_range(
        "2026-11-06 09:00",
        periods=12,
        freq="5min",
    )

    sample_history = pd.DataFrame({
        "timestamp": times,
        "liquidity_score": np.linspace(
            75, 88, 12
        ),
        "relative_spread_bps": np.linspace(
            10, 30, 12
        ),
        "obi": np.linspace(
            -0.6, 0.5, 12
        ),
        "weighted_obi": np.linspace(
            -0.7, 0.6, 12
        ),
        "foreign_net_volume": np.linspace(
            -10000, 20000, 12
        ),
        "slippage_bps": np.linspace(
            4, 18, 12
        ),
        "anomaly_zscore": np.linspace(
            -3.2, 2.5, 12
        ),
        "metric": [
            "relative_spread_bps"
        ] * 12,
        "symbol": ["FPT"] * 12,
    })

    sample_ranking = pd.DataFrame({
        "symbol": [
            "FPT", "VCB", "HPG", "TCB"
        ],
        "liquidity_score": [
            88.5, 82.0, 71.5, 64.0
        ],
    })

    sample_snapshot = {
        "bid_volume1": 10000,
        "bid_volume2": 8000,
        "bid_volume3": 6000,
        "ask_volume1": 9000,
        "ask_volume2": 7000,
        "ask_volume3": 5000,
        "spread_score": 85,
        "depth_score": 90,
        "slippage_score": 78,
    }

    figures = [
        create_liquidity_ranking_chart(
            sample_ranking
        ),
        create_liquidity_score_chart(
            sample_history,
            symbol="FPT",
        ),
        create_spread_chart(
            sample_history,
            symbol="FPT",
        ),
        create_obi_chart(
            sample_history,
            symbol="FPT",
        ),
        create_market_depth_chart(
            sample_snapshot,
            symbol="FPT",
        ),
        create_foreign_flow_chart(
            sample_history,
            symbol="FPT",
        ),
        create_slippage_chart(
            sample_history,
            symbol="FPT",
        ),
        create_anomaly_chart(
            sample_history,
            symbol="FPT",
            metric="relative_spread_bps",
        ),
        create_score_breakdown_chart(
            sample_snapshot,
            symbol="FPT",
        ),
    ]

    assert len(figures) == 9
    assert all(
        isinstance(fig, go.Figure)
        for fig in figures
    )

    print(
        "All chart construction checks passed."
    )
