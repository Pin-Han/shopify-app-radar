"""
sheets/client.py — Google Sheets 連線與認證

使用 Service Account 認證，從環境變數讀取設定：
  - GOOGLE_SERVICE_ACCOUNT_JSON: Service Account JSON key 檔案路徑
  - SHEETS_SPREADSHEET_ID: 目標 Spreadsheet 的 ID

使用方式：
  from sheets.client import get_spreadsheet
  spreadsheet = get_spreadsheet()
"""

import os

import gspread
from google.oauth2.service_account import Credentials

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


def get_client() -> gspread.Client:
    """建立 Google Sheets 客戶端（Service Account 認證）。"""
    key_path = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON", "credentials/service-account.json")
    creds = Credentials.from_service_account_file(key_path, scopes=SCOPES)
    return gspread.authorize(creds)


def get_spreadsheet(spreadsheet_id: str | None = None) -> gspread.Spreadsheet:
    """開啟目標 Spreadsheet。"""
    sid = spreadsheet_id or os.environ.get("SHEETS_SPREADSHEET_ID")
    if not sid:
        raise ValueError("請設定環境變數 SHEETS_SPREADSHEET_ID 或傳入 spreadsheet_id")
    client = get_client()
    return client.open_by_key(sid)


def get_or_create_worksheet(
    spreadsheet: gspread.Spreadsheet,
    title: str,
    headers: list[str],
) -> gspread.Worksheet:
    """取得或建立指定名稱的 worksheet，確保 header row 存在。"""
    try:
        ws = spreadsheet.worksheet(title)
        # 確保 header row 存在（清空後可能遺失）
        first_row = ws.row_values(1)
        if not first_row or first_row != headers:
            ws.update([headers], "A1")
    except gspread.WorksheetNotFound:
        ws = spreadsheet.add_worksheet(title=title, rows=1000, cols=len(headers))
        ws.update([headers], "A1")
    return ws
