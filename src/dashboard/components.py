
"""
VN30 LIQUIDITY RADAR
File: src/dashboard/components.py

Reusable Streamlit UI components.

Responsibilities:
- Page header
- Metric cards
- Liquidity score display
- Data source and freshness indicators
- Alert panels
- Ranking tables
- Missing-data notices
- Calibration warnings

No VPBankS API calls.
No database access.
No financial calculations.
"""

from datetime import datetime
from math import isfinite
from typing import Any, Optional
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st


# ============================================================
# 1. CONSTANTS
# ============================================================

VIETNAM_TZ = ZoneInfo("Asia/Ho_Chi_Minh")

SEVERITY_LABELS = {
    "INFO": "Thông tin",
    "WARNING": "Cảnh báo",
    "CRITICAL": "Nghiêm trọng",
}

LIQUIDITY_LABELS = {
    "EXCELLENT": "Thanh khoản rất tốt",
    "GOOD": "Thanh khoản tốt",
    "MODERATE": "Thanh khoản trung bình",
    "WEAK": "Thanh khoản yếu",
    "CRITICAL": "Thanh khoản rất yếu",
    "INSUFFICIENT_DATA": "Chưa đủ dữ liệu",
}

DISPLAY_COLUMNS = {
    "rank": "Hạng",
    "symbol": "Mã CP",
    "liquidity_score": "Điểm thanh khoản",
    "liquidity_label": "Phân loại",
    "relative_spread_bps": "Spread (bps)",
    "obi": "OBI",
    "total_depth_value": "Depth (VND)",
    "slippage_bps": "Slippage (bps)",
    "foreign_net_ratio": "Khối ngoại (%)",
    "timestamp": "Cập nhật",
}


# ============================================================
# 2. VALUE HELPERS
# ============================================================

def _safe_number(value: Any) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None

    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None

    return number if isfinite(number) else None


def format_number(
    value: Any,
    decimals: int = 2,
    suffix: str = "",
) -> str:
    """
    Format numeric values safely.

    Missing/invalid values display as N/A.
    """

    number = _safe_number(value)

    if number is None:
        return "N/A"

    return f"{number:,.{decimals}f}{suffix}"


def format_vnd(
    value: Any,
    decimals: int = 2,
) -> str:
    """
    Display VND amounts using compact units.

    Examples:
        1,500,000,000 -> 1.50 tỷ VND
        25,000,000 -> 25.00 triệu VND
    """

    number = _safe_number(value)

    if number is None:
        return "N/A"

    absolute = abs(number)

    if absolute >= 1_000_000_000:
        return (
            f"{number / 1_000_000_000:,.{decimals}f}"
            " tỷ VND"
        )

    if absolute >= 1_000_000:
        return (
            f"{number / 1_000_000:,.{decimals}f}"
            " triệu VND"
        )

    return f"{number:,.0f} VND"


def format_timestamp(value: Any) -> str:
    """
    Format a timestamp in Vietnam local time.

    Naive timestamps are interpreted as
    Vietnam exchange-local timestamps.
    """

    if value is None:
        return "N/A"

    try:
        timestamp = pd.to_datetime(
            value,
            errors="coerce",
        )
    except (TypeError, ValueError, OverflowError):
        return "N/A"

    if pd.isna(timestamp):
        return "N/A"

    if timestamp.tzinfo is None:
        timestamp = timestamp.tz_localize(
            VIETNAM_TZ
        )
    else:
        timestamp = timestamp.tz_convert(
            VIETNAM_TZ
        )

    return timestamp.strftime(
        "%d/%m/%Y %H:%M:%S"
    )


# ============================================================
# 3. PAGE HEADER
# ============================================================

def render_page_header(
    title: str,
    subtitle: Optional[str] = None,
    *,
    icon: str = "📊",
) -> None:
    """
    Render a consistent page heading.
    """

    st.title(f"{icon} {title}")

    if subtitle:
        st.caption(subtitle)


# ============================================================
# 4. DATA SOURCE INDICATOR
# ============================================================

