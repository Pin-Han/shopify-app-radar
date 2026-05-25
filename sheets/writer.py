"""
sheets/writer.py — Google Sheets 各 Tab 寫入邏輯

寫入策略：
  - Apps, Pricing, Plan Features: 全量覆寫（clear → write）
  - Reviews: 增量寫入（依 review_id 去重）
  - Snapshots: 增量寫入（依 app_slug + snapshot_date 去重）
"""

import gspread

from sheets.client import get_or_create_worksheet

# ── Tab 定義 ─────────────────────────────────────────────────

APPS_HEADERS = [
    "slug", "url", "name", "developer", "tagline", "description",
    "rating", "review_count", "built_for_shopify", "launched_date",
    "categories", "works_with", "trial_days",
    "app_type", "scraped_at",
]

PRICING_HEADERS = [
    "app_slug", "app_name", "plan_name", "price_text",
    "price_monthly", "is_free", "has_free_trial",
]

PLAN_FEATURES_HEADERS = [
    "app_slug", "app_name", "plan_name", "is_free",
    "feature_text", "feature_limit", "scraped_at",
]

REVIEWS_HEADERS = [
    "app_slug", "app_name", "review_id", "rating", "author",
    "body", "duration_of_use", "has_reply", "reviewed_at", "scraped_at",
]

SNAPSHOTS_HEADERS = [
    "app_slug", "app_name", "rating", "review_count", "snapshot_date",
]


# ── 寫入函式 ─────────────────────────────────────────────────

def write_apps(spreadsheet: gspread.Spreadsheet, apps: list[dict]) -> int:
    """全量覆寫 Apps tab。回傳寫入筆數。"""
    ws = get_or_create_worksheet(spreadsheet, "Apps", APPS_HEADERS)
    rows = [[_val(app, h) for h in APPS_HEADERS] for app in apps]
    ws.clear()
    ws.update([APPS_HEADERS] + rows, "A1")
    print(f"  [Apps] 寫入 {len(rows)} 筆")
    return len(rows)


def write_pricing(spreadsheet: gspread.Spreadsheet, pricing_rows: list[dict]) -> int:
    """全量覆寫 Pricing tab。回傳寫入筆數。"""
    ws = get_or_create_worksheet(spreadsheet, "Pricing", PRICING_HEADERS)
    rows = [[_val(r, h) for h in PRICING_HEADERS] for r in pricing_rows]
    ws.clear()
    ws.update([PRICING_HEADERS] + rows, "A1")
    print(f"  [Pricing] 寫入 {len(rows)} 筆")
    return len(rows)


def write_plan_features(spreadsheet: gspread.Spreadsheet, feature_rows: list[dict]) -> int:
    """全量覆寫 Plan Features tab。回傳寫入筆數。"""
    ws = get_or_create_worksheet(spreadsheet, "Plan Features", PLAN_FEATURES_HEADERS)
    rows = [[_val(r, h) for h in PLAN_FEATURES_HEADERS] for r in feature_rows]
    ws.clear()
    ws.update([PLAN_FEATURES_HEADERS] + rows, "A1")
    print(f"  [Plan Features] 寫入 {len(rows)} 筆")
    return len(rows)


def write_reviews(spreadsheet: gspread.Spreadsheet, reviews: list[dict]) -> int:
    """增量寫入 Reviews tab（依 review_id 去重）。回傳新增筆數。"""
    ws = get_or_create_worksheet(spreadsheet, "Reviews", REVIEWS_HEADERS)

    # 讀取已有的 review_id（第 3 欄）
    existing_ids = set()
    try:
        col_values = ws.col_values(3)  # review_id 欄
        existing_ids = set(col_values[1:])  # 跳過 header
    except Exception:
        pass

    # 篩選新評論
    new_rows = []
    for r in reviews:
        rid = str(r.get("review_id", ""))
        if rid and rid not in existing_ids:
            new_rows.append([_val(r, h) for h in REVIEWS_HEADERS])
            existing_ids.add(rid)

    if new_rows:
        ws.append_rows(new_rows, value_input_option="RAW")

    print(f"  [Reviews] 新增 {len(new_rows)} 筆（已有 {len(existing_ids) - len(new_rows)} 筆）")
    return len(new_rows)


def write_snapshots(spreadsheet: gspread.Spreadsheet, snapshots: list[dict]) -> int:
    """增量寫入 Snapshots tab（依 app_slug + snapshot_date 去重）。回傳新增筆數。"""
    ws = get_or_create_worksheet(spreadsheet, "Snapshots", SNAPSHOTS_HEADERS)

    # 讀取已有的 (app_slug, snapshot_date) 組合
    existing_keys = set()
    try:
        all_values = ws.get_all_values()
        for row in all_values[1:]:  # 跳過 header
            if len(row) >= 5:
                existing_keys.add((row[0], row[4]))  # (app_slug, snapshot_date)
    except Exception:
        pass

    # 篩選新快照
    new_rows = []
    for s in snapshots:
        key = (str(s.get("app_slug", "")), str(s.get("snapshot_date", "")))
        if key not in existing_keys:
            new_rows.append([_val(s, h) for h in SNAPSHOTS_HEADERS])
            existing_keys.add(key)

    if new_rows:
        ws.append_rows(new_rows, value_input_option="RAW")

    print(f"  [Snapshots] 新增 {len(new_rows)} 筆")
    return len(new_rows)


# ── 輔助 ─────────────────────────────────────────────────────

def _val(d: dict, key: str):
    """從 dict 取值，將 None 轉為空字串，bool 轉為 TRUE/FALSE。"""
    v = d.get(key)
    if v is None:
        return ""
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    return v
