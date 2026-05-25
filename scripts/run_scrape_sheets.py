"""
run_scrape_sheets.py — 爬取 SEO App 資料並寫入 Google Sheets

流程：
  1. 從 sitemap 搜尋所有 SEO App slug
  2. 爬取每個 App 基本資料（含 launched_date）
  3. 依 review_count 排序取 Top N（標記 app_type=top）
  4. 依 launched_date 篩選近半年上架者取前 N（標記 app_type=new）
  5. 對目標 App 爬取評論
  6. 批次寫入 Google Sheets

使用方式：
  # 完整執行（發現 + 篩選 + 爬評論 + 寫 Sheets）
  python scripts/run_scrape_sheets.py --snapshot --max-review-pages 10

  # 只更新評論（跳過發現，直接爬 watchlist 評論）
  python scripts/run_scrape_sheets.py --reviews-only --max-review-pages 5

  # 測試：限制發現階段只爬前 N 筆 App
  python scripts/run_scrape_sheets.py --limit 10

  # 自訂 Top / New 數量
  python scripts/run_scrape_sheets.py --top-n 10 --new-n 10
"""

import argparse
import os
import re
import sys
from datetime import datetime, date, timezone

import requests
from dotenv import load_dotenv
from tqdm import tqdm

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scraper.app_list_scraper import fetch_app_slugs
from scraper.app_detail_scraper import scrape_app
from scraper.review_scraper import scrape_reviews
from config.categories import get_by_slug
from config.watchlist import get_slugs as watchlist_slugs
from sheets.client import get_spreadsheet
from sheets.writer import write_apps, write_pricing, write_plan_features, write_reviews, write_snapshots

load_dotenv()

# ── 日期解析 ─────────────────────────────────────────────────

MONTH_MAP = {
    "january": 1, "february": 2, "march": 3, "april": 4,
    "may": 5, "june": 6, "july": 7, "august": 8,
    "september": 9, "october": 10, "november": 11, "december": 12,
}


def parse_launched_date(date_str: str | None) -> date | None:
    """解析 'June 2, 2011' 格式的日期。"""
    if not date_str:
        return None
    try:
        parts = date_str.replace(",", "").split()
        if len(parts) != 3:
            return None
        month = MONTH_MAP.get(parts[0].lower())
        if not month:
            return None
        return date(int(parts[2]), month, int(parts[1]))
    except (ValueError, IndexError):
        return None


def is_recent(date_str: str | None, months: int = 6) -> bool:
    """判斷是否在近 N 個月內上架。"""
    d = parse_launched_date(date_str)
    if not d:
        return False
    cutoff = date.today().replace(
        year=date.today().year if date.today().month > months
        else date.today().year - 1,
        month=(date.today().month - months) % 12 or 12,
    )
    return d >= cutoff


# ── 發現 + 篩選 ──────────────────────────────────────────────

def discover_and_filter(
    category_slug: str = "seo",
    limit: int = 0,
    top_n: int = 10,
    new_n: int = 10,
) -> list[dict]:
    """
    發現 SEO App 並篩選為 Top Players + New Entrants。

    回傳 list[dict]，每個 dict 包含 scrape_app() 的所有欄位 + app_type。
    """
    cat = get_by_slug(category_slug)
    if not cat:
        print(f"找不到分類 '{category_slug}'")
        return []

    keywords = cat["keywords"]
    print(f"\n── 發現階段：搜尋 {category_slug} App（關鍵字：{keywords}）──")
    slugs = fetch_app_slugs(keywords=keywords, verbose=True)

    if limit:
        slugs = slugs[:limit]
        print(f"  測試模式：限制前 {limit} 筆")

    # 爬取所有 App 基本資料
    print(f"\n── 爬取 {len(slugs)} 個 App 詳細資料 ──")
    session = requests.Session()
    all_apps = []

    for slug in tqdm(slugs, desc="爬取 App", unit="app"):
        app = scrape_app(slug, session=session)
        if app:
            all_apps.append(app)

    print(f"  成功爬取 {len(all_apps)} / {len(slugs)} 個")

    # 篩選 Top Players（依 review_count 排序）
    sorted_by_reviews = sorted(all_apps, key=lambda a: a.get("review_count") or 0, reverse=True)
    top_apps = sorted_by_reviews[:top_n]
    for app in top_apps:
        app["app_type"] = "top"
    top_slugs = {a["slug"] for a in top_apps}
    print(f"\n  Top Players（review 最多）：{len(top_apps)} 個")
    for a in top_apps:
        print(f"    {a['name']} — {a.get('review_count', 0)} reviews, launched {a.get('launched_date', '?')}")

    # 篩選 New Entrants（近半年上架，排除已在 Top 中的）
    new_apps = [
        a for a in all_apps
        if a["slug"] not in top_slugs and is_recent(a.get("launched_date"), months=6)
    ]
    # 依 review_count 排序（在新 App 中找較受歡迎的）
    new_apps = sorted(new_apps, key=lambda a: a.get("review_count") or 0, reverse=True)[:new_n]
    for app in new_apps:
        app["app_type"] = "new"
    print(f"\n  New Entrants（近半年上架）：{len(new_apps)} 個")
    for a in new_apps:
        print(f"    {a['name']} — {a.get('review_count', 0)} reviews, launched {a.get('launched_date', '?')}")

    target_apps = top_apps + new_apps
    print(f"\n  合計目標：{len(target_apps)} 個 App")
    return target_apps


