"""
01_overview.py — 分類總覽頁
"""

import os
import sys
import streamlit as st
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from analysis.competitor import load_apps, summary_stats, rating_distribution, built_for_shopify_stats
from analysis.pricing import load_pricing, pricing_strategy_breakdown, price_range_distribution

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "data", "shopify_apps.db")

st.set_page_config(page_title="總覽 | Shopify App Radar", layout="wide")
st.title("📊 分類總覽")

# ── 讀取資料 ──────────────────────────────────────────────────
@st.cache_data(ttl=300)
def get_data():
    apps = load_apps(DB_PATH)
    pricing = load_pricing(DB_PATH)
    return apps, pricing

apps_df, pricing_df = get_data()

if apps_df.empty:
    st.warning("尚無資料，請先執行爬蟲。")
    st.stop()

# ── 統計指標卡 ────────────────────────────────────────────────
stats = summary_stats(apps_df)
bfs = built_for_shopify_stats(apps_df)

col1, col2, col3, col4 = st.columns(4)
col1.metric("App 總數", stats["total_apps"])
col2.metric("平均評分", f"{stats['avg_rating']} ★")
col3.metric("平均評論數", stats["avg_reviews"])
col4.metric("Built for Shopify", f"{bfs['built_for_shopify_count']} ({bfs['built_for_shopify_pct']}%)")

st.divider()

# ── 評分分佈 & 定價策略（左右並排）────────────────────────────
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("評分分佈")
    rating_dist = rating_distribution(apps_df)
    if not rating_dist.empty:
        st.bar_chart(rating_dist.set_index("rating_bucket")["count"])

with col_right:
    st.subheader("定價策略分佈")
    if not pricing_df.empty:
        strategy_df = pricing_strategy_breakdown(pricing_df)
        strategy_labels = {
            "freemium": "免費 + 付費（Freemium）",
            "free": "完全免費",
            "trial": "免費試用 + 月費",
            "paid": "純付費",
        }
        strategy_df["strategy"] = strategy_df["strategy"].map(strategy_labels).fillna(strategy_df["strategy"])
        st.bar_chart(strategy_df.set_index("strategy")["count"])
    else:
        st.info("尚無定價資料")

st.divider()

# ── 月費價格帶分佈 ────────────────────────────────────────────
st.subheader("月費價格帶分佈")
if not pricing_df.empty:
    price_dist = price_range_distribution(pricing_df)
    if not price_dist.empty:
        st.bar_chart(price_dist.set_index("price_bucket")["count"])
        paid_count = pricing_df[(pricing_df["is_free"] == 0) & (pricing_df["price_monthly"] > 0)]["slug"].nunique()
        st.caption(f"統計範圍：{paid_count} 個有付費方案的 App")

st.divider()

# ── 完整資料表 ────────────────────────────────────────────────
st.subheader("所有 App 資料")
display_cols = ["name", "developer", "rating", "review_count", "built_for_shopify", "pricing_type"]
available = [c for c in display_cols if c in apps_df.columns]

# 搜尋篩選
search = st.text_input("搜尋 App 名稱或開發者", placeholder="例如：SEO、image")
filtered = apps_df.copy()
if search:
    mask = (
        filtered["name"].str.contains(search, case=False, na=False) |
        filtered["developer"].str.contains(search, case=False, na=False)
    )
    filtered = filtered[mask]

# 評分篩選
min_rating = st.slider("最低評分", 0.0, 5.0, 0.0, 0.5)
filtered = filtered[filtered["rating"] >= min_rating]

st.dataframe(
    filtered[available].reset_index(drop=True),
    use_container_width=True,
    height=400,
)
st.caption(f"顯示 {len(filtered)} / {len(apps_df)} 筆")
