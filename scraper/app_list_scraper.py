"""
app_list_scraper.py — 從 Shopify App Store sitemap 取得 App URL 清單

策略：
  Shopify App Store 的列表頁是 JS 動態渲染，無法直接爬取。
  但 sitemap.xml 包含所有 App 的靜態 URL（~5,800 筆），
  可用關鍵字過濾出目標分類的 App slug。

使用方式：
  from scraper.app_list_scraper import fetch_app_slugs
  slugs = fetch_app_slugs(keywords=["seo"])
"""

import re
import time
import requests
from typing import Optional

SITEMAP_INDEX_URL = "https://apps.shopify.com/sitemap.xml"
SITEMAP_APPS_URL = "https://apps.shopify.com/sitemap_apps_en.xml"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def fetch_all_app_urls(session: Optional[requests.Session] = None) -> list[str]:
    """
    從 sitemap.xml 取得所有 App URL。
    回傳格式：["https://apps.shopify.com/plug-in-seo", ...]
    """
    s = session or requests.Session()
    s.headers.update(HEADERS)

    resp = s.get(SITEMAP_APPS_URL, timeout=60)
    resp.raise_for_status()

    urls = re.findall(r"<loc>(https://apps\.shopify\.com/[^<]+)</loc>", resp.text)

    # 過濾掉非 App 頁面（分類、搜尋、sitemap 索引等）
    skip_patterns = [
        "/categories/", "/search", "/stories", "/sitemap",
        "/partner", "/cdn", "/set_locale",
    ]
    app_urls = [
        u for u in urls
        if not any(p in u for p in skip_patterns)
        and u != "https://apps.shopify.com/"
    ]

    return app_urls


def url_to_slug(url: str) -> str:
    """https://apps.shopify.com/plug-in-seo → plug-in-seo"""
    return url.rstrip("/").split("/")[-1]


def fetch_app_slugs(
    keywords: Optional[list[str]] = None,
    session: Optional[requests.Session] = None,
    verbose: bool = True,
) -> list[str]:
    """
    取得符合關鍵字的 App slug 清單。

    參數：
        keywords: 過濾用關鍵字（比對 slug），如 ["seo", "schema"]。
                  None 表示回傳全部。
        session:  可傳入已建立的 requests.Session（共用）。
        verbose:  是否印出進度。

    回傳：
        ["plug-in-seo", "smart-seo", ...] 的 slug 清單
    """
    if verbose:
        print("正在取得 sitemap.xml ...")

    all_urls = fetch_all_app_urls(session)

    if verbose:
        print(f"sitemap 共 {len(all_urls)} 個 App URL")

    if not keywords:
        return [url_to_slug(u) for u in all_urls]

    # 關鍵字過濾（比對 URL slug，不分大小寫）
    keywords_lower = [k.lower() for k in keywords]
    matched = [
        url_to_slug(u) for u in all_urls
        if any(kw in u.lower() for kw in keywords_lower)
    ]

    if verbose:
        print(f"關鍵字 {keywords} 過濾後：{len(matched)} 個 App")

    return matched


if __name__ == "__main__":
    slugs = fetch_app_slugs(keywords=["seo"])
    print(f"\n共找到 {len(slugs)} 個 SEO 相關 App：")
    for s in slugs[:20]:
        print(f"  {s}")
    if len(slugs) > 20:
        print(f"  ... (省略 {len(slugs) - 20} 筆)")
