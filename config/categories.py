"""
categories.py — 分類設定檔

新增分類只需要在 CATEGORIES 加一筆 dict，其他地方自動生效。

欄位說明：
  slug      : 唯一識別碼（英文小寫，用於 DB 與 CLI）
  name      : 顯示名稱（中文）
  keywords  : 用於 sitemap 過濾的關鍵字（比對 App URL slug）
  color     : 儀表板顯示顏色（Streamlit 支援的顏色名稱或 hex）
  description: 分類簡述
"""

CATEGORIES: list[dict] = [
    {
        "slug": "seo",
        "name": "SEO",
        "keywords": ["seo", "schema", "sitemap", "meta-tag", "rich-snippet", "structured-data"],
        "color": "#378ADD",
        "description": "搜尋引擎優化、結構化資料、Sitemap 管理",
    },
    {
        "slug": "reviews",
        "name": "Reviews / 評論",
        "keywords": ["review", "testimonial", "rating", "ugc", "photo-review", "product-review"],
        "color": "#1D9E75",
        "description": "商品評論、用戶生成內容、社會證明",
    },
    {
        "slug": "upsell",
        "name": "Upsell / 追加銷售",
        "keywords": ["upsell", "cross-sell", "bundle", "frequently-bought", "post-purchase", "order-bump"],
        "color": "#D85A30",
        "description": "追加銷售、商品組合、購後推薦",
    },
    {
        "slug": "loyalty",
        "name": "Loyalty / 忠誠度",
        "keywords": ["loyalty", "reward", "points", "referral", "cashback", "vip"],
        "color": "#7F77DD",
        "description": "點數獎勵、推薦計畫、會員制度",
    },
]

# ── 方便查詢的 helper ─────────────────────────────────────────

def get_by_slug(slug: str) -> dict | None:
    return next((c for c in CATEGORIES if c["slug"] == slug), None)

def all_slugs() -> list[str]:
    return [c["slug"] for c in CATEGORIES]

def all_names() -> list[str]:
    return [c["name"] for c in CATEGORIES]

def slug_to_name(slug: str) -> str:
    cat = get_by_slug(slug)
    return cat["name"] if cat else slug

def name_to_slug(name: str) -> str:
    cat = next((c for c in CATEGORIES if c["name"] == name), None)
    return cat["slug"] if cat else name
