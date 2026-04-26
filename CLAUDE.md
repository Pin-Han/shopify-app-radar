# Shopify App Radar — CLAUDE.md

> 這是一個供個人研究使用的 Shopify App Store 分析工具。
> 目標：透過爬取公開資料，協助評估 Shopify App 市場機會、分析競品弱點、制定定價策略。

---

## 目錄

1. [專案目標](#1-專案目標)
2. [資料來源與限制](#2-資料來源與限制)
3. [專案結構](#3-專案結構)
4. [模組說明](#4-模組說明)
   - [scraper/](#41-scraper)
   - [analysis/](#42-analysis)
   - [data/](#43-data)
   - [dashboard/](#44-dashboard)
   - [scripts/](#45-scripts)
   - [docs/](#46-docs)
5. [資料流程](#5-資料流程)
6. [開發指引](#6-開發指引)
7. [常用指令](#7-常用指令)
8. [待辦與未來規劃](#8-待辦與未來規劃)

---

## 1. 專案目標

在進入 Shopify App 開發前，用資料輔助以下三個決策：

| 問題 | 工具能回答的 |
|------|------------|
| 我要進哪個分類？ | 分類競爭熱度、平均評分分佈、新上架趨勢 |
| 我的競品弱在哪？ | 負評關鍵字分析、低評分競品特徵 |
| 我的定價怎麼設？ | 同分類定價方案分佈、主流價格帶 |

**初期聚焦分類**：`SEO`（可擴展至其他分類）

---

## 2. 資料來源與限制

### 來源
- **Shopify App Store 公開頁面**：`https://apps.shopify.com`
- 使用 `requests` + `BeautifulSoup` 爬取 HTML，無需 API key
- 每個 App 頁面可取得：名稱、開發者、描述、評分、評論數、定價方案、分類、標章

### 限制（無法取得）
- 實際安裝數（Shopify 不公開）
- 實際收入
- 付費用戶數
- 評論的精確發佈日期（部分頁面有，部分沒有）

### 注意事項
- Shopify ToS 禁止自動化爬取，請控制爬取頻率（建議每次請求間隔 2–3 秒）
- 爬蟲可能因頁面結構改版而失效，需定期維護 selector
- 資料僅供個人研究使用，不得商業販售

---

## 3. 專案結構

```
shopify-app-radar/
│
├── CLAUDE.md               # 本文件：專案索引與說明
├── README.md               # GitHub 用的公開說明
├── .gitignore
├── requirements.txt        # Python 相依套件
│
├── scraper/                # 資料蒐集層
│   ├── __init__.py
│   ├── app_list_scraper.py     # 爬分類列表，取得 App 基本資料
│   ├── app_detail_scraper.py   # 爬單一 App 詳細頁面（定價、描述）
│   └── review_scraper.py       # 爬評論文字（用於關鍵字分析）
│
├── analysis/               # 資料分析層
│   ├── __init__.py
│   ├── competitor.py           # 競品排名、評分分佈分析
│   ├── pricing.py              # 定價策略統計
│   ├── keywords.py             # 評論關鍵字頻率分析（正/負評）
│   └── trend.py                # 跨快照趨勢計算（需歷史資料）
│
├── data/                   # 資料儲存
│   ├── .gitkeep
│   ├── shopify_apps.db         # SQLite 主資料庫（gitignore）
│   └── snapshots/              # 每次爬取的原始 JSON 備份（gitignore）
│
├── dashboard/              # 視覺化層（Streamlit）
│   ├── app.py                  # 主程式進入點
│   └── pages/
│       ├── 01_overview.py      # 分類總覽
│       ├── 02_competitors.py   # 競品分析
│       ├── 03_pricing.py       # 定價分析
│       └── 04_keywords.py      # 關鍵字分析
│
├── scripts/                # 一次性工具腳本
│   ├── init_db.py              # 初始化 SQLite schema
│   └── run_scrape.py           # 手動觸發完整爬取流程
│
└── docs/                   # 補充文件
    ├── db_schema.md            # 資料庫欄位說明
    └── selectors.md            # HTML selector 對照表（方便維護）
```

---

## 4. 模組說明

### 4.1 scraper/

負責從 Shopify App Store 取得原始資料，所有爬蟲共用 `requests.Session`，並設定 User-Agent 與請求間隔。

**app_list_scraper.py**
- 輸入：分類名稱（如 `seo`）、頁數
- 輸出：App 基本資料 list（名稱、URL、評分、評論數、開發者）
- 關鍵 endpoint：`https://apps.shopify.com/categories/{category}?page={n}`

**app_detail_scraper.py**
- 輸入：單一 App 的 URL
- 輸出：完整 App 資料 dict（含定價方案、描述、標章、上架日期）
- 注意：定價方案結構較複雜，需解析多個 tier

**review_scraper.py**
- 輸入：App URL、爬取頁數上限
- 輸出：評論文字 list（含評分、日期）
- 注意：評論頁面使用動態載入，可能需要額外處理

---

### 4.2 analysis/

接收資料庫資料，產生分析結果。所有函式設計為純函式，輸入 DataFrame，輸出 DataFrame 或 dict。

**competitor.py**
- `rank_by_reviews(df)` — 依評論數排序競品
- `rating_distribution(df)` — 評分分佈直方圖資料
- `built_for_shopify_ratio(df)` — Built for Shopify 佔比

**pricing.py**
- `pricing_strategy_breakdown(df)` — 定價策略分類（免費/Freemium/月費）
- `price_range_distribution(df)` — 月費價格帶分佈
- `free_trial_ratio(df)` — 提供免費試用的比例

**keywords.py**
- `extract_keywords(reviews, sentiment)` — 從評論文字提取高頻關鍵字
- `negative_pain_points(df)` — 負評中的主要抱怨項目
- sentiment 參數：`"positive"` / `"negative"` / `"all"`

**trend.py**
- `review_growth_rate(app_id, db)` — 計算某 App 的評論成長速度
- `new_apps_radar(days, min_reviews)` — 找出近期快速成長的新 App
- 注意：需要至少兩個時間點的快照資料才能運作

---

### 4.3 data/

- `shopify_apps.db`：SQLite 主資料庫，schema 見 `docs/db_schema.md`
- `snapshots/`：每次爬取的原始 JSON，命名格式 `YYYY-MM-DD_{category}.json`
- 兩者皆已加入 `.gitignore`，不上傳至 GitHub（避免資料量過大）

---

### 4.4 dashboard/

使用 **Streamlit** 建立本地視覺化介面，執行方式：

```bash
streamlit run dashboard/app.py
```

頁面對應功能：
- `01_overview.py`：分類總覽儀表板（App 數、平均評分、定價分佈）
- `02_competitors.py`：競品排行、個別 App 詳細資料
- `03_pricing.py`：定價策略比較、價格帶分析
- `04_keywords.py`：正負評關鍵字雲、痛點清單

---

### 4.5 scripts/

**init_db.py**：第一次使用前執行，建立 SQLite tables
```bash
python scripts/init_db.py
```

**run_scrape.py**：手動觸發完整爬取（列表 → 詳細頁 → 存入 DB）
```bash
python scripts/run_scrape.py --category seo --pages 10
```

---

### 4.6 docs/

**db_schema.md**：資料庫欄位完整說明，新增欄位時需同步更新

**selectors.md**：紀錄各頁面使用的 CSS selector，Shopify 改版時方便快速定位需要修改的地方

---

## 5. 資料流程

```
Shopify App Store (公開頁面)
        │
        ▼
  scraper/ 爬取原始資料
        │
        ├──► data/snapshots/  (原始 JSON 備份)
        │
        ▼
  data/shopify_apps.db  (SQLite)
        │
        ▼
  analysis/ 計算分析指標
        │
        ▼
  dashboard/ Streamlit 視覺化
```

---

## 6. 開發指引

### 環境設定
```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 新增分析分類
1. 在 `scripts/run_scrape.py` 加入新 category 參數
2. 確認 Shopify App Store 的分類 URL slug（在瀏覽器網址列確認）
3. 執行爬取後，dashboard 會自動出現新分類選項

### 爬蟲維護
當爬蟲回傳空資料或錯誤時：
1. 開啟 `docs/selectors.md` 對照現有 selector
2. 用瀏覽器開發者工具確認 Shopify 頁面結構是否改變
3. 更新對應 scraper 檔案的 selector，並同步更新 `docs/selectors.md`

### 快照策略
- 建議每週執行一次完整爬取，存入 snapshots/
- 趨勢分析至少需要 2 週以上的資料才有意義
- 可設定 cron job 自動執行：`0 9 * * 1 python /path/to/scripts/run_scrape.py`

---

## 7. 常用指令

```bash
# 初始化資料庫
python scripts/init_db.py

# 爬取 SEO 分類（前 10 頁）
python scripts/run_scrape.py --category seo --pages 10

# 爬取多個分類
python scripts/run_scrape.py --category seo marketing --pages 10

# 啟動儀表板
streamlit run dashboard/app.py

# 匯出分析結果為 CSV
python scripts/run_scrape.py --export csv
```

---

## 8. 待辦與未來規劃

### 第一階段（MVP）
- [ ] `scraper/app_list_scraper.py` — 爬取分類列表
- [ ] `scraper/app_detail_scraper.py` — 爬取 App 詳細頁
- [ ] `scripts/init_db.py` — 初始化資料庫
- [ ] `scripts/run_scrape.py` — 整合爬取流程
- [ ] `analysis/competitor.py` — 競品基本分析
- [ ] `analysis/pricing.py` — 定價分析
- [ ] `dashboard/app.py` + `01_overview.py` — 基本儀表板

### 第二階段
- [ ] `scraper/review_scraper.py` — 評論爬取
- [ ] `analysis/keywords.py` — 關鍵字分析
- [ ] `analysis/trend.py` — 趨勢分析（需累積快照）
- [ ] `dashboard/pages/04_keywords.py` — 關鍵字頁面

### 未來考慮
- [ ] 支援更多分類（行銷、訂閱、物流）
- [ ] 自動排程爬取（cron / GitHub Actions）
- [ ] 匯出功能（CSV / Google Sheet 同步）
- [ ] Email 週報：每週自動發送市場變化摘要
