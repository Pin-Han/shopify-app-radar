# Shopify SEO App Radar — Google Sheets 資料規格書

> 目標：抓取 Shopify App Store 上 SEO 類 App 的資料與評論，寫入 Google Sheets 供團隊競品分析。

---

## Phase 1：定義目標 App 清單

### 抓取對象

兩類 SEO App，合計約 15-20 個：

| 類型 | 選擇標準 | 預估數量 | 目的 |
|------|---------|---------|------|
| **Top Players** | Reviews 數量最多的 SEO App | 8-10 個 | 了解市場領導者的定價、功能、用戶痛點 |
| **New Entrants** | 近半年內上架的 SEO App | 5-10 個 | 觀察新進者的切入角度、差異化策略 |

### 如何篩選

1. **Top Players**：從 sitemap 關鍵字搜尋抓取所有 SEO App 基本資料 → 依 `review_count` 排序取前 10
2. **New Entrants**：同上搜尋結果 → 解析每個 App 頁面的 `Launched` 日期 → 篩選近半年內上架者 → 取前 10

> Shopify App 頁面有 `Launched` 欄位（如 `June 2, 2011`），可從 HTML 解析取得。目前的 scraper 尚未抓取此欄位，需新增。

### 觀察清單設定

在 `config/watchlist.py` 中維護目標清單，分為兩組：

```python
WATCHLIST = {
    "seo-top": [
        {"slug": "plug-in-seo", "name": "Plug In SEO"},
        {"slug": "smart-seo", "name": "Smart SEO"},
        # ... 依 review_count 排名自動或手動維護
    ],
    "seo-new": [
        {"slug": "some-new-seo-app", "name": "Some New SEO App"},
        # ... 依 launched_date 篩選
    ],
}
```

---

## Phase 2：資料欄位定義

### 每個 App 抓取的資料

| 欄位 | 來源 | 說明 |
|------|------|------|
| `slug` | URL path | App 的唯一識別碼，如 `plug-in-seo` |
| `url` | 組合 | `https://apps.shopify.com/{slug}` |
| `name` | JSON-LD | App 名稱 |
| `developer` | JSON-LD (`brand`) | 開發者名稱 |
| `tagline` | `<title>` tag | App 一句話描述 |
| `description` | JSON-LD | 完整描述 |
| `rating` | JSON-LD (`aggregateRating`) | 平均星等（0-5） |
| `review_count` | JSON-LD (`ratingCount`) | 評論總數 |
| `built_for_shopify` | HTML 文字搜尋 | 是否有 BFS 認證標章 |
| `launched_date` | HTML 解析 | 上架日期（如 `June 2, 2011`） |
| `categories` | HTML 解析 | App Store 官方功能標籤（逗號分隔） |
| `works_with` | HTML 解析 | 支援整合的第三方工具（逗號分隔） |
| `trial_days` | HTML 解析 | 免費試用天數（無則填 0） |
| `app_type` | 自行標記 | `top` 或 `new`，標記此 App 屬於哪組 |
| `scraped_at` | 系統時間 | 爬取時間（ISO 8601） |

### 定價方案（每個 App 有多筆）

| 欄位 | 來源 | 說明 |
|------|------|------|
| `app_slug` | 關聯鍵 | 對應哪個 App |
| `app_name` | 冗餘欄位 | App 名稱（方便直接看） |
| `plan_name` | HTML | 方案名稱（如 Free、Standard、Premium） |
| `price_text` | HTML | 原始價格文字（如 `$49.99/month`） |
| `price_monthly` | 解析 | 月費數字（float） |
| `is_free` | 解析 | 是否免費方案 |
| `has_free_trial` | HTML | 是否有免費試用 |

### 評論（每個 App 有多筆）

| 欄位 | 來源 | 說明 |
|------|------|------|
| `app_slug` | 關聯鍵 | 對應哪個 App |
| `app_name` | 冗餘欄位 | App 名稱 |
| `review_id` | HTML (`div id`) | Shopify 評論 ID（去重用） |
| `rating` | HTML (`aria-label`) | 星等（1-5） |
| `author` | HTML (`span[title]`) | 評論者名稱 |
| `body` | HTML | 評論內文 |
| `duration_of_use` | HTML | 使用時長（如 `Over 4 years using the app`） |
| `reviewed_at` | HTML (`<time>`) | 評論日期 |
| `scraped_at` | 系統時間 | 爬取時間 |

---

## Phase 3：Google Sheets 結構

### 一個 Spreadsheet，四個分頁

**Spreadsheet 名稱**：`Shopify SEO App Radar`

#### Tab 1：`Apps`

所有目標 App 的基本資料，一列一個 App。

| slug | url | name | developer | tagline | description | rating | review_count | built_for_shopify | launched_date | app_type | scraped_at |
|------|-----|------|-----------|---------|-------------|--------|-------------|-------------------|---------------|----------|------------|
| plug-in-seo | https://apps.shopify.com/plug-in-seo | Plug in SEO | Plug in Useful | SEO optimization tool... | Shopify SEO app that... | 4.6 | 664 | TRUE | June 2, 2011 | top | 2026-05-23T... |
| smart-seo | https://apps.shopify.com/smart-seo | Smart SEO | Suspended Matter LLC | ... | ... | 4.9 | 1200 | TRUE | March 15, 2018 | top | 2026-05-23T... |
| some-new-app | ... | ... | ... | ... | ... | 4.2 | 30 | FALSE | January 8, 2025 | new | 2026-05-23T... |

