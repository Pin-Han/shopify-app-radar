"""
pricing.py — 定價策略分析函式
"""

import sqlite3
import pandas as pd


def load_pricing(db_path: str) -> pd.DataFrame:
    """載入所有定價方案（含 App 基本資料）。"""
    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query("""
        SELECT
            a.name AS app_name,
            a.slug,
            a.rating,
            a.review_count,
            p.plan_name,
            p.price_text,
            p.price_monthly,
            p.is_free,
            p.has_free_trial
        FROM pricing_plans p
        JOIN apps a ON a.id = p.app_id
        ORDER BY a.review_count DESC
    """, conn)
    conn.close()
    return df


def pricing_strategy_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """
    依 App 統計定價策略分佈。
    策略分類：
        free      — 只有免費方案
        freemium  — 有免費 + 付費方案
        trial     — 無免費方案但有試用期
        paid      — 純付費，無免費無試用
    """
    app_summary = df.groupby("slug").agg(
        has_free=("is_free", "max"),
        has_paid=("is_free", lambda x: (x == 0).any()),
        has_trial=("has_free_trial", "max"),
    ).reset_index()

    def classify(row):
        if row["has_free"] and row["has_paid"]:
            return "freemium"
        elif row["has_free"] and not row["has_paid"]:
            return "free"
        elif row["has_trial"]:
            return "trial"
        else:
            return "paid"

    app_summary["strategy"] = app_summary.apply(classify, axis=1)
    return app_summary["strategy"].value_counts().reset_index(name="count")


def price_range_distribution(df: pd.DataFrame, max_price: float = 200.0) -> pd.DataFrame:
    """付費方案的月費區間分佈。"""
    paid = df[(df["is_free"] == 0) & (df["price_monthly"] > 0) & (df["price_monthly"] <= max_price)]
    bins = [0, 5, 10, 20, 30, 50, 100, max_price + 1]
    labels = ["$1-5", "$6-10", "$11-20", "$21-30", "$31-50", "$51-100", "$100+"]
    paid = paid.copy()
    paid["price_bucket"] = pd.cut(paid["price_monthly"], bins=bins, labels=labels, right=True)
    return paid.groupby("price_bucket", observed=True).size().reset_index(name="count")


def free_trial_ratio(df: pd.DataFrame) -> dict:
    """提供免費試用的 App 比例。"""
    apps_with_trial = df[df["has_free_trial"] == 1]["slug"].nunique()
    total_apps = df["slug"].nunique()
    return {
        "apps_with_trial": apps_with_trial,
        "total_apps": total_apps,
        "ratio_pct": round(apps_with_trial / total_apps * 100, 1) if total_apps else 0,
    }


def avg_price_by_review_tier(df: pd.DataFrame) -> pd.DataFrame:
    """
    依評論數分層，比較各層的平均最高月費。
    用於觀察：高評論數 App 是否傾向收更高費用。
    """
    # 先取每個 App 的最高月費
    app_max_price = df[df["price_monthly"] > 0].groupby("slug").agg(
        max_price=("price_monthly", "max"),
        review_count=("review_count", "first"),
    ).reset_index()

    bins = [0, 50, 200, 500, 1000, float("inf")]
    labels = ["<50則", "50-200則", "200-500則", "500-1000則", "1000則以上"]
    app_max_price["review_tier"] = pd.cut(
        app_max_price["review_count"], bins=bins, labels=labels
    )

    return app_max_price.groupby("review_tier", observed=True)["max_price"].mean().reset_index(
        name="avg_max_price"
    )
