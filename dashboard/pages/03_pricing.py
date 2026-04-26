"""
03_pricing.py — 定價分析頁
"""

import os
import sys
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from analysis.pricing import (
    load_pricing, pricing_strategy_breakdown,
    price_range_distribution, free_trial_ratio, avg_price_by_review_tier,
)

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "data", "shopify_apps.db")

st.set_page_config(page_title="定價分析 | Shopify App Radar", layout="wide")
st.title("💰 定價分析")

@st.cache_data(ttl=300)
def get_pricing():
    return load_pricing(DB_PATH)

pricing_df = get_pricing()

if pricing_df.empty:
    st.warning("尚無定價資料，請先執行爬蟲。")
    st.stop()

# ── 免費試用比例 ──────────────────────────────────────────────
trial = free_trial_ratio(pricing_df)
col1, col2, col3 = st.columns(3)
col1.metric("有付費方案的 App", pricing_df[pricing_df["is_free"] == 0]["slug"].nunique())
col2.metric("提供免費試用", trial["apps_with_trial"])
col3.metric("免費試用比例", f"{trial['ratio_pct']}%")

st.divider()

# ── 定價策略圓餅圖 ─────────────────────────────────────────────
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("定價策略分佈")
    strategy_df = pricing_strategy_breakdown(pricing_df)
    labels = {
        "freemium": "免費 + 付費",
        "free": "完全免費",
        "trial": "試用 + 月費",
        "paid": "純付費",
    }
    strategy_df["strategy"] = strategy_df["strategy"].map(labels).fillna(strategy_df["strategy"])
    st.bar_chart(strategy_df.set_index("strategy")["count"])

with col_right:
    st.subheader("月費區間分佈")
    price_dist = price_range_distribution(pricing_df)
    if not price_dist.empty:
        st.bar_chart(price_dist.set_index("price_bucket")["count"])

st.divider()

# ── 評論數 vs 定價關聯 ────────────────────────────────────────
st.subheader("評論數 vs 定價：高流量 App 收費更貴嗎？")
tier_df = avg_price_by_review_tier(pricing_df)
if not tier_df.empty:
    tier_df["avg_max_price"] = tier_df["avg_max_price"].round(2)
    st.bar_chart(tier_df.set_index("review_tier")["avg_max_price"])
    st.caption("各評論數層級的平均最高月費（USD）")

st.divider()

# ── 詳細定價方案表 ─────────────────────────────────────────────
st.subheader("所有定價方案明細")
search = st.text_input("搜尋 App", placeholder="輸入 App 名稱")
filtered = pricing_df.copy()
if search:
    filtered = filtered[filtered["app_name"].str.contains(search, case=False, na=False)]

st.dataframe(
    filtered[["app_name", "plan_name", "price_text", "price_monthly", "is_free", "has_free_trial", "rating", "review_count"]],
    use_container_width=True,
    height=400,
)
