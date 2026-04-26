# Shopify App Radar — CLAUDE.md

> 個人研究工具：選定主題（如 SEO）→ 查看熱門競品 → 深度分析價格、功能、評論關鍵字。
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
8. [部署：Streamlit Cloud](#8-部署streamlit-cloud)
9. [新增分類 / 競品](#9-新增分類--競品)

---

## 1. 專案目標

| 問題 | 工具能回答的 |
|------|------------|
| 我要進哪個分類？ | 分類競爭熱度、平均評分分佈 |
| 我的競品弱在哪？ | 負評關鍵字分析、1★/2★ 高頻抱怨 |
| 我的定價怎麼設？ | 同分類定價方案分佈、主流價格帶 |
| 哪些功能值得做？ | 5★ 正向關鍵字：用戶讚賞的功能 |

**初期聚焦分類**：`SEO`（可擴展至 reviews、upsell、loyalty）

---

## 2. 資料來源與限制

### 來源
- Shopify App Store 公開頁面（`https://apps.shopify.com`）
- 爬蟲：`requests` + `BeautifulSoup`，無需 API key
- 發現策略：`apps.shopify.com/sitemap.xml`（約 5,796 個 App URL）
- 評論頁（`/app-slug/reviews`）是 **SSR**，可直接解析

### 可取得的資料
- App 基本資訊：名稱、開發者、描述、評分、評論數、BFS 認證
- 定價方案：方案名稱、月費、免費試用
- 評論：文字內容、星等、評論者名稱、使用時長

### 無法取得
- 實際安裝數（Shopify 不公開）
- 實際收入 / 付費用戶數

### 注意事項
- 請控制爬取頻率（每次請求間隔 2 秒），避免對 Shopify 造成負擔
- 資料僅供個人研究使用

---

## 3. 專案結構

```
shopify-app-radar/
│
├── CLAUDE.md               # 本文件
├── .gitignore
├── requirements.txt
│
├── config/                 # 設定層
│   ├── categories.py           # 主題分類定義（slug、名稱、關鍵字）
│   └── watchlist.py            # 每個主題的競品觀察清單（App slugs）
│
├── scraper/                # 資料蒐集層
│   ├── __init__.py
│   ├── app_list_scraper.py     # 從 sitemap 過濾 App slug
│   ├── app_detail_scraper.py   # 爬單一 App 詳細頁（定價、描述）
│   └── review_scraper.py       # 爬評論（SSR，支援分頁、星等篩選）
│
├── analysis/               # 資料分析層
│   ├── __init__.py
│   ├── competitor.py           # 競品排名、評分分佈
│   ├── pricing.py              # 定價策略統計
│   └── keywords.py             # 正/負向評論關鍵字提取
│
├── data/
│   ├── shopify_apps.db         # SQLite（gitignore）
│   └── csv/                    # Streamlit Cloud 用 CSV（git 追蹤）
│       ├── apps.csv
│       ├── pricing_plans.csv
│       ├── app_categories.csv
│       ├── snapshots.csv
│       ├── reviews.csv
│       └── last_updated.txt
│
├── dashboard/              # Streamlit 儀表板
│   ├── app.py                  # 首頁：主題選擇 + 熱門競品卡片
│   ├── sidebar.py              # 共用側邊欄（部分分析頁使用）
│   ├── data_loader.py          # 統一資料讀取（自動切換 SQLite/CSV）
│   └── pages/
│       ├── app_detail.py       # App 深度分析（定價、評論、關鍵字）
│       ├── 01_overview.py      # 分類總覽
│       ├── 02_competitors.py   # 競品排行
│       ├── 03_pricing.py       # 定價分析
│       └── 04_trends.py        # 趨勢分析（需多週資料）
│
├── scripts/
│   ├── init_db.py              # 初始化 SQLite schema
│   ├── run_scrape.py           # 爬取 CLI（支援多模式）
│   └── export_csv.py           # 匯出 CSV 供 Streamlit Cloud
│
└── docs/
    ├── db_schema.md
    └── selectors.md
```

---

## 4. 模組說明

### config/categories.py
主題分類的單一來源：新增主題只需在這裡加一筆 dict。

```python
CATEGORIES = [
    {"slug": "seo", "name": "SEO", "keywords": ["seo", "sitemap", ...], ...},
    ...
]
```

Helper：`get_by_slug()`, `all_slugs()`, `slug_to_name()`

### config/watchlist.py
每個主題的熱門競品清單。`run_scrape.py --deep-reviews` 會讀取此清單爬取完整評論。

```python
WATCHLIST = {
    "seo": [
        {"slug": "plug-in-seo",   "name": "Plug In SEO"},
        {"slug": "seo-manager",   "name": "SEO Manager"},
        ...
    ],
    ...
}
```

Helper：`get_slugs(category_slug)`, `all_watched_slugs()`

### scraper/review_scraper.py
爬取指定 App 的評論頁（SSR，`/app-slug/reviews?page=N`）。

```python
reviews = scrape_reviews("plug-in-seo", max_pages=20)
# 每則評論：{slug, review_id, author, rating, body, date, duration_of_use}
```

### analysis/keywords.py
從評論文字提取高頻關鍵字，支援單詞 + bigram。

```python
pos_kw = positive_keywords(reviews, top_n=15)  # 4★+5★
neg_kw = negative_keywords(reviews, top_n=15)  # 1★+2★
```

### dashboard/data_loader.py
自動切換 SQLite（本地）/ CSV（Streamlit Cloud）。

新增函式：
- `load_reviews(app_slug)` → DataFrame（評論）
- `load_app_detail(app_slug)` → dict（基本資訊 + 定價 + 評論統計）

---

## 5. 資料流程

```
Shopify App Store
    │
    ├─ app_list_scraper.py  → 從 sitemap 找到 App slugs
    ├─ app_detail_scraper.py → 爬 App 頁面（基本資訊、定價）
    └─ review_scraper.py    → 爬評論頁（評論文字、星等）
             │
             ▼
    data/shopify_apps.db  (apps + pricing_plans + reviews + snapshots)
             │
             ├─ analysis/keywords.py  → 正/負向關鍵字
             ├─ analysis/competitor.py → 競品排名、統計
             └─ analysis/pricing.py   → 定價分析
                      │
                      ▼
    dashboard/  (Streamlit)
      app.py           → 主題 + 熱門競品卡片格局
      pages/app_detail.py → 單一 App 深度分析
```

---

## 6. 常用指令

```bash
# 初始化（首次使用）
python scripts/init_db.py

# 爬取 SEO 分類基本資料（+ 快照）
python scripts/run_scrape.py --category seo --snapshot

# 爬取所有分類
python scripts/run_scrape.py --all-categories --snapshot

# 對 watchlist 中的 SEO 競品爬取完整評論
python scripts/run_scrape.py --deep-reviews --category seo

# 對所有分類 watchlist 爬取評論（每個 App 最多 10 頁）
python scripts/run_scrape.py --deep-reviews --all-categories --max-review-pages 10

# 測試用（只爬 5 筆）
python scripts/run_scrape.py --category seo --limit 5

# 匯出 CSV（Streamlit Cloud 用）
python scripts/export_csv.py

# 啟動儀表板
streamlit run dashboard/app.py
```

---

## 7. 自動化排程

已由 Cowork 設定每週日 9am 自動執行：

```
python scripts/run_scrape.py --all-categories --snapshot
python scripts/run_scrape.py --deep-reviews --all-categories --max-review-pages 5
python scripts/export_csv.py
git add data/csv/ && git commit -m "weekly update $(date +%Y-%m-%d)" && git push
```

Streamlit Cloud 偵測到 push 後自動重新部署。

---

## 8. 部署：Streamlit Cloud

| 環境 | 資料來源 |
|------|---------|
| 本地開發 | `data/shopify_apps.db`（SQLite，gitignore） |
| Streamlit Cloud | `data/csv/*.csv`（已 commit 到 repo） |

`data_loader.py` 自動判斷環境，dashboard 無需修改。

### 部署步驟
1. 前往 [share.streamlit.io](https://share.streamlit.io)
2. 連結 GitHub repo：`Pin-Han/shopify-app-radar`（private）
3. Main file path：`dashboard/app.py`
4. 按 Deploy

---

## 9. 新增分類 / 競品

### 新增主題分類（如 email marketing）
1. 編輯 `config/categories.py`，加入新 dict
2. 編輯 `config/watchlist.py`，加入對應競品 slug
3. 執行爬蟲：`python scripts/run_scrape.py --category <新slug> --snapshot`
4. 執行評論爬蟲：`python scripts/run_scrape.py --deep-reviews --category <新slug>`

### 新增單一競品到 watchlist
1. 直接在 `config/watchlist.py` 加入 slug
2. 執行 `python scripts/run_scrape.py --deep-reviews --category <slug>`

### 爬蟲維護（Shopify 改版時）
參考 `docs/selectors.md` 對照 selector，用瀏覽器開發者工具確認結構後更新對應 scraper。
