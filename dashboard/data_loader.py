"""
data_loader.py — 統一資料讀取層（支援多分類）

本地開發：優先從 SQLite 讀取
Streamlit Cloud：自動 fallback 到 CSV
"""

import os
import sqlite3
import pandas as pd

_ROOT   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(_ROOT, "data", "shopify_apps.db")
CSV_DIR = os.path.join(_ROOT, "data", "csv")


def _use_sqlite() -> bool:
    return os.path.exists(DB_PATH)


# ── 公開 API ──────────────────────────────────────────────────

def load_apps(category_slug: str | None = None, min_reviews: int = 0) -> pd.DataFrame:
    """
    載入 App 資料（含定價摘要）。
    category_slug=None 表示載入全部分類。
    """
    if _use_sqlite():
        category_filter = "AND ac.category_slug = ?" if category_slug else ""
        params = [min_reviews]
        if category_slug:
            params.append(category_slug)

        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query(f"""
            SELECT DISTINCT
                a.id, a.slug, a.name, a.developer, a.tagline,
                a.rating, a.review_count, a.built_for_shopify, a.scraped_at,
                GROUP_CONCAT(DISTINCT ac2.category_slug) AS categories,
                MIN(p.price_monthly)  AS min_price,
                MAX(p.price_monthly)  AS max_price,
                COUNT(DISTINCT p.id)  AS plan_count,
                MAX(p.is_free)        AS has_free_plan,
                MAX(p.has_free_trial) AS has_trial,
                CASE
                    WHEN MIN(p.price_monthly) = 0 AND MAX(p.price_monthly) > 0 THEN 'freemium'
                    WHEN MAX(p.price_monthly) = 0 OR MAX(p.price_monthly) IS NULL THEN 'free'
                    WHEN MAX(p.has_free_trial) = 1 THEN 'trial'
                    ELSE 'paid'
                END AS pricing_type
            FROM apps a
            LEFT JOIN app_categories ac  ON ac.app_id  = a.id {category_filter}
            LEFT JOIN app_categories ac2 ON ac2.app_id = a.id
            LEFT JOIN pricing_plans  p   ON p.app_id   = a.id
            WHERE a.review_count >= ?
            GROUP BY a.id
            ORDER BY a.review_count DESC
        """, conn, params=([category_slug, min_reviews] if category_slug else [min_reviews]))
        conn.close()
        return df

    # CSV fallback
    apps_path  = os.path.join(CSV_DIR, "apps.csv")
    plans_path = os.path.join(CSV_DIR, "pricing_plans.csv")
    cats_path  = os.path.join(CSV_DIR, "app_categories.csv")

    if not os.path.exists(apps_path):
        return pd.DataFrame()

    apps = pd.read_csv(apps_path)
    apps = apps[apps["review_count"] >= min_reviews]

    # 分類過濾
    if category_slug and os.path.exists(cats_path):
        cats = pd.read_csv(cats_path)
        valid_ids = cats[cats["category_slug"] == category_slug]["app_id"].unique()
        apps = apps[apps["id"].isin(valid_ids)]

    if os.path.exists(plans_path):
        plans = pd.read_csv(plans_path)
        summary = plans.groupby("app_id").agg(
            min_price=("price_monthly", "min"),
            max_price=("price_monthly", "max"),
            plan_count=("id", "count"),
            has_free_plan=("is_free", "max"),
            has_trial=("has_free_trial", "max"),
        ).reset_index()

        def classify(row):
            if row.get("has_free_plan") and row.get("max_price", 0) > 0:
                return "freemium"
            if row.get("has_free_plan"):
                return "free"
            if row.get("has_trial"):
                return "trial"
            return "paid"

        summary["pricing_type"] = summary.apply(classify, axis=1)
        apps = apps.merge(summary, left_on="id", right_on="app_id", how="left")

    return apps.sort_values("review_count", ascending=False).reset_index(drop=True)


def load_pricing(category_slug: str | None = None) -> pd.DataFrame:
    if _use_sqlite():
        category_filter = "AND ac.category_slug = ?" if category_slug else ""
        params = [category_slug] if category_slug else []

        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query(f"""
            SELECT DISTINCT
                a.name AS app_name, a.slug,
                a.rating, a.review_count,
                p.plan_name, p.price_text,
                p.price_monthly, p.is_free, p.has_free_trial
            FROM pricing_plans p
            JOIN apps a ON a.id = p.app_id
            LEFT JOIN app_categories ac ON ac.app_id = a.id {category_filter}
            ORDER BY a.review_count DESC
        """, conn, params=params)
        conn.close()
        return df

    apps_path  = os.path.join(CSV_DIR, "apps.csv")
    plans_path = os.path.join(CSV_DIR, "pricing_plans.csv")
    cats_path  = os.path.join(CSV_DIR, "app_categories.csv")

    if not os.path.exists(plans_path):
        return pd.DataFrame()

    apps  = pd.read_csv(apps_path)[["id", "name", "slug", "rating", "review_count"]]
    plans = pd.read_csv(plans_path)

    if category_slug and os.path.exists(cats_path):
        cats = pd.read_csv(cats_path)
        valid_ids = cats[cats["category_slug"] == category_slug]["app_id"].unique()
        apps = apps[apps["id"].isin(valid_ids)]

    df = plans.merge(apps, left_on="app_id", right_on="id", how="inner")
    return df.rename(columns={"name": "app_name"}).sort_values("review_count", ascending=False)


