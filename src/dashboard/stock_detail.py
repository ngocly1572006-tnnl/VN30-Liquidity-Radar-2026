
"""
VN30 LIQUIDITY RADAR
File: src/dashboard/stock_detail.py

Stock-level liquidity analysis dashboard.

Inputs:
    symbol: selected VN30 stock
    history_df: normalized snapshot + metric history
    alerts_df: optional alert records
    anomaly_df: optional anomaly records

Responsibilities:
- Display latest stock liquidity indicators
- Display three-level order book
- Display historical liquidity charts
- Display foreign trading flow
- Display anomaly signals and stock alerts

No direct VPBankS API calls.
No direct SQLite queries.
"""

from typing import Any, Optional

import pandas as pd
import streamlit as st

from src.dashboard.components import (
    render_page_header,
    render_data_source,
    render_metric_card,
    render_liquidity_score,
    render_order_book_pressure,
    render_alert_panel,
    render_missing_data_notice,
    render_empty_state,
    render_dashboard_footer,
    format_number,
    format_vnd,
)

from src.dashboard.charts import (
    create_liquidity_score_chart,
    create_spread_chart,
    create_obi_chart,
    create_market_depth_chart,
    create_foreign_flow_chart,
    create_slippage_chart,
    create_anomaly_chart,
    create_score_breakdown_chart,
    render_plotly_chart,
)


# ============================================================
# 1. DATA HELPERS
# ============================================================

def _is_true(value: Any) -> bool:
    """
    Accept actual boolean values, not
    arbitrary non-empty strings.
    """

    return value is True or (
        isinstance(value, int)
        and not isinstance(value, bool)
        and value == 1
    )


def prepare_stock_history(
    history_df: Optional[pd.DataFrame],
    symbol: str,
) -> pd.DataFrame:
    """
    Filter and sort one stock's history.

    Timestamps are normalized to UTC for
    correct ordering and comparison.

    Original input is not modified.
    """

    if (
        history_df is None
        or history_df.empty
        or "symbol" not in history_df.columns
        or "timestamp" not in history_df.columns
    ):
        return pd.DataFrame()

    selected = str(symbol).strip().upper()

    df = history_df.copy()

    df["symbol"] = (
        df["symbol"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    df = df[
        df["symbol"] == selected
    ].copy()

    if df.empty:
        return df

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        errors="coerce",
        utc=True,
    )

    df = df.dropna(
        subset=["timestamp"]
    )

    df = df.sort_values(
        "timestamp",
        ascending=True,
    )

    return df.reset_index(drop=True)


def get_latest_stock_snapshot(
    history_df: pd.DataFrame,
) -> Optional[dict]:
    """
    Return the latest stock record.

    The history must already be sorted
    chronologically.
    """

    if history_df is None or history_df.empty:
        return None

    return history_df.iloc[-1].to_dict()


def _filter_symbol_records(
    df: Optional[pd.DataFrame],
    symbol: str,
) -> pd.DataFrame:
    """
    Filter alerts or anomaly records by symbol.
    """

    if df is None or df.empty:
        return pd.DataFrame()

    if "symbol" not in df.columns:
        return pd.DataFrame()

    selected = str(symbol).strip().upper()

    result = df[
        df["symbol"]
        .astype(str)
        .str.strip()
        .str.upper()
        .eq(selected)
    ].copy()

    return result.reset_index(drop=True)


# ============================================================
# 2. ORDER BOOK TABLE
# ============================================================

def build_order_book_table(
    snapshot: dict,
) -> pd.DataFrame:
    """
    Build a three-level order book table.

    Prices:
        VND/share

    Volumes:
        Shares

    Does not calculate or estimate levels
    beyond the three available quotes.
    """

    rows = []

    for level in range(1, 4):
        rows.append({
            "Mức": level,
            "Giá mua (VND)": snapshot.get(
                f"bid{level}"
            ),
            "KL mua (cp)": snapshot.get(
                f"bid_volume{level}"
            ),
            "Giá bán (VND)": snapshot.get(
                f"ask{level}"
            ),
            "KL bán (cp)": snapshot.get(
                f"ask_volume{level}"
            ),
        })

    return pd.DataFrame(rows)


def render_order_book_table(
    snapshot: dict,
) -> None:
    """
    Render three-level bid/ask quotes.
    """

    st.subheader("Sổ lệnh 3 mức giá")

    required = [
        "bid1", "bid2", "bid3",
        "ask1", "ask2", "ask3",
        "bid_volume1", "bid_volume2",
        "bid_volume3", "ask_volume1",
        "ask_volume2", "ask_volume3",
    ]

    if any(
        pd.isna(snapshot.get(column))
        for column in required
    ):
        st.warning(
            "Sổ lệnh thiếu dữ liệu ở một "
            "hoặc nhiều mức giá."
        )
        return

    table = build_order_book_table(
        snapshot
    )

    st.dataframe(
        table,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Giá mua (VND)": st.column_config.NumberColumn(
                format="%,.0f",
            ),
            "Giá bán (VND)": st.column_config.NumberColumn(
                format="%,.0f",
            ),
            "KL mua (cp)": st.column_config.NumberColumn(
                format="%,.0f",
            ),
            "KL bán (cp)": st.column_config.NumberColumn(
                format="%,.0f",
            ),
        },
    )