def render_data_source(
    data_source: str = "UNKNOWN",
    *,
    timestamp: Any = None,
    calibrated: Optional[bool] = None,
) -> None:
    """
    Display data origin, update time
    and model calibration status.
    """

    source = str(
        data_source or "UNKNOWN"
    ).strip().upper()

    if source in {
        "SIMULATED",
        "DEMO",
        "MOCK",
    }:
        st.info(
            "🧪 DEMO MODE — Dữ liệu mô phỏng, "
            "không phải dữ liệu giao dịch thực."
        )

    elif source in {
        "VPBANKS",
        "VPBANKS_NEO",
        "LIVE",
    }:
        st.caption(
            "Nguồn dữ liệu: VPBankS NEO API"
        )

    else:
        st.caption(
            f"Nguồn dữ liệu: {source}"
        )

    if timestamp is not None:
        st.caption(
            "Cập nhật dữ liệu: "
            + format_timestamp(timestamp)
        )

    if calibrated is False:
        st.warning(
            "Các ngưỡng và điểm thanh khoản "
            "đang ở cấu hình thử nghiệm, "
            "chưa hiệu chỉnh bằng dữ liệu thực."
        )


# ============================================================
# 5. METRIC CARD
# ============================================================

def render_metric_card(
    label: str,
    value: Any,
    *,
    suffix: str = "",
    decimals: int = 2,
    help_text: Optional[str] = None,
    delta: Optional[str] = None,
) -> None:
    """
    Render a standard Streamlit metric card.
    """

    display_value = format_number(
        value,
        decimals=decimals,
        suffix=suffix,
    )

    st.metric(
        label=label,
        value=display_value,
        delta=delta,
        help=help_text,
    )


# ============================================================
# 6. LIQUIDITY SCORE CARD
# ============================================================

def render_liquidity_score(
    score: Any,
    label: Optional[str] = None,
    *,
    calibrated: Optional[bool] = None,
) -> None:
    """
    Render a 0-100 liquidity score.

    Classification is supplied by the
    Analytics Engine, not recalculated here.
    """

    numeric_score = _safe_number(score)

    if numeric_score is None:
        st.metric(
            "Liquidity Score",
            "N/A",
        )
        st.caption("Chưa đủ dữ liệu để chấm điểm.")
        return

    st.metric(
        "Liquidity Score",
        f"{numeric_score:.1f}/100",
    )

    progress = max(
        0.0,
        min(numeric_score / 100.0, 1.0),
    )

    st.progress(progress)

    normalized_label = str(
        label or "UNKNOWN"
    ).upper()

    description = LIQUIDITY_LABELS.get(
        normalized_label,
        normalized_label,
    )

    st.caption(
        f"Phân loại: {description}"
    )

    if calibrated is False:
        st.caption(
            "Điểm theo ngưỡng thử nghiệm."
        )


# ============================================================
# 7. ORDER BOOK PRESSURE
# ============================================================

def render_order_book_pressure(
    obi: Any,
) -> None:
    """
    Visualize bid/ask pressure from OBI.

    OBI ranges from -1 to +1.

    Positive: more displayed bid volume.
    Negative: more displayed ask volume.

    This is not a price prediction.
    """

    value = _safe_number(obi)

    st.subheader("Áp lực sổ lệnh")

    if value is None or not -1 <= value <= 1:
        st.caption(
            "Không có dữ liệu OBI hợp lệ."
        )
        return

    bid_share = (value + 1.0) / 2.0
    ask_share = 1.0 - bid_share

    st.progress(
        max(0.0, min(bid_share, 1.0))
    )

    left, right = st.columns(2)

    with left:
        st.caption(
            f"Dư mua tương đối: "
            f"{bid_share * 100:.1f}%"
        )

    with right:
        st.caption(
            f"Dư bán tương đối: "
            f"{ask_share * 100:.1f}%"
        )

    if value > 0.2:
        st.info(
            "Sổ lệnh nghiêng về phía dư mua."
        )

    elif value < -0.2:
        st.warning(
            "Sổ lệnh nghiêng về phía dư bán."
        )

    else:
        st.caption(
            "Áp lực mua/bán tương đối cân bằng."
        )


# ============================================================
# 8. RANKING TABLE
# ============================================================

def render_ranking_table(
    ranking_df: pd.DataFrame,
    *,
    max_rows: int = 30,
) -> None:
    """
    Display ranked VN30 stocks.

    The Analytics Engine must calculate
    rank and liquidity_score beforehand.
    """

    st.subheader("Bảng xếp hạng thanh khoản")

    if ranking_df is None or ranking_df.empty:
        st.info(
            "Chưa có dữ liệu xếp hạng."
        )
        return

    selected_columns = [
        column
        for column in DISPLAY_COLUMNS
        if column in ranking_df.columns
    ]

    if not selected_columns:
        st.warning(
            "Không tìm thấy các cột xếp hạng."
        )
        return

    display_df = ranking_df[
        selected_columns
    ].head(max_rows).copy()

    display_df = display_df.rename(
        columns=DISPLAY_COLUMNS
    )

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True,
    )


