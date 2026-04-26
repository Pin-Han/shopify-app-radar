"""
competitor.py — 競品分析函式

所有函式輸入 pandas DataFrame（從 DB 查詢），輸出 DataFrame 或 dict。
"""

import sqlite3
import pandas as pd
from typing import Optional


def load_apps(db_path: str, min_reviews: int = 0) -> pd.DataFrame:
    """從 DB 載入 App 資料與定價摘要。"""
    conn = sqlite3.connect(db_path)

    apps_df = pd.read_sql_query("""
        SELECT
            a.id, a.slug, a.name, a.developer, a.tagline,
            a.rating, a.review_count, a.built_for_shopify, a.scraped_at,
            -- 定價摘要
            MIN(p.price_monthly) AS min_price,
            MAX(p.price_monthly) AS max_price,
            SUM(CASE WHEN p.is_free = 1 THEN 1 ELSE 0 END) AS free_plan_count,
            SUM(CASE WHEN p.has_free_trial = 1 THEN 1 ELSE 0 END) AS trial_plan_count,
            COUNT(p.id) AS plan_count,
            -- 定價策略分類
            CASE
                WHEN MIN(p.price_monthly) = 0 AND MAX(p.price_monthly) > 0 THEN 'freemium'
                WHEN MAX(p.price_monthly) = 0 OR MAX(p.price_monthly) IS NULL THEN 'free'
                WHEN SUM(CASE WHEN p.has_free_trial = 1 THEN 1 ELSE 0 END) > 0 THEN 'trial'
                ELSE 'paid'
            END AS pricing_type
        FROM apps a
        LEFT JOIN pricing_plans p ON p.app_id = a.id
        WHERE a.review_count >= ?
        GROUP BY a.id
        ORDER BY a.review_count DESC
    """, conn, params=(min_reviews,))

    conn.close()
    return apps_df


def rank_by_reviews(df: pd.DataFrame, top_n: int = 20) -> pd.DataFrame:
    """依評論數排序，回傳前 N 名。"""
    cols = ["name", "developer", "rating", "review_count",
            "built_for_shopify", "pricing_type", "min_price", "max_price"]
    available = [c for c in cols if c in df.columns]
    return df.nlargest(top_n, "review_count")[available].reset_index(drop=True)


def rating_distribution(df: pd.DataFrame) -> pd.DataFrame:
    """評分分佈（0.5 區間）。"""
    bins = [0, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5.01]
    labels = ["0-1", "1-1.5", "1.5-2", "2-2.5", "2.5-3", "3-3.5", "3.5-4", "4-4.5", "4.5-5"]
    df = df.copy()
    df["rating_bucket"] = pd.cut(df["rating"], bins=bins, labels=labels, right=False)
    return df.groupby("rating_bucket", observed=True).size().reset_index(name="count")


def built_for_shopify_stats(df: pd.DataFrame) -> dict:
    """Built for Shopify 統計。"""
    total = len(df)
    bfs = df["built_for_shopify"].sum()
    bfs_avg_rating = df[df["built_for_shopify"] == 1]["rating"].mean()
    non_bfs_avg_rating = df[df["built_for_shopify"] == 0]["rating"].mean()
    return {
        "total": total,
        "built_for_shopify_count": int(bfs),
        "built_for_shopify_pct": round(bfs / total * 100, 1) if total else 0,
        "bfs_avg_rating": round(bfs_avg_rating, 2) if pd.notna(bfs_avg_rating) else None,
        "non_bfs_avg_rating": round(non_bfs_avg_rating, 2) if pd.notna(non_bfs_avg_rating) else None,
    }


def new_apps_radar(
    db_path: str,
    days: int = 90,
    min_reviews: int = 50,
) -> pd.DataFrame:
    """
    找出近期評論成長快速的 App（需有快照歷史資料）。
    """
    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query("""
        SELECT
            a.name, a.slug, a.rating, a.review_count,
            s_old.review_count AS old_review_count,
            s_old.snapshot_date AS oldest_snapshot,
            s_new.snapshot_date AS latest_snapshot,
            ROUND(
                CAST(a.review_count - s_old.review_count AS REAL)
                / MAX(1, julianday(s_new.snapshot_date) - julianday(s_old.snapshot_date)),
                1
            ) AS reviews_per_day
        FROM apps a
        JOIN snapshots s_old ON s_old.app_id = a.id
        JOIN snapshots s_new ON s_new.app_id = a.id
        WHERE s_old.snapshot_date = (
            SELECT MIN(snapshot_date) FROM snapshots WHERE app_id = a.id
        )
        AND s_new.snapshot_date = (
            SELECT MAX(snapshot_date) FROM snapshots WHERE app_id = a.id
        )
        AND s_old.snapshot_date != s_new.snapshot_date
        AND a.review_count >= ?
        ORDER BY reviews_per_day DESC
    """, conn, params=(min_reviews,))
    conn.close()
    return df


def summary_stats(df: pd.DataFrame) -> dict:
    """分類整體統計摘要。"""
    return {
        "total_apps": len(df),
        "avg_rating": round(df["rating"].mean(), 2),
        "median_rating": round(df["rating"].median(), 2),
        "avg_reviews": round(df["review_count"].mean()),
        "median_reviews": round(df["review_count"].median()),
        "built_for_shopify_count": int(df["built_for_shopify"].sum()),
    }