def load_snapshots(category_slug: str | None = None) -> pd.DataFrame:
    if _use_sqlite():
        category_filter = "AND ac.category_slug = ?" if category_slug else ""
        params = [category_slug] if category_slug else []

        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query(f"""
            SELECT DISTINCT a.name, a.slug, s.rating, s.review_count, s.snapshot_date
            FROM snapshots s
            JOIN apps a ON a.id = s.app_id
            LEFT JOIN app_categories ac ON ac.app_id = a.id {category_filter}
            ORDER BY s.snapshot_date
        """, conn, params=params)
        conn.close()
        return df

    snap_path = os.path.join(CSV_DIR, "snapshots.csv")
    apps_path = os.path.join(CSV_DIR, "apps.csv")
    cats_path = os.path.join(CSV_DIR, "app_categories.csv")

    if not os.path.exists(snap_path):
        return pd.DataFrame()

    snaps = pd.read_csv(snap_path)
    apps  = pd.read_csv(apps_path)[["id", "name", "slug"]]

    if category_slug and os.path.exists(cats_path):
        cats = pd.read_csv(cats_path)
        valid_ids = cats[cats["category_slug"] == category_slug]["app_id"].unique()
        apps = apps[apps["id"].isin(valid_ids)]

    return snaps.merge(apps, left_on="app_id", right_on="id", how="inner").sort_values("snapshot_date")


def load_category_counts() -> pd.DataFrame:
    """各分類的 App 數量，用於首頁總覽卡片。"""
    if _use_sqlite():
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query("""
            SELECT category_slug, COUNT(DISTINCT app_id) AS app_count
            FROM app_categories
            GROUP BY category_slug
        """, conn)
        conn.close()
        return df

    cats_path = os.path.join(CSV_DIR, "app_categories.csv")
    if not os.path.exists(cats_path):
        return pd.DataFrame()
    cats = pd.read_csv(cats_path)
    return cats.groupby("category_slug")["app_id"].nunique().reset_index(name="app_count")


def last_updated() -> str:
    txt_path = os.path.join(CSV_DIR, "last_updated.txt")
    if os.path.exists(txt_path):
        with open(txt_path) as f:
            return f.read().strip()
    if _use_sqlite() and os.path.exists(DB_PATH):
        conn = sqlite3.connect(DB_PATH)
        row = conn.execute("SELECT MAX(scraped_at) FROM apps").fetchone()
        conn.close()
        return (row[0] or "")[:10]
    return "未知"


def load_reviews(app_slug: str) -> pd.DataFrame:
    """載入指定 App 的所有評論。"""
    if _use_sqlite():
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query("""
            SELECT r.review_id, r.rating, r.body, r.author,
                   r.duration_of_use, r.reviewed_at, r.scraped_at
            FROM reviews r
            JOIN apps a ON a.id = r.app_id
            WHERE a.slug = ?
            ORDER BY r.reviewed_at DESC
        """, conn, params=[app_slug])
        conn.close()
        return df

    # CSV fallback（需要先 export_csv.py 支援 reviews 表）
    reviews_path = os.path.join(CSV_DIR, "reviews.csv")
    apps_path    = os.path.join(CSV_DIR, "apps.csv")
    if not os.path.exists(reviews_path) or not os.path.exists(apps_path):
        return pd.DataFrame()

    reviews = pd.read_csv(reviews_path)
    apps    = pd.read_csv(apps_path)[["id", "slug"]]
    merged  = reviews.merge(apps, left_on="app_id", right_on="id", how="inner")
    return merged[merged["slug"] == app_slug].drop(columns=["id", "app_id", "slug"]).reset_index(drop=True)


def load_app_detail(app_slug: str) -> dict | None:
    """載入單一 App 的完整資料（基本資訊 + 定價方案）。"""
    if _use_sqlite():
        conn = sqlite3.connect(DB_PATH)
        row = conn.execute("""
            SELECT id, slug, name, developer, tagline, description,
                   rating, review_count, built_for_shopify, scraped_at
            FROM apps WHERE slug = ?
        """, (app_slug,)).fetchone()
        if not row:
            conn.close()
            return None
        cols = ["id", "slug", "name", "developer", "tagline", "description",
                "rating", "review_count", "built_for_shopify", "scraped_at"]
        app = dict(zip(cols, row))

        # 定價方案
        plans = pd.read_sql_query("""
            SELECT plan_name, price_text, price_monthly, is_free, has_free_trial
            FROM pricing_plans WHERE app_id = ?
            ORDER BY price_monthly ASC
        """, conn, params=[app["id"]])
        app["pricing_plans"] = plans

        # 評論統計
        review_stats = conn.execute("""
            SELECT COUNT(*) as total,
                   AVG(rating) as avg_rating,
                   SUM(CASE WHEN rating = 5 THEN 1 ELSE 0 END) as five_star,
                   SUM(CASE WHEN rating = 4 THEN 1 ELSE 0 END) as four_star,
                   SUM(CASE WHEN rating = 3 THEN 1 ELSE 0 END) as three_star,
                   SUM(CASE WHEN rating = 2 THEN 1 ELSE 0 END) as two_star,
                   SUM(CASE WHEN rating = 1 THEN 1 ELSE 0 END) as one_star
            FROM reviews WHERE app_id = ?
        """, (app["id"],)).fetchone()
        if review_stats:
            app["review_db_count"]  = review_stats[0]
            app["review_db_avg"]    = round(review_stats[1], 2) if review_stats[1] else None
            app["rating_dist"] = {5: review_stats[2], 4: review_stats[3],
                                  3: review_stats[4], 2: review_stats[5], 1: review_stats[6]}
        conn.close()
        return app
    return None


def data_source() -> str:
    return "SQLite（本地）" if _use_sqlite() else "CSV（Streamlit Cloud）"
