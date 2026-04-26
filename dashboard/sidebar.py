"""
sidebar.py — 共用側邊欄元件

所有 dashboard pages 在最上方呼叫：
    from dashboard.sidebar import render_sidebar
    category_slug = render_sidebar()

回傳目前選擇的分類 slug，供後續資料查詢使用。
"""

import sys
import os
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.categories import CATEGORIES, name_to_slug, slug_to_name
from dashboard.data_loader import last_updated, data_source


def render_sidebar() -> str:
    """
    渲染側邊欄，回傳選中的 category_slug。
    使用 st.session_state 確保跨頁切換時保持選擇。
    """
    with st.sidebar:
        st.markdown("### 📡 Shopify App Radar")
        st.caption(f"資料更新：{last_updated()}")
        st.caption(f"來源：{data_source()}")
        st.divider()

        # 分類選單
        st.markdown("**分析分類**")
        category_names = [c["name"] for c in CATEGORIES]

        # 從 session_state 取上次選擇（預設第一個）
        default_idx = 0
        if "selected_category" in st.session_state:
            try:
                default_idx = category_names.index(
                    slug_to_name(st.session_state["selected_category"])
                )
            except ValueError:
                default_idx = 0

        selected_name = st.selectbox(
            label="選擇分類",
            options=category_names,
            index=default_idx,
            label_visibility="collapsed",
        )

        selected_slug = name_to_slug(selected_name)
        st.session_state["selected_category"] = selected_slug

        # 分類說明
        cat = next((c for c in CATEGORIES if c["slug"] == selected_slug), None)
        if cat:
            st.caption(cat["description"])

        st.divider()
        st.caption("💡 新增分類請編輯 `config/categories.py`")

    return selected_slug
