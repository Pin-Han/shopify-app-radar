"""
export_csv.py — 將 SQLite 資料匯出為 CSV（供 GitHub 存放與 Streamlit Cloud 讀取）

執行方式：python scripts/export_csv.py
輸出位置：data/csv/ 資料夾
"""

import os
import sys
import sqlite3
import pandas as pd
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "shopify_apps.db")
CSV_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "csv")


def export_all(db_path: str = DB_PATH, csv_dir: str = CSV_DIR):
    if not os.path.exists(db_path):
        print("資料庫不存在，請先執行爬蟲。")
        return

    os.makedirs(csv_dir, exist_ok=True)
    conn = sqlite3.connect(db_path)

    tables = {
        "apps": "SELECT * FROM apps",
        "pricing_plans": "SELECT * FROM pricing_plans",
        "app_categories": "SELECT * FROM app_categories",
        "snapshots": "SELECT * FROM snapshots",
        "reviews": "SELECT * FROM reviews",
    }

    for name, query in tables.items():
        df = pd.read_sql_query(query, conn)
        path = os.path.join(csv_dir, f"{name}.csv")
        df.to_csv(path, index=False)
        print(f"  匯出 {name}.csv：{len(df)} 筆")

    conn.close()

    # 更新 last_updated.txt（讓 dashboard 顯示最後更新時間）
    with open(os.path.join(csv_dir, "last_updated.txt"), "w") as f:
        f.write(date.today().isoformat())

    print(f"\n✅ 匯出完成 → {os.path.abspath(csv_dir)}")


if __name__ == "__main__":
    export_all()
