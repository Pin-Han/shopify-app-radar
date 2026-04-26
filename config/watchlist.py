"""
config/watchlist.py — 每個主題的熱門競品觀察清單

用途：
  - 指定要深度分析的 App slug（評論爬取、功能分析）
  - 只需在這裡新增 slug，scraper 會自動處理

slug 來源：https://apps.shopify.com/<slug>
"""

from typing import Optional

# ─── 競品清單 ─────────────────────────────────────────────────────────────────
# 格式：{"slug": "app-slug", "name": "顯示名稱（選填）"}
# name 留空時會從爬蟲結果自動填入

WATCHLIST: dict[str, list[dict]] = {
    "seo": [
        {"slug": "plug-in-seo",         "name": "Plug In SEO"},
        {"slug": "seo-manager",          "name": "SEO Manager"},
        {"slug": "smart-seo",            "name": "Smart SEO"},
        {"slug": "avada-seo-suite",      "name": "Avada SEO Suite"},
        {"slug": "json-ld-for-seo",      "name": "JSON-LD for SEO"},
        {"slug": "tinyseo",              "name": "TinySEO"},
        {"slug": "seo-king",             "name": "SEO King"},
        {"slug": "booster-apps-seo-optimizer", "name": "Booster SEO & Image Optimizer"},
    ],
    "reviews": [
        {"slug": "yotpo-social-reviews", "name": "Yotpo"},
        {"slug": "judge-me-product-reviews", "name": "Judge.me"},
        {"slug": "loox",                 "name": "Loox"},
        {"slug": "okendo-reviews-loyalty", "name": "Okendo"},
        {"slug": "stamped-io",           "name": "Stamped.io"},
        {"slug": "rivyo-product-review", "name": "Rivyo"},
    ],
    "upsell": [
        {"slug": "honeycomb-upsell-fbt", "name": "Honeycomb Upsell"},
        {"slug": "frequently-bought-together", "name": "Frequently Bought Together"},
        {"slug": "bold-upsell",          "name": "Bold Upsell"},
        {"slug": "aftersell-post-purchase-upsell", "name": "AfterSell"},
        {"slug": "zipify-one-click-upsell", "name": "Zipify OCU"},
    ],
    "loyalty": [
        {"slug": "smile-io",             "name": "Smile: Loyalty & Rewards"},
        {"slug": "loyalty-lion",         "name": "LoyaltyLion"},
        {"slug": "growave",              "name": "Growave"},
        {"slug": "yotpo-loyalty-rewards", "name": "Yotpo Loyalty"},
        {"slug": "bon-loyalty",          "name": "BON Loyalty"},
    ],
}


# ─── Helper 函式 ──────────────────────────────────────────────────────────────

def get_watchlist(category_slug: str) -> list[dict]:
    """回傳某分類的觀察清單（找不到回傳空 list）"""
    return WATCHLIST.get(category_slug, [])


def get_slugs(category_slug: str) -> list[str]:
    """回傳某分類的 App slug 列表"""
    return [item["slug"] for item in WATCHLIST.get(category_slug, [])]


def all_watched_slugs() -> list[str]:
    """回傳所有分類的所有 slug（去重）"""
    slugs = []
    for items in WATCHLIST.values():
        for item in items:
            if item["slug"] not in slugs:
                slugs.append(item["slug"])
    return slugs


def get_category_for_slug(slug: str) -> Optional[str]:
    """找出某 slug 屬於哪個分類（找不到回傳 None）"""
    for category, items in WATCHLIST.items():
        for item in items:
            if item["slug"] == slug:
                return category
    return None


def add_to_watchlist(category_slug: str, slug: str, name: str = "") -> None:
    """動態新增 App 到觀察清單（執行期用，不寫回檔案）"""
    if category_slug not in WATCHLIST:
        WATCHLIST[category_slug] = []
    existing = [i["slug"] for i in WATCHLIST[category_slug]]
    if slug not in existing:
        WATCHLIST[category_slug].append({"slug": slug, "name": name})
