"""
02_competitors.py — 競品分析頁
"""

import os
import sys
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from analysis.competitor import load_apps, rank_by_reviews

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "data", "shopify_apps.db")

st.set_page_config(page_title="競品分析 | Shopify App Radar", layout="wide")
st.title("🏆 競品分析")

@st.cache_data(ttl=300)
def get_apps():
    return load_apps(DB_PATH)

apps_df = get_apps()

if apps_df.empty:
    st.warning("尚無資料，請先執行爬蟲。")
    st.stop()

# ── Top N 排行 ────────────────────────────────────────────────
st.subheader("依評論數排行（競爭強度指標）")
top_n = st.slider("顯示前幾名", 5, 50, 20)
top_df = rank_by_reviews(apps_df, top_n=top_n)

# 加上排名欄
top_df.insert(0, "排名", range(1, len(top_df) + 1))

# Built for Shopify 顯示美化
if "built_for_shopify" in top_df.columns:
    top_df["built_for_shopify"] = top_df["built_for_shopify"].apply(
        lambda x: "✅" if x == 1 else ""
    )

st.dataframe(top_df, use_container_width=True, hide_index=True)

st.divider()

# ── 評分 vs 評論數 散佈圖 ─────────────────────────────────────
st.subheader("評分 vs 評論數")
st.caption("右上角 = 高品質高競爭；右下角 = 高競爭但評分差（用戶有不滿）")

scatter_df = apps_df[["name", "rating", "review_count"]].dropna()
scatter_df = scatter_df.rename(columns={"rating": "評分", "review_count": "評論數"})
st.scatter_chart(scatter_df, x="評論數", y="評分", size="評論數")

st.divider()

# ── Built for Shopify 影響分析 ────────────────────────────────
st.subheader("Built for Shopify 認證影響")
col1, col2 = st.columns(2)

bfs_apps = apps_df[apps_df["built_for_shopify"] == 1]
non_bfs_apps = apps_df[apps_df["built_for_shopify"] == 0]

with col1:
    st.metric("BFS App 平均評分", f"{bfs_apps['rating'].mean():.2f} ★" if not bfs_apps.empty else "N/A")
    st.metric("BFS App 平均評論數", f"{bfs_apps['review_count'].mean():.0f}" if not bfs_apps.empty else "N/A")

with col2:
    st.metric("非 BFS App 平均評分", f"{non_bfs_apps['rating'].mean():.2f} ★" if not non_bfs_apps.empty else "N/A")
    st.metric("非 BFS App 平均評論數", f"{non_bfs_apps['review_count'].mean():.0f}" if not non_bfs_apps.empty else "N/A")
