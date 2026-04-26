"""
run_scrape.py — 整合爬取流程的 CLI 入口

使用方式：
  # 爬取單一分類（使用 config 定義的分類）
  python scripts/run_scrape.py --category seo
  python scripts/run_scrape.py --category reviews

  # 爬取全部已設定分類
  python scripts/run_scrape.py --all-categories

  # 限制筆數（測試用）
  python scripts/run_scrape.py --category seo --limit 20

  # 同時建立快照
  python scripts/run_scrape.py --category seo --snapshot

  # 對 watchlist 中的 App 爬取完整評論（深度分析用）
  python scripts/run_scrape.py --deep-reviews --category seo
  python scripts/run_scrape.py --deep-reviews --all-categories
  python scripts/run_scrape.py --deep-reviews --category seo --max-review-pages 10

  # 自訂關鍵字（不走 config，適合臨時探索）
  python scripts/run_scrape.py --keywords loyalty reward points
"""

import argparse
import os
import sqlite3
import sys
from datetime import date, datetime

import requests
from tqdm import tqdm

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scraper.app_list_scraper import fetch_app_slugs
from scraper.app_detail_scraper import scrape_app
from scraper.review_scraper import scrape_reviews
from scripts.init_db import init_db, DB_PATH
from config.categories import CATEGORIES, get_by_slug
from config.watchlist import get_slugs as watchlist_slugs, all_watched_slugs


# ── 資料庫操作 ────────────────────────────────────────────────

def upsert_app(conn: sqlite3.Connection, app: dict) -> int:
    c = conn.cursor()
    c.execute("""
        INSERT INTO apps (slug, url, name, developer, tagline, description,
                          rating, review_count, built_for_shopify, scraped_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(slug) DO UPDATE SET
            name              = excluded.name,
            developer         = excluded.developer,
            tagline           = excluded.tagline,
            description       = excluded.description,
            rating            = excluded.rating,
            review_count      = excluded.review_count,
            built_for_shopify = excluded.built_for_shopify,
            scraped_at        = excluded.scraped_at
    """, (
        app["slug"], app["url"], app["name"], app["developer"],
        app["tagline"], app["description"], app["rating"], app["review_count"],
        1 if app["built_for_shopify"] else 0, app["scraped_at"],
    ))
    conn.commit()
    c.execute("SELECT id FROM apps WHERE slug = ?", (app["slug"],))
    return c.fetchone()[0]


def tag_category(conn: sqlite3.Connection, app_id: int, category_slug: str):
    conn.execute("""
        INSERT OR IGNORE INTO app_categories (app_id, category_slug)
        VALUES (?, ?)
    """, (app_id, category_slug))
    conn.commit()


def upsert_pricing(conn: sqlite3.Connection, app_id: int, plans: list[dict]):
    c = conn.cursor()
    c.execute("DELETE FROM pricing_plans WHERE app_id = ?", (app_id,))
    for plan in plans:
        c.execute("""
            INSERT INTO pricing_plans
                (app_id, plan_name, price_text, price_monthly, is_free, has_free_trial)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            app_id, plan["plan_name"], plan["price_text"],
            plan["price_monthly"],
            1 if plan["is_free"] else 0,
            1 if plan["has_free_trial"] else 0,
        ))
    conn.commit()


def insert_snapshot(conn: sqlite3.Connection, app_id: int, app: dict):
    today = date.today().isoformat()
    c = conn.cursor()
    existing = c.execute(
        "SELECT id FROM snapshots WHERE app_id = ? AND snapshot_date = ?",
        (app_id, today)
    ).fetchone()
    if not existing:
        c.execute("""
            INSERT INTO snapshots (app_id, rating, review_count, snapshot_date)
            VALUES (?, ?, ?, ?)
        """, (app_id, app["rating"], app["review_count"], today))
        conn.commit()


def upsert_reviews(conn: sqlite3.Connection, app_id: int, reviews: list[dict]):
    """將評論寫入資料庫，已存在的評論不重複寫入（UNIQUE(app_id, review_id)）"""
    c = conn.cursor()
    now = datetime.now().isoformat()
    inserted = 0
    for r in reviews:
        try:
            c.execute("""
                INSERT OR IGNORE INTO reviews
                    (app_id, review_id, rating, body, author, duration_of_use, reviewed_at, scraped_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                app_id, r.get("review_id"), r.get("rating"), r.get("body", ""),
                r.get("author", ""), r.get("duration_of_use", ""),
                r.get("date", ""), now,
            ))
            if c.rowcount > 0:
                inserted += 1
        except sqlite3.Error as e:
            pass  # UNIQUE constraint 重複時靜默跳過
    conn.commit()
    return inserted


def get_or_create_app_id(conn: sqlite3.Connection, slug: str) -> int | None:
    """取得 app_id，若不存在則先爬取基本資料"""
    c = conn.cursor()
    row = c.execute("SELECT id FROM apps WHERE slug = ?", (slug,)).fetchone()
    if row:
        return row[0]
    # 先爬基本資料
    app = scrape_app(slug)
    if app:
        app_id = upsert_app(conn, app)
        upsert_pricing(conn, app_id, app.get("pricing_plans", []))
        return app_id
    return None