# ── 評論爬取 ──────────────────────────────────────────────────

def fetch_reviews_for_apps(
    apps: list[dict],
    max_pages: int = 10,
) -> list[dict]:
    """
    對目標 App 分星等爬取評論。

    策略：按 5★/4★/3★/2★/1★ 分別爬取，確保低分評論不被稀釋。
      5★ → 3 頁（30 則）
      4★ → 2 頁（20 則）
      3★ → 2 頁（20 則）
      2★ → 3 頁（30 則）
      1★ → 3 頁（30 則）
    合計：最多 130 則/App
    """
    STAR_PAGES = {5: 3, 4: 2, 3: 2, 2: 3, 1: 3}
    total_pages = sum(STAR_PAGES.values())
    print(f"\n── 評論爬取（分星等）：{len(apps)} 個 App，每個最多 {total_pages} 頁 ──")
    all_reviews = []

    for app in apps:
        slug = app["slug"]
        name = app.get("name", slug)
        print(f"\n  爬取 [{name}] 評論...")
        app_reviews = []

        for star, pages in STAR_PAGES.items():
            reviews = scrape_reviews(slug, max_pages=pages, delay=1.5, star_filter=star)
            app_reviews.extend(reviews)

        # 依 review_id 去重（不同星等頁面可能重疊）
        seen_ids = set()
        unique_reviews = []
        for r in app_reviews:
            rid = r.get("review_id")
            if rid and rid not in seen_ids:
                seen_ids.add(rid)
                r["app_slug"] = slug
                r["app_name"] = name
                r["reviewed_at"] = r.pop("date", "")
                r["scraped_at"] = datetime.now(timezone.utc).isoformat()
                unique_reviews.append(r)

        all_reviews.extend(unique_reviews)
        print(f"  ✅ [{name}] 爬到 {len(unique_reviews)} 則")

    print(f"\n  合計評論：{len(all_reviews)} 則")
    return all_reviews


# ── 組裝 Sheets 資料 ──────────────────────────────────────────

def build_pricing_rows(apps: list[dict]) -> list[dict]:
    """將 apps 的 pricing_plans 展開為平面 rows。"""
    rows = []
    for app in apps:
        for plan in app.get("pricing_plans", []):
            rows.append({
                "app_slug": app["slug"],
                "app_name": app.get("name", ""),
                "plan_name": plan.get("plan_name", ""),
                "price_text": plan.get("price_text", ""),
                "price_monthly": plan.get("price_monthly", 0),
                "is_free": plan.get("is_free", False),
                "has_free_trial": plan.get("has_free_trial", False),
            })
    return rows


def build_plan_feature_rows(apps: list[dict]) -> list[dict]:
    """將 apps 的 pricing_plans.features 展開為平面 rows（一列一個功能條目）。"""
    rows = []
    for app in apps:
        scraped_at = app.get("scraped_at", "")
        for plan in app.get("pricing_plans", []):
            plan_name = plan.get("plan_name", "")
            is_free = plan.get("is_free", False)
            for feature_text in plan.get("features", []):
                # 嘗試從括號中提取數量限制
                feature_limit = ""
                # 格式如 "Broken Links Check (100 pages)" 或 "50 AI Generations"
                m = re.match(r"^(\d+[\d,]*)\s+(.+)$", feature_text)
                if m:
                    feature_limit = m.group(1)
                    feature_text = m.group(2)
                else:
                    m2 = re.search(r"\(([^)]+)\)", feature_text)
                    if m2:
                        feature_limit = m2.group(1)
                        feature_text = re.sub(r"\s*\([^)]+\)\s*", " ", feature_text).strip()

                rows.append({
                    "app_slug": app["slug"],
                    "app_name": app.get("name", ""),
                    "plan_name": plan_name,
                    "is_free": is_free,
                    "feature_text": feature_text,
                    "feature_limit": feature_limit,
                    "scraped_at": scraped_at,
                })
    return rows


