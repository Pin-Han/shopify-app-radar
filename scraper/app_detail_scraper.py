"""
app_detail_scraper.py — 爬取單一 App 詳細頁面

資料來源：
  - JSON-LD (<script type="application/ld+json">)：name, brand(developer), rating, reviewCount
  - HTML parsing：pricing plans, Built for Shopify badge, tagline

使用方式：
  from scraper.app_detail_scraper import scrape_app
  app = scrape_app("plug-in-seo")
"""

import json
import re
import time
from datetime import datetime, timezone
from typing import Optional

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://apps.shopify.com"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

REQUEST_DELAY = 2.0  # 秒，請勿設太低


# ── 主要爬取函式 ─────────────────────────────────────────────

def scrape_app(
    slug: str,
    session: Optional[requests.Session] = None,
    delay: float = REQUEST_DELAY,
) -> Optional[dict]:
    """
    爬取單一 App 詳細頁面。

    回傳：
        {
            "slug": "plug-in-seo",
            "url": "https://apps.shopify.com/plug-in-seo",
            "name": "Plug in SEO",
            "developer": "Plug in Useful",
            "tagline": "...",
            "description": "...",
            "rating": 4.6,
            "review_count": 665,
            "built_for_shopify": True,
            "pricing_plans": [
                {"plan_name": "Free", "price_text": "Free", "price_monthly": 0.0,
                 "is_free": True, "has_free_trial": False},
                {"plan_name": "Standard", "price_text": "$49.99/month",
                 "price_monthly": 49.99, "is_free": False, "has_free_trial": False},
            ],
            "scraped_at": "2026-04-26T14:00:00+00:00",
        }
        或 None（爬取失敗時）
    """
    s = session or requests.Session()
    s.headers.update(HEADERS)

    url = f"{BASE_URL}/{slug}"
    try:
        time.sleep(delay)
        resp = s.get(url, timeout=20)
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"  [ERROR] {slug}: {e}")
        return None

    soup = BeautifulSoup(resp.text, "lxml")

    # ── 1. JSON-LD（最可靠的核心資料）──
    core = _parse_jsonld(soup)

    # ── 2. Tagline（<title> tag 第一段）──
    tagline = _parse_tagline(soup)

    # ── 3. Built for Shopify badge ──
    built_for_shopify = _parse_built_for_shopify(resp.text)

    # ── 4. Pricing plans（含 features）──
    pricing_plans = _parse_pricing(soup)

    # ── 5. Launched date ──
    launched_date = _parse_launched_date(soup)

    # ── 6. Categories ──
    categories = _parse_categories(soup)

    # ── 7. Works with ──
    works_with = _parse_works_with(soup)

    # ── 8. Trial days ──
    trial_days = _parse_trial_days(soup)

    return {
        "slug": slug,
        "url": url,
        "name": core.get("name"),
        "developer": core.get("developer"),
        "tagline": tagline,
        "description": core.get("description"),
        "rating": core.get("rating"),
        "review_count": core.get("review_count"),
        "built_for_shopify": built_for_shopify,
        "launched_date": launched_date,
        "categories": categories,
        "works_with": works_with,
        "trial_days": trial_days,
        "pricing_plans": pricing_plans,
        "scraped_at": datetime.now(timezone.utc).isoformat(),
    }


# ── 解析輔助函式 ─────────────────────────────────────────────

def _parse_jsonld(soup: BeautifulSoup) -> dict:
    """從 JSON-LD script tag 解析核心資料。"""
    script = soup.find("script", {"type": "application/ld+json"})
    if not script:
        return {}

    try:
        data = json.loads(script.string or "")
    except (json.JSONDecodeError, AttributeError):
        return {}

    result = {}
    result["name"] = data.get("name")
    result["description"] = data.get("description")
    result["developer"] = data.get("brand")

    agg = data.get("aggregateRating", {})
    if agg:
        result["rating"] = float(agg.get("ratingValue", 0) or 0)
        result["review_count"] = int(agg.get("ratingCount", 0) or 0)

    return result


def _parse_tagline(soup: BeautifulSoup) -> Optional[str]:
    """從 <title> 解析 App tagline（格式：App Name - tagline | Shopify App Store）"""
    title_tag = soup.find("title")
    if not title_tag:
        return None
    title = title_tag.get_text(strip=True)
    # 格式："App Name - tagline | Shopify App Store"
    parts = title.split(" | ")[0].split(" - ", 1)
    return parts[1].strip() if len(parts) > 1 else None


def _parse_built_for_shopify(html: str) -> bool:
    """檢查頁面是否有 Built for Shopify badge。"""
    return "Built for Shopify" in html


def _parse_pricing(soup: BeautifulSoup) -> list[dict]:
    """
    解析定價方案區塊。
    對應 HTML 結構（截至 2026-04）：
      - 方案名稱：data-test-id="name"
      - 價格：data-pricing-component-target="cardHeadingPrice" 內的 aria-label
    """
    plans = []

    plan_cards = soup.find_all(
        "div", class_=lambda c: c and "pricing-plan-card" in c
    )

    for card in plan_cards:
        plan = _parse_single_plan(card)
        if plan:
            plans.append(plan)

    # fallback：若找不到 pricing-plan-card，嘗試 pricingCard class
    if not plans:
        plan_cards = soup.find_all(
            "div", class_=lambda c: c and "pricingCard" in c
        )
        for card in plan_cards:
            plan = _parse_single_plan(card)
            if plan:
                plans.append(plan)

    # 若完全沒有方案，嘗試從 Free 關鍵字推斷
    if not plans:
        plans = _fallback_pricing(soup)

    return plans


