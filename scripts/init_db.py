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
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            slug              TEXT    UNIQUE NOT NULL,
            url               TEXT    NOT NULL,
            name              TEXT,
            developer         TEXT,
            tagline           TEXT,
            description       TEXT,
            rating            REAL,
            review_count      INTEGER,
            built_for_shopify INTEGER DEFAULT 0,
            scraped_at        TEXT
        );

        -- App 分類關聯表（多對多：一個 App 可屬於多個分類）
        CREATE TABLE IF NOT EXISTS app_categories (
            app_id        INTEGER NOT NULL REFERENCES apps(id),
            category_slug TEXT    NOT NULL,
            PRIMARY KEY (app_id, category_slug)
        );

        -- 定價方案表
        CREATE TABLE IF NOT EXISTS pricing_plans (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            app_id         INTEGER NOT NULL REFERENCES apps(id),
            plan_name      TEXT,
            price_text     TEXT,
            price_monthly  REAL,
            is_free        INTEGER DEFAULT 0,
            has_free_trial INTEGER DEFAULT 0
        );

        -- 評論表
        CREATE TABLE IF NOT EXISTS reviews (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            app_id          INTEGER NOT NULL REFERENCES apps(id),
            review_id       TEXT,           -- Shopify 的評論 ID
            rating          INTEGER,
            body            TEXT,
            author          TEXT,
            duration_of_use TEXT,           -- 使用時長，e.g. "Over 4 years using the app"
            reviewed_at     TEXT,           -- 評論日期
            scraped_at      TEXT,
            UNIQUE(app_id, review_id)
        );

        -- 歷史快照表（用於趨勢分析）
        CREATE TABLE IF NOT EXISTS snapshots (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            app_id        INTEGER NOT NULL REFERENCES apps(id),
            rating        REAL,
            review_count  INTEGER,
            snapshot_date TEXT NOT NULL
        );

        -- 索引
        CREATE INDEX IF NOT EXISTS idx_apps_rating         ON apps(rating DESC);
        CREATE INDEX IF NOT EXISTS idx_apps_review_count   ON apps(review_count DESC);
        CREATE INDEX IF NOT EXISTS idx_app_categories_cat  ON app_categories(category_slug);
        CREATE INDEX IF NOT EXISTS idx_snapshots_date      ON snapshots(snapshot_date);
        CREATE INDEX IF NOT EXISTS idx_snapshots_app       ON snapshots(app_id, snapshot_date);
        CREATE INDEX IF NOT EXISTS idx_reviews_app         ON reviews(app_id);
        CREATE INDEX IF NOT EXISTS idx_reviews_rating      ON reviews(rating);
    """)

    conn.commit()
    conn.close()
    print(f"資料庫初始化完成：{os.path.abspath(db_path)}")


if __name__ == "__main__":
    init_db()