# ============================================================
# 3. LATEST INDICATORS
# ============================================================

def render_stock_kpis(
    snapshot: dict,
) -> None:
    """
    Render current liquidity indicators.

    Financial metrics must already be
    calculated by the Finance Engine.
    """

    st.subheader("Chỉ tiêu thanh khoản")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        render_liquidity_score(
            snapshot.get("liquidity_score"),
            snapshot.get("liquidity_label"),
            calibrated=(
                snapshot.get("liquidity_calibrated")
            ),
        )

    with col2:
        render_metric_card(
            "Bid–Ask Spread",
            snapshot.get(
                "relative_spread_bps"
            ),
            suffix=" bps",
            decimals=2,
        )

    with col3:
        render_metric_card(
            "Order Book Imbalance",
            snapshot.get("obi"),
            decimals=3,
        )

    with col4:
        render_metric_card(
            "Slippage giả định",
            snapshot.get("slippage_bps"),
            suffix=" bps",
            decimals=2,
        )

    col5, col6, col7 = st.columns(3)

    with col5:
        st.metric(
            "Market Depth",
            format_vnd(
                snapshot.get(
                    "total_depth_value"
                )
            ),
        )

    with col6:
        render_metric_card(
            "Khối ngoại mua/bán ròng",
            snapshot.get(
                "foreign_net_volume"
            ),
            suffix=" cp",
            decimals=0,
        )

    with col7:
        render_metric_card(
            "Tỷ lệ khối ngoại ròng",
            snapshot.get(
                "foreign_net_ratio"
            ),
            suffix="%",
            decimals=2,
        )

    render_missing_data_notice(
        snapshot.get("missing_components")
    )


# ============================================================
# 4. STOCK DETAIL PAGE
# ============================================================

def render_stock_detail(
    symbol: str,
    history_df: Optional[pd.DataFrame],
    alerts_df: Optional[pd.DataFrame] = None,
    anomaly_df: Optional[pd.DataFrame] = None,
    *,
    data_source: str = "UNKNOWN",
    calibrated: Optional[bool] = None,
    show_footer: bool = True,
) -> None:
    """
    Render the complete stock detail page.

    Caller is responsible for loading data
    from DEMO or SQLite repository.
    """

    selected_symbol = (
        str(symbol).strip().upper()
    )

    render_page_header(
        f"Phân tích cổ phiếu {selected_symbol}",
        (
            "Thanh khoản, áp lực sổ lệnh "
            "và các tín hiệu bất thường"
        ),
        icon="🔎",
    )

    history = prepare_stock_history(
        history_df,
        selected_symbol,
    )

    if history.empty:
        render_data_source(
            data_source,
            calibrated=calibrated,
        )

        render_empty_state(
            f"Chưa có dữ liệu cho {selected_symbol}.",
            suggestion=(
                "Hãy nạp dữ liệu lịch sử "
                "hoặc thu thập snapshot."
            ),
        )

        if show_footer:
            render_dashboard_footer()

        return

    snapshot = get_latest_stock_snapshot(
        history
    )

    render_data_source(
        data_source,
        timestamp=snapshot.get("timestamp"),
        calibrated=calibrated,
    )

    # --------------------------------------------------------
    # KPI
    # --------------------------------------------------------

    render_stock_kpis(snapshot)

    st.divider()

    # --------------------------------------------------------
    # ORDER BOOK
    # --------------------------------------------------------

    left, right = st.columns(2)

    with left:
        render_order_book_table(
            snapshot
        )

    with right:
        render_order_book_pressure(
            snapshot.get("obi")
        )

    depth_chart = create_market_depth_chart(
        snapshot,
        symbol=selected_symbol,
    )

    render_plotly_chart(
        depth_chart,
        key=f"depth_{selected_symbol}",
    )

    st.divider()

    # --------------------------------------------------------
    # LIQUIDITY SCORE
    # --------------------------------------------------------

    st.subheader("Diễn biến điểm thanh khoản")

    left, right = st.columns(2)

    with left:
        render_plotly_chart(
            create_liquidity_score_chart(
                history,
                symbol=selected_symbol,
            ),
            key=f"score_{selected_symbol}",
        )

    with right:
        render_plotly_chart(
            create_score_breakdown_chart(
                snapshot,
                symbol=selected_symbol,
            ),
            key=f"breakdown_{selected_symbol}",
        )

    st.divider()

    # --------------------------------------------------------
    # SPREAD AND OBI
    # --------------------------------------------------------

    st.subheader("Chi phí và áp lực sổ lệnh")

    left, right = st.columns(2)

    with left:
        render_plotly_chart(
            create_spread_chart(
                history,
                symbol=selected_symbol,
            ),
            key=f"spread_{selected_symbol}",
        )

    with right:
        render_plotly_chart(
            create_obi_chart(
                history,
                symbol=selected_symbol,
            ),
            key=f"obi_{selected_symbol}",
        )

    st.divider()

    # --------------------------------------------------------
    # SLIPPAGE AND FOREIGN FLOW
    # --------------------------------------------------------

    st.subheader("Trượt giá và giao dịch khối ngoại")

    left, right = st.columns(2)

    with left:
        render_plotly_chart(
            create_slippage_chart(
                history,
                symbol=selected_symbol,
            ),
            key=f"slippage_{selected_symbol}",
        )

    with right:
        render_plotly_chart(
            create_foreign_flow_chart(
                history,
                symbol=selected_symbol,
            ),
            key=f"foreign_{selected_symbol}",
        )

    st.caption(
        "Slippage được ước tính từ độ sâu "
        "sổ lệnh 3 mức giá, không phải chi phí "
        "khớp lệnh thực tế. Dữ liệu khối ngoại "
        "được hiển thị theo từng snapshot, "
        "không tự cộng dồn."
    )

    st.divider()

    # --------------------------------------------------------
    # ANOMALY
    # --------------------------------------------------------

    st.subheader("Phát hiện bất thường")

    stock_anomalies = _filter_symbol_records(
        anomaly_df,
        selected_symbol,
    )

    if stock_anomalies.empty:
        st.info(
            "Chưa có dữ liệu Anomaly Z-score "
            "cho cổ phiếu này."
        )

    else:
        if "metric" in stock_anomalies.columns:
            metrics = sorted(
                stock_anomalies[
                    "metric"
                ].dropna().unique().tolist()
            )

            selected_metric = st.selectbox(
                "Chọn chỉ tiêu anomaly",
                options=metrics,
                key=f"anomaly_metric_{selected_symbol}",
            ) if metrics else None

        else:
            selected_metric = None

        if selected_metric is not None:
            render_plotly_chart(
                create_anomaly_chart(
                    stock_anomalies,
                    symbol=selected_symbol,
                    metric=selected_metric,
                ),
                key=f"anomaly_{selected_symbol}",
            )

    st.divider()

    # --------------------------------------------------------
    # ALERTS
    # --------------------------------------------------------

    stock_alerts = _filter_symbol_records(
        alerts_df,
        selected_symbol,
    )

    render_alert_panel(
        stock_alerts,
        max_alerts=10,
    )

    if show_footer:
        render_dashboard_footer()


