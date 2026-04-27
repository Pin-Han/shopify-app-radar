# Shopify App Radar — Feature Roadmap

> 這份文件記錄已規劃但尚未實作的功能，按優先順序排列。
> 更新日期：2026-04-27

---

## 🟢 P1 — 高價值，資料已夠用，可立即實作

### 1. Feature Request Mining
**目標：** 從 5★ 評論裡找用戶主動要求的功能，作為 roadmap 參考。

**方法：**
- 在 `analysis/keywords.py` 加入 pattern matching
- 目標句型：`"I wish..."`, `"would be great if..."`, `"please add..."`, `"missing feature"`, `"it would be nice"`
- 輸出：功能請求關鍵字清單，顯示在 Pain Point Radar 頁的第四區塊

**預計影響：** 直接得到用戶自己說出口的 roadmap 需求

---

### 2. Developer Reply Rate Analysis
**目標：** 哪個競品有在認真回應負評？回覆率高 = 有在維護 = 競爭護城河

**方法：**
- `review_scraper.py` 已能識別 `data-merchant-review-reply` 區塊
- 在 DB reviews 表加 `has_merchant_reply` 欄位
- 計算每個 App 的「負評回覆率」
- 顯示在 App Deep Dive 頁的定價區塊旁

**預計影響：** 讓 PM 知道競品的服務品質，也是差異化機會

---

### 3. Competitive Positioning Map (2x2 矩陣)
**目標：** 一張圖看清楚「低競爭 + 用戶不滿意」的象限 = 切入機會

**方法：**
- X 軸：平均月費（min_price）
- Y 軸：平均評分
- 泡泡大小：評論數（市佔規模）
- 用 Plotly scatter 實作，支援 hover 顯示 App 名稱

**預計影響：** 幫助 PM 決定定價區間和品質定位

---

## 🟡 P2 — 需要累積 2–4 週快照後才有意義

### 4. Review Sentiment Trend
**目標：** 某個 App 最近的評分走勢是上升還是下降？評分走跌的競品 = 機會

**方法：**
- 爬評論時記錄 `reviewed_at` 日期（已有）
- 按月計算各 App 的平均星等趨勢
- 顯示折線圖，X 軸 = 月份，Y 軸 = 該月平均評分

**前提：** 需要至少 3 個月的評論日期資料

---

### 5. Weekly Review Growth Ranking
**目標：** 哪個競品這週評論數增長最快？= 市場份額轉移的早期信號

**方法：**
- 已有 snapshots 表的週快照
- 計算 `(本週 review_count - 上週 review_count)` 排行
- 顯示在 Market Overview 頁底部

**前提：** 需要至少 2 週快照

---

### 6. New Entrant Radar
**目標：** 這週出現但上週沒有的 App = 新進入者警報

**方法：**
- 比對相鄰兩週的 app_categories 資料
- 找出新增的 slug
- 顯示新進入者的基本資訊

**前提：** 需要至少 2 週快照

---

### 7. Pricing Change Detection
**目標：** 偵測競品是否調整定價 = 市場訊號

**方法：**
- 在 snapshots 表加 `min_price`、`max_price` 欄位
- 比對相鄰週的定價差異
- 有變動的 App 加 🔔 標記

**前提：** 需修改 snapshot schema + 至少 2 週資料

---

## 🔵 P3 — 進階功能，未來考慮

### 8. Export to PDF / Google Sheets
**目標：** PM 能直接把分析報告匯出給團隊

### 9. Email Weekly Digest
**目標：** 每週自動寄一封「本週市場動態摘要」

### 10. Multi-language Review Support
**目標：** 日文、西班牙文評論也能做關鍵字分析（需 translation API）

### 11. App Description Feature Extraction
**目標：** 從 App 描述頁面用 NLP 提取功能清單，建立 App × Feature 矩陣

---

## ✅ 已完成

- [x] Market Overview（競品比較表、定價分佈、Rating vs Reviews scatter、價格帶圖）
- [x] Pain Point Radar（跨競品負評關鍵字、Table-stakes features）
- [x] App Deep Dive（定價方案、評論分佈、正負向關鍵字、Review Browser）
- [x] 每週自動爬蟲排程（Cowork）
- [x] Streamlit Cloud 部署