def _parse_single_plan(card) -> Optional[dict]:
    """解析單一定價方案 card。"""
    # 方案名稱
    name_el = card.find(attrs={"data-test-id": "name"})
    plan_name = name_el.get_text(strip=True) if name_el else None

    # 價格（aria-label 格式如 "$9.99/month" 或 "Free"）
    price_el = card.find(attrs={"data-pricing-component-target": "cardHeadingPrice"})
    price_text = None
    price_monthly = 0.0
    is_free = False

    if price_el:
        h3 = price_el.find("h3")
        if h3:
            price_text = h3.get("aria-label", "").strip()

    if not price_text:
        # 嘗試直接找 aria-label
        h3 = card.find("h3", attrs={"aria-label": True})
        if h3:
            price_text = h3.get("aria-label", "").strip()

    if price_text:
        if price_text.lower() in ("free", "free to install", "free plan"):
            is_free = True
            price_monthly = 0.0
        else:
            m = re.search(r"\$([\d.]+)", price_text)
            if m:
                price_monthly = float(m.group(1))

    # 免費試用
    has_free_trial = bool(
        card.find(string=re.compile(r"free trial|day free", re.IGNORECASE))
    )

    # 功能列表
    features = _parse_plan_features(card)

    if not plan_name and not price_text:
        return None

    return {
        "plan_name": plan_name or "Unknown",
        "price_text": price_text or ("Free" if is_free else "Unknown"),
        "price_monthly": price_monthly,
        "is_free": is_free or price_monthly == 0.0,
        "has_free_trial": has_free_trial,
        "features": features,
    }


def _parse_plan_features(card) -> list[str]:
    """解析單一方案 card 的功能列表。"""
    features_header = card.find("p", string=re.compile(r"^\s*Features\s*$"))
    if not features_header:
        return []
    parent = features_header.parent
    feature_list = parent.find("ul")
    if not feature_list:
        return []
    items = []
    for li in feature_list.find_all("li"):
        text = li.get_text(strip=True)
        if text:
            items.append(text)
    return items


def _parse_categories(soup: BeautifulSoup) -> str:
    """解析 App Store 官方功能標籤，回傳逗號分隔字串。"""
    cat_els = soup.find_all(string=re.compile(r"^\s*Categories\s*$"))
    if not cat_els:
        return ""
    container = cat_els[0].parent.parent
    if not container:
        return ""
    col3 = container.find(
        "div", class_=lambda c: c and "tw-col-span-3" in c
    )
    if not col3:
        return ""
    cats = []
    seen = set()
    for el in col3.children:
        if hasattr(el, "name") and el.name == "button":
            break
        if hasattr(el, "name") and el.name == "a":
            text = el.get_text(strip=True)
            if text and text not in seen:
                seen.add(text)
                cats.append(text)
    return ", ".join(cats)


def _parse_works_with(soup: BeautifulSoup) -> str:
    """解析支援整合的第三方工具，回傳逗號分隔字串。"""
    ww_els = soup.find_all(string=re.compile(r"^\s*Works with\s*$"))
    if not ww_els:
        return ""
    container = ww_els[0].parent.parent
    if not container:
        return ""
    items = [
        t.strip() for t in container.stripped_strings
        if t.strip() != "Works with"
    ]
    return ", ".join(items)


def _parse_trial_days(soup: BeautifulSoup) -> int:
    """解析免費試用天數。"""
    trial_els = soup.find_all(
        string=re.compile(r"(\d+).?day\s*(free\s*)?trial", re.IGNORECASE)
    )
    if trial_els:
        m = re.search(r"(\d+)", trial_els[0].strip())
        if m:
            return int(m.group(1))
    return 0


def _parse_launched_date(soup: BeautifulSoup) -> Optional[str]:
    """
    解析 App 上架日期。
    HTML 結構：<p>Launched</p> 在一個 grid div 內，日期文字在同一個容器中。
    例如容器文字為 "LaunchedJune 2, 2011"。
    """
    results = soup.find_all(string=re.compile(r"^\s*Launched\s*$"))
    if not results:
        return None
    container = results[0].parent.parent
    if not container:
        return None
    text = container.get_text(strip=True)
    # 格式："LaunchedJune 2, 2011"
    date_str = text.replace("Launched", "").strip()
    return date_str if date_str else None


def _fallback_pricing(soup: BeautifulSoup) -> list[dict]:
    """最後備援：從頁面文字偵測是否有免費方案。"""
    text = soup.get_text()
    if re.search(r"\bfree\b", text, re.IGNORECASE):
        return [{"plan_name": "Free", "price_text": "Free",
                 "price_monthly": 0.0, "is_free": True, "has_free_trial": False}]
    return []


if __name__ == "__main__":
    import pprint
    result = scrape_app("plug-in-seo")
    if result:
        pprint.pprint(result)
