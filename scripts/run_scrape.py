"""
run_scrape.py — 整合爬取流程的 CLI 入口

使用方式：
  # 爬取 SEO 相關 App（預設）
  python scripts/run_scrape.py

  # 指定關鍵字
  python scripts/run_scrape.py --keywords seo schema sitemap

  # 爬取全部 App（警告：~5800 個，需數小時）
  python scripts/run_scrape.py --all

  # 限制筆數（測試用）
  python scripts/run_scrape.py --keywords seo --limit 20

  # 同時建立快照（用於趨勢追蹤）
  python scripts/run_scrape.py --keywords seo --snapshot
"""

import argparse
import json
import os
import sqlite3
import sys
from datetime import datetime, date

import requests
from tqdm import tqdm

# 加入專案根目錄到路徑
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scraper.app_list_scraper import fetch_app_slugs
from scraper.app_detail_scraper import scrape_app
from scripts.init_db import init_db, DB_PATH

SNAPSHOT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "snapshots")


# ── 資料庫操作 ───────────────────────────────────────────────

def upsert_app(conn: sqlite3.Connection, app: dict) -> int:
    """插入或更新 App 基本資料，回傳 app.id。"""
    c = conn.cursor()
    c.execute("""
        INSERT INTO apps (slug, url, name, developer, tagline, description,
                          rating, review_count, built_for_shopify, scraped_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(slug) DO UPDATE SET
            name             = excluded.name,
            developer        = excluded.developer,
            tagline          = excluded.tagline,
            description      = excluded.description,
            rating           = excluded.rating,
            review_count     = excluded.review_count,
            built_for_shopify = excluded.built_for_shopify,
            scraped_at       = excluded.scraped_at
    """, (
        app["slug"], app["url"], app["name"], app["developer"],
        app["tagline"], app["description"], app["rating"], app["review_count"],
        1 if app["built_for_shopify"] else 0, app["scraped_at"],
    ))
    conn.commit()

    c.execute("SELECT id FROM apps WHERE slug = ?", (app["slug"],))
    return c.fetchone()[0]


def upsert_pricing(conn: sqlite3.Connection, app_id: int, plans: list[dict]):
    """刪除舊方案後重新插入（每次爬取後更新）。"""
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
    """插入當日快照（若當天已有則跳過）。"""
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


def save_json_snapshot(slugs: list[str], apps: list[dict], keywords: list[str]):
    """儲存原始 JSON 快照備份。"""
    os.makedirs(SNAPSHOT_DIR, exist_ok=True)
    today = date.today().isoformat()
    keyword_str = "_".join(keywords) if keywords else "all"
    filepath = os.path.join(SNAPSHOT_DIR, f"{today}_{keyword_str}.json")
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(apps, f, ensure_ascii=False, indent=2)
    print(f"JSON 快照已儲存：{filepath}")


# ── 主流程 ───────────────────────────────────────────────────

def run(keywords: list[str], limit: int = 0, take_snapshot: bool = False):
    # 1. 初始化資料庫（若尚未建立）
    init_db(DB_PATH)
    conn = sqlite3.connect(DB_PATH)

    # 2. 取得 App slug 清單
    print("\n── 步驟 1：取得 App 清單 ──")
    slugs = fetch_app_slugs(keywords=keywords or None, verbose=True)

    if limit:
        slugs = slugs[:limit]
        print(f"已限制為前 {limit} 筆")

    if not slugs:
        print("找不到符合條件的 App，請確認關鍵字。")
        return

    # 3. 逐一爬取詳細頁
    print(f"\n── 步驟 2：爬取 {len(slugs)} 個 App 詳細頁 ──")
    print("（每次請求間隔 2 秒，請耐心等候）\n")

    session = requests.Session()
    results = []
    failed = []

    for slug in tqdm(slugs, desc="爬取中", unit="app"):
        app = scrape_app(slug, session=session)
        if app:
            results.append(app)
            app_id = upsert_app(conn, app)
            upsert_pricing(conn, app_id, app.get("pricing_plans", []))
            if take_snapshot:
                insert_snapshot(conn, app_id, app)
        else:
            failed.append(slug)

    # 4. 儲存 JSON 快照
    if take_snapshot and results:
        save_json_snapshot(slugs, results, keywords)

    # 5. 結果摘要
    print(f"\n── 完成 ──")
    print(f"  成功：{len(results)} 筆")
    print(f"  失敗：{len(failed)} 筆")
    if failed:
        print(f"  失敗清單：{failed[:10]}" + (" ..." if len(failed) > 10 else ""))

    conn.close()


# ── CLI 入口 ─────────────────────────────────────────────────

def parse_args():
    parser = argparse.ArgumentParser(description="Shopify App Radar — 爬取工具")
    parser.add_argument(
        "--keywords", nargs="*", default=["seo"],
        help="篩選關鍵字，預設 ['seo']。多個以空格分隔。"
    )
    parser.add_argument(
        "--all", action="store_true",
        help="爬取全部 App（忽略 --keywords）"
    )
    parser.add_argument(
        "--limit", type=int, default=0,
        help="最多爬取幾筆（0 = 不限，測試用）"
    )
    parser.add_argument(
        "--snapshot", action="store_true",
        help="同時建立快照（用於趨勢追蹤）"
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    keywords = None if args.all else args.keywords
    run(keywords=keywords, limit=args.limit, take_snapshot=args.snapshot)
