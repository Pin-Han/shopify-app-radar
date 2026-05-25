"""
scraper/review_scraper.py — 爬取 Shopify App 的評論

評論頁是 SSR（Server-Side Rendered），可直接用 requests 解析。
每頁顯示 10 則評論，透過 ?page=N 換頁。

執行方式（通常由 run_scrape.py 呼叫）：
    from scraper.review_scraper import scrape_reviews
    reviews = scrape_reviews("plug-in-seo", max_pages=10)
"""

import re
import time
import logging
from typing import Optional

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://apps.shopify.com"
logger = logging.getLogger(__name__)


def scrape_reviews(
    slug: str,
    max_pages: int = 20,
    delay: float = 2.0,
    session: Optional[requests.Session] = None,
    star_filter: Optional[int] = None,
) -> list[dict]:
    """
    爬取指定 App 的評論。

    Args:
        slug:        App slug，例如 "plug-in-seo"
        max_pages:   最多爬幾頁（每頁 10 則），預設 20 頁 = 200 則
        delay:       每頁之間的等待秒數
        session:     可傳入共用的 requests.Session
        star_filter: 只爬取特定星等（1~5），None 表示全部

    Returns:
        list of dict，每則評論包含：
          slug, review_id, author, rating, body, date, duration_of_use
    """
    close_session = False
    if session is None:
        session = requests.Session()
        session.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        })
        close_session = True

    all_reviews: list[dict] = []
    base = f"{BASE_URL}/{slug}/reviews"

    for page in range(1, max_pages + 1):
        params: dict = {"page": page}
        if star_filter:
            params["ratings[]"] = star_filter

        try:
            resp = session.get(base, params=params, timeout=15)
            resp.raise_for_status()
        except requests.RequestException as e:
            logger.warning(f"[{slug}] page {page} 請求失敗: {e}")
            break

        page_reviews = _parse_review_page(resp.text, slug)
        if not page_reviews:
            logger.debug(f"[{slug}] page {page} 無評論，停止")
            break

        all_reviews.extend(page_reviews)
        logger.info(f"[{slug}] page {page}: +{len(page_reviews)} 則（共 {len(all_reviews)}）")

        if page < max_pages:
            time.sleep(delay)

    if close_session:
        session.close()

    return all_reviews


def _parse_review_page(html: str, slug: str) -> list[dict]:
    """解析單頁評論 HTML，回傳評論 list。"""
    soup = BeautifulSoup(html, "html.parser")

    # 找到所有評論外層容器 div[id="review-XXXXX"]
    containers = soup.find_all("div", id=re.compile(r"^review-\d+$"))
    reviews = []

    for container in containers:
        review_id = container.get("id", "").replace("review-", "")
        if not review_id:
            continue

        # 跳過 merchant reply（data-merchant-review-reply 屬性）
        if container.find(attrs={"data-merchant-review-reply": True}):
            pass  # merchant reply 在同一 container，之後 filter body 時自然排除

        # 星等
        stars_el = container.find(attrs={"aria-label": re.compile(r"^\d out of 5 stars$")})
        rating = None
        if stars_el:
            m = re.match(r"^(\d)", stars_el.get("aria-label", ""))
            if m:
                rating = int(m.group(1))

        # 評論正文（過濾 merchant reply — 它用 data-merchant-review-reply 包著）
        body = ""
        body_container = container.find(attrs={"data-truncate-review": True})
        if body_container:
            # 排除 merchant reply 區塊
            for reply in body_container.find_all(attrs={"data-merchant-review-reply": True}):
                reply.decompose()
            p = body_container.find("p")
            if p:
                body = p.get_text(strip=True)

        # 跳過純 merchant reply 的 block（body 空代表只有回覆沒有原始評論）
        # 若是 merchant reply container，也跳過
        if container.find(attrs={"data-merchant-review-reply": True}) and not body:
            continue

        # 評論者資訊（order-1 div）
        author = ""
        duration = ""
        order1 = container.find("div", class_=re.compile(r"tw-order-1"))
        if order1:
            spans = order1.find_all("span", {"title": True})
            if spans:
                author = spans[0].get("title", "").strip()
            # duration of use: e.g. "Over 4 years using the app"
            texts = order1.get_text(separator="|", strip=True).split("|")
            for t in texts:
                if "using the app" in t or "About" in t or "year" in t or "month" in t or "day" in t:
                    duration = t.strip()
                    break

        # 日期
        date_str = ""
        time_el = container.find("time")
        if time_el:
            date_str = time_el.get("datetime", time_el.get_text(strip=True))

        # 開發者是否有回覆（檢查回覆容器裡是否有實際文字）
        has_reply = False
        reply_el = container.find(attrs={"data-merchant-review-reply": True})
        if reply_el:
            reply_p = reply_el.find("p")
            if reply_p and reply_p.get_text(strip=True):
                has_reply = True

        reviews.append({
            "slug":           slug,
            "review_id":      review_id,
            "author":         author,
            "rating":         rating,
            "body":           body,
            "date":           date_str,
            "duration_of_use": duration,
            "has_reply":      has_reply,
        })

    return reviews


def scrape_reviews_by_stars(
    slug: str,
    max_pages_per_star: int = 5,
    delay: float = 2.0,
) -> list[dict]:
    """
    分別爬取 1★ 和 5★ 評論（用於正負向關鍵字分析）。

    Args:
        slug:                App slug
        max_pages_per_star:  每個星等最多爬幾頁
        delay:               每頁延遲

    Returns:
        合併後的評論 list
    """
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/120.0.0.0 Safari/537.36",
    })
    results = []
    for star in [5, 4, 3, 2, 1]:
        reviews = scrape_reviews(
            slug, max_pages=max_pages_per_star,
            delay=delay, session=session, star_filter=star
        )
        results.extend(reviews)
        logger.info(f"[{slug}] ★{star}: {len(reviews)} 則")
        time.sleep(delay)

    session.close()
    return results
