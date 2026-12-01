
"""
VN30 LIQUIDITY RADAR
File: src/dashboard/overview.py

VN30 market overview dashboard.

Responsibilities:
- Display overview KPIs
- Display liquidity ranking
- Display spread and OBI comparisons
- Display recent liquidity alerts
- Show data source and calibration notices

Inputs:
    latest_df: latest normalized liquidity data
    alerts_df: recent alerts

No direct API calls.
No database queries.
"""

from typing import Optional

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.analytics.ranking import (
    build_liquidity_ranking,
    summarize_liquidity_ranking,
)

from src.dashboard.components import (
    render_page_header,
    render_data_source,
    render_metric_card,
    render_ranking_table,
    render_alert_panel,
    render_empty_state,
    render_dashboard_footer,
)

from src.dashboard.charts import (
    create_liquidity_ranking_chart,
    render_plotly_chart,
)


# ============================================================
# 1. DATA PREPARATION
# ============================================================

def prepare_overview_data(
    latest_df: Optional[pd.DataFrame],
) -> pd.DataFrame:
    """
    Prepare latest VN30 data for display.

    Data is not modified in place.
    """

    if latest_df is None or latest_df.empty:
        return pd.DataFrame()

    df = latest_df.copy()

    if "symbol" not in df.columns:
        return pd.DataFrame()

    df["symbol"] = (
        df["symbol"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    df = df[
        df["symbol"].ne("")
        & df["symbol"].ne("NAN")
    ].copy()

    numeric_columns = [
        "liquidity_score",
        "relative_spread_bps",
        "obi",
        "weighted_obi",
        "total_depth_value",
        "foreign_net_ratio",
        "slippage_bps",
    ]

    for column in numeric_columns:
        if column in df.columns:
            df[column] = pd.to_numeric(
                df[column],
                errors="coerce",
            )

    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(
            df["timestamp"],
            errors="coerce",
            utc=True,
        )

        df = (
            df.sort_values("timestamp")
            .drop_duplicates(
                subset=["symbol"],
                keep="last",
            )
        )

    return df.reset_index(drop=True)


# ============================================================
# 2. KPI CALCULATIONS
# ============================================================

def calculate_overview_kpis(
    df: pd.DataFrame,
    alerts_df: Optional[pd.DataFrame] = None,
) -> dict:
    """
    Calculate descriptive dashboard KPIs.

    Only valid liquidity scores are included
    in average liquidity score.

    These are display summaries, not
    financial metric recalculations.
    """

    if df is None or df.empty:
        return {
            "total_symbols": 0,
            "valid_symbols": 0,
            "average_score": None,
            "average_spread_bps": None,
            "critical_alerts": 0,
        }

    total_symbols = int(
        df["symbol"].nunique()
    )

    score = pd.to_numeric(
        df.get(
            "liquidity_score",
            pd.Series(
                index=df.index,
                dtype=float,
            ),
        ),
        errors="coerce",
    )

    valid_mask = score.between(0, 100)

    if "liquidity_is_valid" in df.columns:
        valid_mask &= (
            df["liquidity_is_valid"].eq(True)
        )

    valid_symbols = int(
        df.loc[
            valid_mask,
            "symbol",
        ].nunique()
    )

    average_score = (
        float(score[valid_mask].mean())
        if valid_mask.any()
        else None
    )

    average_spread = None

    if "relative_spread_bps" in df.columns:
        spread = pd.to_numeric(
            df["relative_spread_bps"],
            errors="coerce",
        )

        spread = spread[
            spread.notna()
            & spread.ge(0)
        ]

        if not spread.empty:
            average_spread = float(
                spread.mean()
            )

    critical_alerts = 0

    if (
        alerts_df is not None
        and not alerts_df.empty
        and "severity" in alerts_df.columns
    ):
        critical_alerts = int(
            alerts_df["severity"]
            .astype(str)
            .str.upper()
            .eq("CRITICAL")
            .sum()
        )

    return {
        "total_symbols": total_symbols,
        "valid_symbols": valid_symbols,
        "average_score": average_score,
        "average_spread_bps": average_spread,
        "critical_alerts": critical_alerts,
    }


# ============================================================
# 3. CROSS-SECTION SPREAD CHART
# ============================================================

def create_market_spread_chart(
    df: pd.DataFrame,
    *,
    top_n: int = 15,
) -> go.Figure:
    """
    Compare spreads across VN30 symbols.

    Higher spread generally indicates
    higher immediate transaction cost.
    """

    title = "Spread theo mã cổ phiếu"

    fig = go.Figure()

    if (
        df is None
        or df.empty
        or not {
            "symbol",
            "relative_spread_bps",
        }.issubset(df.columns)
    ):
        return _empty_market_chart(
            title
        )

    data = df[
        ["symbol", "relative_spread_bps"]
    ].copy()

    data["relative_spread_bps"] = (
        pd.to_numeric(
            data["relative_spread_bps"],
            errors="coerce",
        )
    )

    data = data[
        data["relative_spread_bps"].ge(0)
    ].dropna()

    data = (
        data.sort_values(
            "relative_spread_bps",
            ascending=False,
        )
        .head(top_n)
        .sort_values(
            "relative_spread_bps"
        )
    )

    if data.empty:
        return _empty_market_chart(title)

    fig.add_trace(
        go.Bar(
            x=data["relative_spread_bps"],
            y=data["symbol"],
            orientation="h",
            marker_color="#F59E0B",
            hovertemplate=(
                "%{y}<br>"
                "Spread: %{x:.2f} bps"
                "<extra></extra>"
            ),
        )
    )

    fig.update_layout(
        title=title,
        template="plotly_white",
        height=max(
            350,
            len(data) * 28 + 100,
        ),
        xaxis_title="Spread (bps)",
        yaxis_title=None,
        margin=dict(
            l=30,
            r=20,
            t=60,
            b=35,
        ),
    )

    return fig


# ============================================================
# 4. CROSS-SECTION OBI CHART
# ============================================================

def create_market_obi_chart(
    df: pd.DataFrame,
    *,
    top_n: int = 15,
    use_weighted: bool = False,
) -> go.Figure:
    """
    Compare OBI across symbols.

    Select symbols with the strongest
    absolute imbalance.
    """

    metric = (
        "weighted_obi"
        if use_weighted
        else "obi"
    )

    title = (
        "Weighted OBI theo mã cổ phiếu"
        if use_weighted
        else "Order Book Imbalance theo mã"
    )

    if (
        df is None
        or df.empty
        or not {
            "symbol",
            metric,
        }.issubset(df.columns)
    ):
        return _empty_market_chart(title)

    data = df[
        ["symbol", metric]
    ].copy()

    data[metric] = pd.to_numeric(
        data[metric],
        errors="coerce",
    )

    data = data[
        data[metric].between(-1, 1)
    ].dropna()

    if data.empty:
        return _empty_market_chart(title)

    data["abs_obi"] = data[metric].abs()

    data = (
        data.sort_values(
            "abs_obi",
            ascending=False,
        )
        .head(top_n)
        .sort_values(metric)
    )

    colors = [
        (
            "#16A34A"
            if value >= 0
            else "#DC2626"
        )
        for value in data[metric]
    ]

    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            x=data[metric],
            y=data["symbol"],
            orientation="h",
            marker_color=colors,
            hovertemplate=(
                "%{y}<br>"
                "OBI: %{x:.3f}"
                "<extra></extra>"
            ),
        )
    )

    fig.add_vline(
        x=0,
        line_color="#64748B",
    )

    fig.update_layout(
        title=title,
        template="plotly_white",
        height=max(
            350,
            len(data) * 28 + 100,
        ),
        xaxis=dict(
            title="OBI",
            range=[-1.05, 1.05],
        ),
        yaxis_title=None,
        margin=dict(
            l=30,
            r=20,
            t=60,
            b=35,
        ),
    )

    return fig


