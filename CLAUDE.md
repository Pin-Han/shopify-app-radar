# Shopify App Radar — CLAUDE.md

> 團隊競品分析工具：爬取 Shopify App Store SEO 類 App 的資料與評論，寫入 Google Sheets 供團隊共用分析。
> 目標：在開發 Shopify App 前，用資料輔助競品調查與定價策略制定。

---

## 目錄

1. [專案目標](#1-專案目標)
2. [資料來源與限制](#2-資料來源與限制)
3. [專案結構](#3-專案結構)
4. [模組說明](#4-模組說明)
5. [資料流程](#5-資料流程)
6. [常用指令](#6-常用指令)
7. [自動化排程](#7-自動化排程)
8. [Google Sheets 設定](#8-google-sheets-設定)
9. [新增分類 / 競品](#9-新增分類--競品)

---

## 1. 專案目標

| 問題 | 工具能回答的 |
|------|------------|
| 我要進哪個分類？ | 分類競爭熱度、平均評分分佈 |
| 我的競品弱在哪？ | 評論原始資料，在 Sheets 中自行分析 |
| 我的定價怎麼設？ | 同分類定價方案分佈、主流價格帶 |
| 哪些 App 是新進者？ | 近半年上架的 App，觀察切入角度 |

**聚焦分類**：`SEO`（可擴展至 reviews、upsell、loyalty）

**觀察對象**：
- **Top Players**：review 數最多的前 10 個 SEO App
- **New Entrants**：近半年內上架的 SEO App

---

## 2. 資料來源與限制

### 來源
- Shopify App Store 公開頁面（`https://apps.shopify.com`）
- 爬蟲：`requests` + `BeautifulSoup`，無需 API key
- 發現策略：`apps.shopify.com/sitemap_apps_en.xml`（約 20,000+ 個 App URL）
- 評論頁（`/app-slug/reviews`）是 **SSR**，可直接解析

### 可取得的資料
- App 基本資訊：名稱、開發者、描述、評分、評論數、BFS 認證、上架日期、官方分類標籤、整合工具、免費試用天數
- 定價方案：方案名稱、月費、免費試用
- 方案功能：每個方案的功能條目、數量限制
- 評論：文字內容、星等、評論者名稱、使用時長

### 無法取得
- 實際安裝數（Shopify 不公開）
- 實際收入 / 付費用戶數

### 注意事項
- 請控制爬取頻率（每次請求間隔 2 秒），避免對 Shopify 造成負擔
- 資料僅供團隊研究使用

---

## 3. 專案結構

```
shopify-app-radar/
│
├── CLAUDE.md               # 本文件
├── .gitignore
├── .env.example            # 環境變數範本
├── requirements.txt
│
├── config/                 # 設定層
│   ├── categories.py           # 主題分類定義（slug、名稱、關鍵字）
│   └── watchlist.py            # 每個主題的競品觀察清單（App slugs）
│
├── scraper/                # 資料蒐集層
│   ├── __init__.py
│   ├── app_list_scraper.py     # 從 sitemap 過濾 App slug
│   ├── app_detail_scraper.py   # 爬單一 App 詳細頁（定價、描述、上架日期）
│   └── review_scraper.py       # 爬評論（SSR，支援分頁、星等篩選）
│
├── sheets/                 # Google Sheets 整合層
│   ├── __init__.py
│   ├── client.py               # Google Sheets 連線、認證
│   └── writer.py               # 各 Tab 寫入邏輯
│
├── scripts/
│   └── run_scrape_sheets.py    # 爬取 + 寫入 Sheets 的 CLI 入口
│
├── docs/
│   ├── google-sheets-spec.md   # Google Sheets 資料規格書
│   └── selectors.md            # CSS selector 文件
│
└── data/                   # 本地資料（gitignore）
```

---

## 4. 模組說明

### config/categories.py
主題分類定義。新增主題只需在這裡加一筆 dict。

```python
CATEGORIES = [
    {"slug": "seo", "name": "SEO", "keywords": ["seo", "sitemap", ...], ...},
    ...
]
```

### config/watchlist.py
每個主題的競品觀察清單。`--reviews-only` 模式會讀取此清單。

### scraper/app_detail_scraper.py
爬取單一 App 的詳細頁面，回傳包含 `launched_date` 的 dict。

### sheets/client.py
Google Sheets 連線，使用 Service Account 認證。

### sheets/writer.py
五個 Tab 的寫入邏輯：
- `write_apps()` — 全量覆寫
- `write_pricing()` — 全量覆寫
- `write_plan_features()` — 全量覆寫（每列 = 一個 App 的一個方案的一個功能條目）
- `write_reviews()` — 增量寫入（依 review_id 去重）
- `write_snapshots()` — 增量寫入（依 app_slug + snapshot_date 去重）

---

## 5. 資料流程

```
Shopify App Store
    │
    ├─ app_list_scraper.py  → 從 sitemap 找到 SEO App slugs
    ├─ app_detail_scraper.py → 爬 App 頁面（基本資訊、定價、上架日期）
    └─ review_scraper.py    → 爬評論頁（評論文字、星等）
             │
             ├─ 依 review_count 排序 → Top Players
             ├─ 依 launched_date 篩選 → New Entrants
             │
             ▼
    Google Sheets（一個 Spreadsheet，五個 Tab）
      Apps          → 所有目標 App 基本資料（含 categories, works_with, trial_days）
      Pricing       → 定價方案
      Plan Features → 每個方案的功能條目（一列一個功能）
      Reviews       → 評論原始資料
      Snapshots     → 每週快照（趨勢追蹤）
```

---

## 6. 常用指令

```bash
# 完整執行（發現 + 篩選 + 爬評論 + 寫 Sheets + 快照）
python scripts/run_scrape_sheets.py --snapshot --max-review-pages 10

# 測試（只爬前 10 個 App）
python scripts/run_scrape_sheets.py --limit 10 --max-review-pages 2

# 只更新評論（使用 watchlist，不重新發現）
python scripts/run_scrape_sheets.py --reviews-only --max-review-pages 5

# 自訂 Top / New 數量
python scripts/run_scrape_sheets.py --top-n 15 --new-n 10 --snapshot
```

---

## 7. 自動化排程

每週日自動執行：

```bash
python scripts/run_scrape_sheets.py --snapshot --max-review-pages 10
```

資料直接寫入 Google Sheets，不需要 git push。

---

## 8. Google Sheets 設定

### 環境變數

```bash
# .env 檔案
GOOGLE_SERVICE_ACCOUNT_JSON=credentials/service-account.json
SHEETS_SPREADSHEET_ID=your-spreadsheet-id
```

### 設定步驟
1. 在 Google Cloud Console 建立 Service Account
2. 下載 JSON key 到 `credentials/service-account.json`
3. 建立 Google Spreadsheet，將 Service Account email 加為編輯者
4. 複製 Spreadsheet ID（URL 中 `/d/` 和 `/edit` 之間的字串）到 `.env`

---

## 9. 新增分類 / 競品

### 新增主題分類
1. 編輯 `config/categories.py`，加入新 dict
2. 編輯 `config/watchlist.py`，加入對應競品 slug
3. 執行：`python scripts/run_scrape_sheets.py --category <新slug> --snapshot`

### 新增單一競品到 watchlist
1. 在 `config/watchlist.py` 加入 slug
2. 執行：`python scripts/run_scrape_sheets.py --reviews-only --category <slug>`

### 爬蟲維護（Shopify 改版時）
參考 `docs/selectors.md` 對照 selector，用瀏覽器開發者工具確認結構後更新對應 scraper。