# ── 爬取單一分類 ──────────────────────────────────────────────

def scrape_category(
    category_slug: str,
    keywords: list[str],
    conn: sqlite3.Connection,
    limit: int = 0,
    take_snapshot: bool = False,
):
    print(f"\n── 分類：{category_slug}（關鍵字：{keywords}）──")
    slugs = fetch_app_slugs(keywords=keywords, verbose=True)

    if limit:
        slugs = slugs[:limit]
        print(f"已限制為前 {limit} 筆")

    if not slugs:
        print("找不到符合條件的 App")
        return 0, 0

    session = requests.Session()
    success, failed = 0, 0

    for slug in tqdm(slugs, desc=f"爬取 {category_slug}", unit="app"):
        app = scrape_app(slug, session=session)
        if app:
            app_id = upsert_app(conn, app)
            tag_category(conn, app_id, category_slug)
            upsert_pricing(conn, app_id, app.get("pricing_plans", []))
            if take_snapshot:
                insert_snapshot(conn, app_id, app)
            success += 1
        else:
            failed += 1

    print(f"  完成：成功 {success} / 失敗 {failed}")
    return success, failed


# ── 深度評論爬取 ──────────────────────────────────────────────

def scrape_deep_reviews(
    category_slug: str | None,
    all_cats: bool,
    conn: sqlite3.Connection,
    max_pages: int = 20,
):
    """對 watchlist 中的 App 進行完整評論爬取"""
    if all_cats:
        slugs = all_watched_slugs()
    elif category_slug:
        slugs = watchlist_slugs(category_slug)
    else:
        print("請指定 --category 或 --all-categories")
        return

    if not slugs:
        print(f"watchlist 中找不到 '{category_slug}' 的 App，請確認 config/watchlist.py")
        return

    print(f"\n── 深度評論爬取：{len(slugs)} 個 App，每個最多 {max_pages} 頁 ──")

    for slug in slugs:
        print(f"\n  爬取 [{slug}] 評論...")
        app_id = get_or_create_app_id(conn, slug)
        if not app_id:
            print(f"  ❌ 無法取得 app_id for {slug}")
            continue

        if category_slug:
            tag_category(conn, app_id, category_slug)

        reviews = scrape_reviews(slug, max_pages=max_pages, delay=1.5)
        inserted = upsert_reviews(conn, app_id, reviews)
        print(f"  ✅ [{slug}] 爬到 {len(reviews)} 則，新增 {inserted} 則")


# ── 主流程 ────────────────────────────────────────────────────

def run(
    category_slug: str | None = None,
    custom_keywords: list[str] | None = None,
    all_categories: bool = False,
    limit: int = 0,
    take_snapshot: bool = False,
    deep_reviews: bool = False,
    max_review_pages: int = 20,
):
    init_db(DB_PATH)
    conn = sqlite3.connect(DB_PATH)

    if deep_reviews:
        scrape_deep_reviews(
            category_slug=category_slug,
            all_cats=all_categories,
            conn=conn,
            max_pages=max_review_pages,
        )
        conn.close()
        return

    if all_categories:
        targets = [(c["slug"], c["keywords"]) for c in CATEGORIES]
    elif category_slug:
        cat = get_by_slug(category_slug)
        if not cat:
            print(f"找不到分類 '{category_slug}'，可用分類：{[c['slug'] for c in CATEGORIES]}")
            return
        targets = [(cat["slug"], cat["keywords"])]
    elif custom_keywords:
        targets = [("custom", custom_keywords)]
    else:
        print("請指定 --category、--all-categories 或 --keywords")
        return

    total_success, total_failed = 0, 0
    for slug, keywords in targets:
        s, f = scrape_category(slug, keywords, conn, limit=limit, take_snapshot=take_snapshot)
        total_success += s
        total_failed  += f

    print(f"\n── 全部完成：成功 {total_success} / 失敗 {total_failed} ──")
    conn.close()


# ── CLI ───────────────────────────────────────────────────────

def parse_args():
    parser = argparse.ArgumentParser(description="Shopify App Radar — 爬取工具")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--category", type=str, help=f"分類 slug，可用：{[c['slug'] for c in CATEGORIES]}")
    group.add_argument("--all-categories", action="store_true", help="爬取所有設定分類")
    group.add_argument("--keywords", nargs="+", help="自訂關鍵字（臨時用）")
    parser.add_argument("--limit", type=int, default=0, help="最多爬幾筆（0=不限，測試用）")
    parser.add_argument("--snapshot", action="store_true", help="同時建立趨勢快照")
    parser.add_argument("--deep-reviews", action="store_true",
                        help="對 watchlist 中的 App 爬取完整評論（需搭配 --category 或 --all-categories）")
    parser.add_argument("--max-review-pages", type=int, default=20,
                        help="深度評論爬取每個 App 最多爬幾頁（預設 20，每頁 10 則）")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run(
        category_slug=args.category,
        custom_keywords=args.keywords,
        all_categories=args.all_categories,
        limit=args.limit,
        take_snapshot=args.snapshot,
        deep_reviews=args.deep_reviews,
        max_review_pages=args.max_review_pages,
    )