# ============================================================
# 5. EMPTY CHART
# ============================================================

def _empty_market_chart(
    title: str,
) -> go.Figure:
    fig = go.Figure()

    fig.add_annotation(
        text="Chưa có dữ liệu hợp lệ",
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
    )

    fig.update_layout(
        title=title,
        template="plotly_white",
        height=350,
    )

    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)

    return fig


# ============================================================
# 6. OVERVIEW DASHBOARD
# ============================================================

def render_overview(
    latest_df: Optional[pd.DataFrame],
    alerts_df: Optional[pd.DataFrame] = None,
    *,
    data_source: str = "UNKNOWN",
    calibrated: Optional[bool] = None,
    show_footer: bool = True,
) -> None:
    """
    Render the complete VN30 overview page.

    Caller is responsible for:
    - Loading data from SQLite or DEMO
    - Refreshing data
    - Passing recent alerts
    - Passing calibration status
    """

    render_page_header(
        "VN30 Liquidity Radar",
        (
            "Tổng quan thanh khoản và "
            "áp lực sổ lệnh nhóm VN30"
        ),
        icon="📡",
    )

    df = prepare_overview_data(
        latest_df
    )

    last_updated = None

    if (
        not df.empty
        and "timestamp" in df.columns
    ):
        timestamps = df[
            "timestamp"
        ].dropna()

        if not timestamps.empty:
            last_updated = timestamps.max()

    render_data_source(
        data_source,
        timestamp=last_updated,
        calibrated=calibrated,
    )

    if df.empty:
        render_empty_state(
            "Chưa có dữ liệu VN30.",
            suggestion=(
                "Hãy nạp dữ liệu DEMO hoặc "
                "thu thập dữ liệu thị trường."
            ),
        )

        if show_footer:
            render_dashboard_footer()

        return

    kpis = calculate_overview_kpis(
        df,
        alerts_df,
    )

    # --------------------------------------------------------
    # KPI ROW
    # --------------------------------------------------------

    st.subheader("Tổng quan thị trường")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        render_metric_card(
            "Mã có điểm hợp lệ",
            kpis["valid_symbols"],
            decimals=0,
            help_text=(
                "Số mã có Liquidity Score hợp lệ."
            ),
        )

    with col2:
        render_metric_card(
            "Liquidity Score TB",
            kpis["average_score"],
            decimals=1,
            help_text=(
                "Điểm thanh khoản trung bình "
                "của các mã hợp lệ."
            ),
        )

    with col3:
        render_metric_card(
            "Spread TB",
            kpis["average_spread_bps"],
            suffix=" bps",
            decimals=2,
        )

    with col4:
        render_metric_card(
            "Cảnh báo nghiêm trọng",
            kpis["critical_alerts"],
            decimals=0,
            help_text=(
                "Số bản ghi cảnh báo CRITICAL "
                "trong tập dữ liệu được truyền vào."
            ),
        )

    st.caption(
        f"Số mã xuất hiện trong dữ liệu: "
        f"{kpis['total_symbols']}/30"
    )

    st.divider()

    # --------------------------------------------------------
    # RANKING
    # --------------------------------------------------------

    st.subheader("Xếp hạng thanh khoản VN30")

    if "liquidity_score" in df.columns:

        ranking_df = build_liquidity_ranking(
            df,
            latest_only=True,
        )

        summary = summarize_liquidity_ranking(
            ranking_df
        )

        st.caption(
            f"Số mã được xếp hạng: "
            f"{summary.ranked_symbols}"
        )

        chart = create_liquidity_ranking_chart(
            ranking_df,
            top_n=15,
        )

        render_plotly_chart(
            chart,
            key="overview_ranking_chart",
        )

        render_ranking_table(
            ranking_df,
            max_rows=30,
        )

    else:
        st.warning(
            "Dữ liệu chưa có Liquidity Score."
        )

    st.divider()

    # --------------------------------------------------------
    # SPREAD AND OBI
    # --------------------------------------------------------

    st.subheader("Áp lực và chi phí giao dịch")

    left, right = st.columns(2)

    with left:
        spread_chart = create_market_spread_chart(
            df,
            top_n=15,
        )

        render_plotly_chart(
            spread_chart,
            key="overview_spread_chart",
        )

    with right:
        obi_chart = create_market_obi_chart(
            df,
            top_n=15,
        )

        render_plotly_chart(
            obi_chart,
            key="overview_obi_chart",
        )

    st.caption(
        "Spread phản ánh chênh lệch giá mua/bán; "
        "OBI phản ánh tương quan khối lượng "
        "chờ mua và chờ bán tại thời điểm quan sát. "
        "Đây không phải tín hiệu dự báo giá chắc chắn."
    )

    st.divider()

    # --------------------------------------------------------
    # ALERTS
    # --------------------------------------------------------

    render_alert_panel(
        alerts_df,
        max_alerts=10,
    )

    if show_footer:
        render_dashboard_footer()