# ============================================================
# 5. SELF-TEST / UI PREVIEW
# ============================================================

if __name__ == "__main__":

    st.set_page_config(
        page_title="Stock Detail",
        page_icon="🔎",
        layout="wide",
    )

    times = pd.date_range(
        "2026-11-06 09:00",
        periods=12,
        freq="5min",
    )

    sample_rows = []

    for index, timestamp in enumerate(times):
        sample_rows.append({
            "symbol": "FPT",
            "timestamp": timestamp,
            "bid1": 100000 + index * 100,
            "bid2": 99900 + index * 100,
            "bid3": 99800 + index * 100,
            "ask1": 100100 + index * 100,
            "ask2": 100200 + index * 100,
            "ask3": 100300 + index * 100,
            "bid_volume1": 10000,
            "bid_volume2": 8000,
            "bid_volume3": 6000,
            "ask_volume1": 9000,
            "ask_volume2": 7000,
            "ask_volume3": 5000,
            "liquidity_score": 75 + index,
            "liquidity_label": "GOOD",
            "liquidity_calibrated": False,
            "relative_spread_bps": 12 + index,
            "obi": -0.3 + index * 0.03,
            "weighted_obi": -0.35 + index * 0.03,
            "total_depth_value": 9_000_000_000,
            "foreign_net_volume": 5000 + index * 1000,
            "foreign_net_ratio": 15.5,
            "slippage_bps": 5 + index * 0.5,
            "spread_score": 85,
            "depth_score": 90,
            "slippage_score": 78,
            "missing_components": "",
        })

    sample_history = pd.DataFrame(
        sample_rows
    )

    sample_alerts = pd.DataFrame(
        [
            {
                "symbol": "FPT",
                "severity": "WARNING",
                "message": "Spread có dấu hiệu tăng.",
            },
        ]
    )

    sample_anomalies = pd.DataFrame(
        [
            {
                "symbol": "FPT",
                "timestamp": timestamp,
                "metric": "relative_spread_bps",
                "anomaly_zscore": (
                    index - 6
                ) / 2,
            }
            for index, timestamp in enumerate(times)
        ]
    )

    render_stock_detail(
        "FPT",
        sample_history,
        alerts_df=sample_alerts,
        anomaly_df=sample_anomalies,
        data_source="SIMULATED",
        calibrated=False,
    )
