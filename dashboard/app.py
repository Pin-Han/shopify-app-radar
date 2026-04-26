"""
app.py — Streamlit 儀表板主程式

執行方式：
  streamlit run dashboard/app.py
"""

import os
import sys
import sqlite3
import streamlit as st

# 加入專案根目錄
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "shopify_apps.db")

st.set_page_config(
    page_title="Shopify App Radar",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("📡 Shopify App Radar")
st.caption("Shopify App Store 市場研究工具 · 個人使用")

# 檢查資料庫是否存在
if not os.path.exists(DB_PATH):
    st.warning("尚未有資料。請先執行爬蟲：")
    st.code("python scripts/run_scrape.py --keywords seo --limit 20")
    st.stop()

# 連線確認
try:
    conn = sqlite3.connect(DB_PATH)
    count = conn.execute("SELECT COUNT(*) FROM apps").fetchone()[0]
    conn.close()
    st.success(f"資料庫已連線 · 共 {count} 筆 App 資料")
except Exception as e:
    st.error(f"資料庫錯誤：{e}")
    st.stop()

st.markdown("""
### 導覽
使用左側選單切換各分析頁面：

- **總覽** — 分類統計、評分分佈、定價策略
- **競品分析** — 依評論數排行、個別 App 比較
- **定價分析** — 月費區間、免費試用比例
""")