# ============================================================
# 7. SELF-TEST / DEMO PREVIEW
# ============================================================

if __name__ == "__main__":

    st.set_page_config(
        page_title="VN30 Liquidity Radar",
        page_icon="📡",
        layout="wide",
    )

    sample_df = pd.DataFrame(
        [
            {
                "symbol": "FPT",
                "timestamp": "2026-11-06 09:30:00",
                "liquidity_score": 86.5,
                "liquidity_label": "EXCELLENT",
                "liquidity_is_valid": True,
                "relative_spread_bps": 12.4,
                "obi": -0.35,
                "total_depth_value": 9_000_000_000,
            },
            {
                "symbol": "VCB",
                "timestamp": "2026-11-06 09:30:00",
                "liquidity_score": 79.2,
                "liquidity_label": "GOOD",
                "liquidity_is_valid": True,
                "relative_spread_bps": 18.1,
                "obi": 0.42,
                "total_depth_value": 7_000_000_000,
            },
            {
                "symbol": "HPG",
                "timestamp": "2026-11-06 09:30:00",
                "liquidity_score": 63.8,
                "liquidity_label": "MODERATE",
                "liquidity_is_valid": True,
                "relative_spread_bps": 28.6,
                "obi": -0.61,
                "total_depth_value": 5_000_000_000,
            },
        ]
    )

    sample_alerts = pd.DataFrame(
        [
            {
                "symbol": "HPG",
                "severity": "CRITICAL",
                "message": "Spread tăng mạnh.",
            },
            {
                "symbol": "FPT",
                "severity": "WARNING",
                "message": "Áp lực dư bán tăng.",
            },
        ]
    )

    render_overview(
        sample_df,
        sample_alerts,
        data_source="SIMULATED",
        calibrated=False,
    )