# ============================================================
# 9. ALERT PANEL
# ============================================================

def render_alert_panel(
    alerts_df: pd.DataFrame,
    *,
    max_alerts: int = 10,
) -> None:
    """
    Render recent liquidity alerts.
    """

    st.subheader("Cảnh báo thanh khoản")

    if alerts_df is None or alerts_df.empty:
        st.success(
            "Chưa có cảnh báo trong dữ liệu hiện tại."
        )
        return

    required = {
        "symbol",
        "severity",
        "message",
    }

    if not required.issubset(
        alerts_df.columns
    ):
        st.warning(
            "Dữ liệu cảnh báo thiếu cột bắt buộc."
        )
        return

    for record in (
        alerts_df.head(max_alerts)
        .to_dict(orient="records")
    ):
        symbol = str(
            record.get("symbol", "")
        )

        severity = str(
            record.get("severity", "INFO")
        ).upper()

        message = str(
            record.get("message", "")
        )

        text = f"**{symbol}** — {message}"

        if severity == "CRITICAL":
            st.error(text)

        elif severity == "WARNING":
            st.warning(text)

        else:
            st.info(text)


# ============================================================
# 10. MISSING DATA NOTICE
# ============================================================

def render_missing_data_notice(
    missing_metrics: Any,
) -> None:
    """
    Show metrics excluded from scoring.
    """

    if missing_metrics is None:
        return

    if isinstance(missing_metrics, str):
        metrics = [
            item.strip()
            for item in missing_metrics.split(",")
            if item.strip()
        ]

    elif isinstance(
        missing_metrics,
        (list, tuple, set),
    ):
        metrics = [
            str(item)
            for item in missing_metrics
        ]

    else:
        return

    if not metrics:
        return

    st.warning(
        "Một số chỉ tiêu không đủ dữ liệu: "
        + ", ".join(metrics)
    )


# ============================================================
# 11. EMPTY STATE
# ============================================================

def render_empty_state(
    message: str = "Chưa có dữ liệu để hiển thị.",
    *,
    suggestion: Optional[str] = None,
) -> None:
    """
    Reusable empty-data display.
    """

    st.info(message)

    if suggestion:
        st.caption(suggestion)


# ============================================================
# 12. DASHBOARD FOOTER
# ============================================================

def render_dashboard_footer() -> None:
    """
    Display methodology and risk disclaimer.
    """

    st.divider()

    st.caption(
        "VN30 Liquidity Radar | "
        "Phân tích thanh khoản và áp lực sổ lệnh."
    )

    st.caption(
        "Các chỉ tiêu phản ánh trạng thái "
        "thanh khoản quan sát được, không phải "
        "khuyến nghị mua hoặc bán chứng khoán."
    )


# ============================================================
# 13. SELF-TEST / UI PREVIEW
# ============================================================

if __name__ == "__main__":

    st.set_page_config(
        page_title="VN30 Liquidity Radar",
        page_icon="📊",
        layout="wide",
    )

    render_page_header(
        "VN30 Liquidity Radar",
        "Component preview — dữ liệu mô phỏng",
    )

    render_data_source(
        "SIMULATED",
        timestamp="2026-11-06 09:30:00",
        calibrated=False,
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        render_liquidity_score(
            86.5,
            "EXCELLENT",
            calibrated=False,
        )

    with col2:
        render_metric_card(
            "Spread",
            12.4,
            suffix=" bps",
        )

    with col3:
        render_metric_card(
            "Slippage",
            5.5,
            suffix=" bps",
        )

    render_order_book_pressure(-0.65)

    sample_ranking = pd.DataFrame(
        [
            {
                "rank": 1,
                "symbol": "FPT",
                "liquidity_score": 86.5,
                "liquidity_label": "EXCELLENT",
                "relative_spread_bps": 12.4,
                "obi": -0.65,
            },
            {
                "rank": 2,
                "symbol": "VCB",
                "liquidity_score": 78.2,
                "liquidity_label": "GOOD",
                "relative_spread_bps": 15.0,
                "obi": 0.12,
            },
        ]
    )

    render_ranking_table(sample_ranking)

    sample_alerts = pd.DataFrame(
        [
            {
                "symbol": "FPT",
                "severity": "CRITICAL",
                "message": (
                    "Spread tăng bất thường."
                ),
            },
            {
                "symbol": "VCB",
                "severity": "WARNING",
                "message": (
                    "Áp lực dư bán gia tăng."
                ),
            },
        ]
    )

    render_alert_panel(sample_alerts)

    render_dashboard_footer()