def build_snapshot_rows(apps: list[dict]) -> list[dict]:
    """建立今日快照 rows。"""
    today = date.today().isoformat()
    return [
        {
            "app_slug": app["slug"],
            "app_name": app.get("name", ""),
            "rating": app.get("rating", 0),
            "review_count": app.get("review_count", 0),
            "snapshot_date": today,
        }
        for app in apps
    ]


# ── 主流程 ────────────────────────────────────────────────────

def run(
    category_slug: str = "seo",
    limit: int = 0,
    top_n: int = 10,
    new_n: int = 10,
    take_snapshot: bool = False,
    reviews_only: bool = False,
    max_review_pages: int = 10,
):
    print("=" * 60)
    print("  Shopify SEO App Radar — Google Sheets Pipeline")
    print("=" * 60)

    spreadsheet = get_spreadsheet()
    print(f"已連線 Google Sheets: {spreadsheet.title}")

    if reviews_only:
        # 只爬評論模式：使用 watchlist 中的 slug
        slugs = watchlist_slugs(category_slug)
        if not slugs:
            print(f"watchlist 中找不到 '{category_slug}' 的 App")
            return

        # 爬取基本資料以取得 name
        print(f"\n── 爬取 watchlist App 基本資料 ──")
        session = requests.Session()
        apps = []
        for slug in slugs:
            app = scrape_app(slug, session=session)
            if app:
                app["app_type"] = "top"
                apps.append(app)

        reviews = fetch_reviews_for_apps(apps, max_pages=max_review_pages)
        print(f"\n── 寫入 Google Sheets ──")
        write_reviews(spreadsheet, reviews)
        return

    # 完整流程
    target_apps = discover_and_filter(
        category_slug=category_slug,
        limit=limit,
        top_n=top_n,
        new_n=new_n,
    )

    if not target_apps:
        print("沒有找到目標 App，結束。")
        return

    # 爬取評論
    reviews = fetch_reviews_for_apps(target_apps, max_pages=max_review_pages)

    # 組裝 Sheets 資料
    pricing_rows = build_pricing_rows(target_apps)
    plan_feature_rows = build_plan_feature_rows(target_apps)
    snapshot_rows = build_snapshot_rows(target_apps) if take_snapshot else []

    # 寫入 Google Sheets
    print(f"\n── 寫入 Google Sheets ──")
    write_apps(spreadsheet, target_apps)
    write_pricing(spreadsheet, pricing_rows)
    write_plan_features(spreadsheet, plan_feature_rows)
    write_reviews(spreadsheet, reviews)
    if snapshot_rows:
        write_snapshots(spreadsheet, snapshot_rows)

    print(f"\n{'=' * 60}")
    print(f"  完成！共 {len(target_apps)} 個 App、{len(reviews)} 則評論、{len(plan_feature_rows)} 筆功能條目")
    print(f"{'=' * 60}")


# ── CLI ───────────────────────────────────────────────────────

def parse_args():
    parser = argparse.ArgumentParser(
        description="Shopify SEO App Radar — 爬取並寫入 Google Sheets"
    )
    parser.add_argument(
        "--category", type=str, default="seo",
        help="分類 slug（預設：seo）",
    )
    parser.add_argument(
        "--limit", type=int, default=0,
        help="發現階段最多爬幾筆（0=不限，測試用）",
    )
    parser.add_argument(
        "--top-n", type=int, default=10,
        help="Top Players 取前 N 個（預設 10）",
    )
    parser.add_argument(
        "--new-n", type=int, default=10,
        help="New Entrants 取前 N 個（預設 10）",
    )
    parser.add_argument(
        "--snapshot", action="store_true",
        help="同時建立趨勢快照",
    )
    parser.add_argument(
        "--reviews-only", action="store_true",
        help="只爬評論（使用 watchlist，不重新發現 App）",
    )
    parser.add_argument(
        "--max-review-pages", type=int, default=10,
        help="每個 App 最多爬幾頁評論（預設 10，每頁 10 則）",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run(
        category_slug=args.category,
        limit=args.limit,
        top_n=args.top_n,
        new_n=args.new_n,
        take_snapshot=args.snapshot,
        reviews_only=args.reviews_only,
        max_review_pages=args.max_review_pages,
    )
