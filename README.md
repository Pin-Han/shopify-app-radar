# Shopify App Radar 📡

Shopify App Store 市場研究工具，用於分析競品、定價策略與市場趨勢。

> **私有專案** — 資料與程式碼僅供個人研究使用，請勿直接取用資料。

---

## 功能

- **競品分析** — SEO 分類 App 排行、評分分佈、Built for Shopify 認證影響
- **定價分析** — 月費區間、免費試用比例、定價策略分佈
- **趨勢追蹤** — 每週快照，長期追蹤評論成長速度與新上架 App

## 技術架構

```
Shopify App Store (sitemap + 詳細頁爬取)
        ↓
Python scraper (requests + BeautifulSoup)
        ↓
SQLite → CSV export
        ↓
Streamlit dashboard
```

## 資料更新頻率

每週日自動更新（由 Cowork 排程管理）。

## 本地執行

```bash
pip install -r requirements.txt
python scripts/init_db.py
python scripts/run_scrape.py --keywords seo --snapshot
streamlit run dashboard/app.py
```

## 授權

Copyright © 2026 Pin-Han. All rights reserved.  
本專案程式碼與資料不授權任何形式的公開使用或散佈。