**寫入策略**：每次執行全量覆寫（clear → write）。

---

#### Tab 2：`Pricing`

所有 App 的定價方案，一列一個方案。

| app_slug | app_name | plan_name | price_text | price_monthly | is_free | has_free_trial |
|----------|----------|-----------|------------|---------------|---------|----------------|
| plug-in-seo | Plug in SEO | Free | Free | 0 | TRUE | FALSE |
| plug-in-seo | Plug in SEO | Standard | $49.99/month | 49.99 | FALSE | FALSE |
| smart-seo | Smart SEO | Free Plan | Free | 0 | TRUE | FALSE |
| smart-seo | Smart SEO | Professional | $9.99/month | 9.99 | FALSE | TRUE |

**寫入策略**：每次執行全量覆寫。

---

#### Tab 3：`Reviews`

所有 App 的評論原始資料，一列一則評論。

| app_slug | app_name | review_id | rating | author | body | duration_of_use | reviewed_at | scraped_at |
|----------|----------|-----------|--------|--------|------|-----------------|-------------|------------|
| plug-in-seo | Plug in SEO | 12345678 | 5 | John S. | Great app, really helped... | Over 4 years using the app | 2026-04-20 | 2026-05-23T... |
| plug-in-seo | Plug in SEO | 12345679 | 1 | Jane D. | Terrible support, waited... | 6 months using the app | 2026-04-18 | 2026-05-23T... |

**寫入策略**：增量寫入（append）。先讀取已有的 `review_id` 欄位去重，只新增不重複的評論。

---

#### Tab 4：`Snapshots`

每週快照，追蹤 rating 和 review_count 的變化趨勢。

| app_slug | app_name | rating | review_count | snapshot_date |
|----------|----------|--------|-------------|---------------|
| plug-in-seo | Plug in SEO | 4.6 | 664 | 2026-05-23 |
| smart-seo | Smart SEO | 4.9 | 1200 | 2026-05-23 |
| plug-in-seo | Plug in SEO | 4.6 | 670 | 2026-05-30 |

**寫入策略**：增量寫入（append）。依 `(app_slug, snapshot_date)` 去重。

---

## Phase 4：技術實作

### 4.1 增強 Scraper

修改 `scraper/app_detail_scraper.py`：
- 新增 `_parse_launched_date(soup)` 函式，解析 `Launched` 日期
- 在 `scrape_app()` 回傳值中加入 `launched_date` 欄位

### 4.2 建立 `sheets/` 模組

```
sheets/
├── __init__.py
├── client.py        # Google Sheets 連線、認證
└── writer.py        # 各 Tab 的寫入邏輯
```

**`client.py`**：
- 使用 `gspread` + Service Account JSON 認證
- 環境變數：`GOOGLE_SERVICE_ACCOUNT_JSON`（key 路徑）、`SHEETS_SPREADSHEET_ID`

**`writer.py`**：
- `write_apps(spreadsheet, apps)` — 全量覆寫 Apps tab
- `write_pricing(spreadsheet, pricing_rows)` — 全量覆寫 Pricing tab
- `write_reviews(spreadsheet, reviews)` — 增量寫入 Reviews tab
- `write_snapshots(spreadsheet, snapshots)` — 增量寫入 Snapshots tab

### 4.3 新增 Pipeline 腳本

新增 `scripts/run_scrape_sheets.py`：

```
流程：
1. 從 sitemap 搜尋所有 SEO App slug
2. 爬取每個 App 基本資料（含 launched_date）
3. 依 review_count 排序 → 取 Top 10（標記 app_type=top）
4. 依 launched_date 篩選近半年 → 取前 10（標記 app_type=new）
5. 對目標 App 爬取評論
6. 批次寫入 Google Sheets
```

CLI：
```bash
# 完整執行（發現 + 篩選 + 爬詳細 + 爬評論 + 寫 Sheets）
python scripts/run_scrape_sheets.py --snapshot --max-review-pages 10

# 只更新評論（不重新發現 App）
python scripts/run_scrape_sheets.py --reviews-only --max-review-pages 5
```

### 4.4 更新依賴

```
# requirements.txt 新增
gspread>=6.0.0
google-auth>=2.0.0
```

### 4.5 環境設定

```
# .env.example
GOOGLE_SERVICE_ACCOUNT_JSON=credentials/service-account.json
SHEETS_SPREADSHEET_ID=your-spreadsheet-id
```

---

## Phase 5：清理舊架構

移除不再需要的檔案：

| 刪除 | 原因 |
|------|------|
| `dashboard/` 整個目錄 | Streamlit 儀表板不再使用 |
| `analysis/` 整個目錄 | 分析改在 Sheets 做 |
| `scripts/init_db.py` | 不再使用 SQLite |
| `scripts/export_csv.py` | 不再匯出 CSV |
| `scripts/run_scrape.py` | 被 `run_scrape_sheets.py` 取代 |

更新：
- `CLAUDE.md` — 反映新架構
- `.gitignore` — 加入 `credentials/`
- `requirements.txt` — 移除 `streamlit`，新增 `gspread`、`google-auth`
- `run_weekly_pipeline.sh` — 簡化為呼叫新腳本

---

## 驗證方式

1. `python scripts/run_scrape_sheets.py --snapshot --max-review-pages 2`
2. 開啟 Google Sheets 確認四個 tab 資料正確
3. 再執行一次，確認 Reviews 和 Snapshots 沒有重複
4. 確認 `app_type` 欄位正確標記 `top` / `new`
