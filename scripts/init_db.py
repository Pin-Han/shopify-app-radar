"""
init_db.py — 初始化 SQLite 資料庫
執行方式：python scripts/init_db.py
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "shopify_apps.db")


def init_db(db_path: str = DB_PATH):
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    c = conn.cursor()

    c.executescript("""
        -- App 基本資料表
        CREATE TABLE IF NOT EXISTS apps (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            slug            TEXT    UNIQUE NOT NULL,   -- URL slug，如 "plug-in-seo"
            url             TEXT    NOT NULL,
            name            TEXT,
            developer       TEXT,
            tagline         TEXT,                      -- 簡短描述（title tag 內）
            description     TEXT,                      -- 完整描述
            rating          REAL,
            review_count    INTEGER,
            built_for_shopify INTEGER DEFAULT 0,       -- 0 or 1
            scraped_at      TEXT                       -- ISO8601 timestamp
        );

        -- 定價方案表（一個 App 可有多個方案）
        CREATE TABLE IF NOT EXISTS pricing_plans (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            app_id          INTEGER NOT NULL REFERENCES apps(id),
            plan_name       TEXT,
            price_text      TEXT,                      -- 原始文字，如 "$9.99/month"
            price_monthly   REAL,                      -- 數字，0 表示免費
            is_free         INTEGER DEFAULT 0,         -- 0 or 1
            has_free_trial  INTEGER DEFAULT 0          -- 0 or 1
        );

        -- 評論表（用於關鍵字分析）
        CREATE TABLE IF NOT EXISTS reviews (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            app_id          INTEGER NOT NULL REFERENCES apps(id),
            rating          INTEGER,
            content         TEXT,
            author          TEXT,
            reviewed_at     TEXT,
            scraped_at      TEXT
        );

        -- 快照表（用於趨勢分析）
        CREATE TABLE IF NOT EXISTS snapshots (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            app_id          INTEGER NOT NULL REFERENCES apps(id),
            rating          REAL,
            review_count    INTEGER,
            snapshot_date   TEXT NOT NULL              -- YYYY-MM-DD
        );

        -- 索引：加速常用查詢
        CREATE INDEX IF NOT EXISTS idx_apps_rating       ON apps(rating DESC);
        CREATE INDEX IF NOT EXISTS idx_apps_review_count ON apps(review_count DESC);
        CREATE INDEX IF NOT EXISTS idx_snapshots_date    ON snapshots(snapshot_date);
        CREATE INDEX IF NOT EXISTS idx_snapshots_app     ON snapshots(app_id, snapshot_date);
    """)

    conn.commit()
    conn.close()
    print(f"資料庫初始化完成：{os.path.abspath(db_path)}")


if __name__ == "__main__":
    init_db()
