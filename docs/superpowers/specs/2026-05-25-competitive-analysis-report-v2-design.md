# Shopify SEO App 競品分析報告 v2 — 設計規格書

## 背景與目標

團隊正在評估進入 Shopify SEO App 市場。需要一份能**定期自動更新**的競品分析報告，讓團隊不用逐一上 App Store 查看，就能掌握市場全貌並制定 Go-To-Market Plan。

### 四個核心需求

1. **一站式競品資料** — 不用上 Shopify App Store 逐一查看
2. **定期更新** — 可重複執行，Raw Data 和分析報告一鍵刷新
3. **市場動態追蹤** — 新進者在做什麼、老牌有什麼變化
4. **快速制定 GTM** — 報告要能直接支持定價、功能、定位決策

### 報告受眾

團隊成員（非技術背景為主），需要在 Google Sheets 上直接閱讀，不需要跑程式。

---

## Part 1：Raw Data 改善（Python 爬蟲）

### 1.1 Reviews 分星等爬取

**問題**：目前按最新排序爬 10 頁（100 則），高 review 數的 App（如 4000+ 則）中，1-2★ 負評可能被大量 5★ 正評稀釋，導致痛點分析資料不足。

**解法**：改為按星等分別爬取，確保各星等都有足夠樣本。

```
每個 App 的評論爬取策略：
  5★ → 爬 3 頁（30 則）— 了解用戶喜歡什麼
  4★ → 爬 2 頁（20 則）— 正面但有小抱怨
  3★ → 爬 2 頁（20 則）— 中間意見，常有建設性反饋
  2★ → 爬 3 頁（30 則）— 明確不滿
  1★ → 爬 3 頁（30 則）— 嚴重問題

合計：最多 130 則/App（vs 現在 100 則）
```

**實作**：`review_scraper.py` 已有 `star_filter` 參數，只需修改 `scripts/run_scrape_sheets.py` 中的 `fetch_reviews_for_apps()` 改為呼叫 5 次 `scrape_reviews(slug, star_filter=N)`。

**修改檔案**：
- `scripts/run_scrape_sheets.py` — `fetch_reviews_for_apps()` 改為分星等爬取

### 1.2 Developer Reply 追蹤

**問題**：無法量化競品的客服品質。開發者回覆率是判斷 App 維護程度的重要指標。

**解法**：在 review scraper 中記錄每則評論是否有開發者回覆。

**實作**：`review_scraper.py` 在解析評論時已經能辨識 merchant reply（有 skip 邏輯），反向利用即可在每則評論加上 `has_reply` 欄位。

**修改檔案**：
- `scraper/review_scraper.py` — 解析時新增 `has_reply` 布林值
- `sheets/writer.py` — Reviews tab headers 新增 `has_reply` 欄位

### 1.3 Reviews Tab 新增欄位

| 欄位 | 類型 | 說明 |
|------|------|------|
| `has_reply` | Boolean | 該則評論是否有開發者回覆 |

Apps Tab 不需要新增欄位（categories, works_with, trial_days 已足夠）。

---

## Part 2：Apps Script 分析報告重構

### 2.0 整體原則

- 每個 Tab 的最上方有一段 **Key Takeaway**（2-3 句結論），讓不想看細節的人也能快速理解
- 所有 Tab 由 `runAll()` 一鍵產生，也可單獨更新
- 資料來源完全是 Raw Data 五個 Tab，不需要手動輸入

### 2.1 Tab 1：📋 Executive Summary

**目的**：一頁看完所有結論，直接支持 GTM 決策。

**內容**：

```
┌─────────────────────────────────────────────────────────┐
│  📋 Executive Summary — Shopify SEO App Market          │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  📅 Report Date: 2026-05-25                             │
│  📊 Apps Analyzed: 20 (10 Top + 10 New)                 │
│  ⭐ Reviews Analyzed: ~2,600                            │
│                                                         │
│  ── Market Snapshot ──                                  │
│  • 市場概況 KPI（App 總數、平均評分、BFS 比例...）       │
│  • Top 3 Leader 佔了 X% 的 review share                │
│  • 近半年有 N 個新進者                                   │
│                                                         │
│  ── Top 3 Findings ──                                   │
│  1. 用戶最大痛點：___（來自 User Voice tab）             │
│  2. 功能缺口：___（來自 Feature Benchmark tab）          │
│  3. 定價甜蜜點：___（來自 Pricing Strategy tab）         │
│                                                         │
│  ── Recommended Entry Point ──                          │
│  • 建議定位：___                                        │
│  • 建議價格帶：$X - $Y/month                            │
│  • 核心功能：___                                        │
│  • 主要競爭對手：___                                     │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

**資料來源**：從其他 Tab 的計算結果彙整。buildSummary() 最後執行（依賴其他 Tab 的資料）。

### 2.2 Tab 2：🏆 Competitive Landscape

**目的**：誰在市場裡？市場結構長什麼樣？

**保留**：現有 Summary Dashboard 的 Competitive Overview 表格。

**新增 Section**：

**Section A — Market Concentration**
- 前 3 名佔全市場 review 的百分比
- 結論：市場是集中還是分散？新進者有沒有空間？

**Section B — Top Players vs New Entrants 對比表**

| 維度 | Top Players (平均) | New Entrants (平均) | Insight |
|------|-------------------|--------------------|---------| 
| Rating | 4.5 | 4.2 | 新進者評分略低 |
| Review Count | 2,000 | 10 | 量級差距大 |
| # Plans | 4 | 2.5 | 新進者方案較少 |
| Entry Price | $19/mo | $9/mo | 新進者低價切入 |
| Has Free Plan | 80% | 90% | 都有免費方案 |
| BFS Certified | 60% | 10% | 新進者多未認證 |
| Dev Reply Rate | 45% | 80% | 新進者更積極回覆 |

**Section C — Rating & Review Volume Chart**（保留現有 bar chart）

### 2.3 Tab 3：⭐ User Voice

**目的**：用戶在說什麼？競品的客服品質如何？

**保留**：Rating Breakdown、Pain Points、What Users Love（加上 Key Takeaway）。

**改善**：
- Pain Point 資料來自分星等爬取的 1-2★ 評論，樣本更完整
- Pain Point keyword list 擴充（新增幾個常見 SEO App 痛點分類）

**新增 Section**：

**Section A — Developer Support Scorecard**

| App Name | Total Reviews | Has Reply | Reply Rate | Grade |
|----------|-------------|-----------|-----------|-------|
| App A | 130 | 78 | 60% | A |
| App B | 130 | 26 | 20% | D |

Grade: A(>50%) B(30-50%) C(15-30%) D(<15%)

**Section B — Pain Point × App Matrix**（哪些 App 有哪些痛點）

| Pain Category | App A | App B | App C | Total |
|---------------|-------|-------|-------|-------|
| Billing Issues | 12 | 3 | 8 | 23 |
| Support Issues | 5 | 15 | 2 | 22 |

→ 能看出「哪個 App 在哪個領域最弱」。

### 2.4 Tab 4：🔧 Feature Benchmark

**目的**：功能怎麼比？哪些是門票功能、哪些是差異化機會？

**保留**：功能支援矩陣、Free vs Paid 功能對比。

**新增 Section**：

**Section A — Must-Have vs Differentiator**

根據功能矩陣統計：
- **Must-Have**（80%+ App 都有）：Meta Tags, Sitemap, Image Alt → 「不做就沒資格上場」
- **Common**（50-79%）：Schema/JSON-LD, AI Content → 「做了是基本盤」
- **Differentiator**（<50%）：Blog SEO, Speed Opt → 「做了就有差異化」
- **Gap**（<20%）：→ 「幾乎沒人做好，可能是機會也可能是陷阱」

**Section B — Feature Count Distribution**
- 各 App 提供多少功能（out of 8）
- 結論：「大多數 App 提供 5-6 個功能，做到 7+ 個就能定位為 All-in-One」

### 2.5 Tab 5：💰 Pricing Strategy

**目的**：市場定價結構、甜蜜點在哪？

**保留**：Pricing Strategy Per App、All Plans Detail、Price Tier Distribution chart。

**新增 Section**：

**Section A — Price vs Feature Value Map**

Scatter chart：
- X 軸：Entry paid plan 月費
- Y 軸：功能數量（out of 8）
- Bubble size：review count
- 標注：找出「高功能低價格」（高 CP 值）和「低功能高價格」（定價過高）的區域

→ **團隊的 App 應該落在 chart 的哪個位置？**

**Section B — Price Gap Analysis**

| 價格帶 | App 數量 | 擁擠度 | 機會評估 |
|--------|---------|--------|---------|
| Free only | 2 | 低 | 流量入口但難變現 |
| $1-9/mo | 3 | 低 | ⭐ 低價切入空間 |
| $10-19/mo | 5 | 中 | 主戰場 |
| $20-39/mo | 6 | 高 | 紅海 |
| $40+/mo | 4 | 中 | 需要強差異化 |

### 2.6 Tab 6：🎯 Market Opportunity

**目的**：綜合結論頁 — 如果我們要做，怎麼做。

**內容**：

**Section A — Opportunity Score Matrix**

| 機會方向 | 痛點支撐 | 功能缺口 | 定價空間 | 總分 | 建議 |
|---------|---------|---------|---------|------|------|
| AI-first SEO（自動修正） | ★★★ | ★★☆ | ★★★ | 8/9 | 🟢 Go |
| Speed + SEO 整合 | ★★☆ | ★★★ | ★★☆ | 7/9 | 🟢 Go |
| 低價 All-in-One | ★★☆ | ★☆☆ | ★★★ | 6/9 | 🟡 Maybe |

（評分邏輯基於 User Voice 痛點數、Feature Benchmark 缺口率、Pricing Gap 空間）

**Section B — Competitive Positioning Statement**

```
「一個 $__/月的 Shopify SEO App，
  主打 _____ 和 _____（差異化功能），
  解決 _____ 的痛點（用戶最大抱怨），
  會直接與 ___ 和 ___ 競爭（同價位/同功能），
  優勢是 _____（競品做不好的地方）。」
```

（欄位由 Apps Script 根據數據自動填入）

**Section C — Go-To-Market Checklist**

| 項目 | 建議 | 依據 |
|------|------|------|
| 定價 | Freemium, entry at $X/mo | Price Gap Analysis |
| 核心功能 | A, B, C (Must-Have) + D (Differentiator) | Feature Benchmark |
| 目標用戶 | ___ | 評論中的用戶特徵 |
| 上架策略 | 先 Free 衝 review，再推 Paid | New Entrant 策略分析 |

---

## Part 3：執行流程

### 定期更新流程

```
每週執行（或手動觸發）：

Step 1: Python 爬蟲
  python scripts/run_scrape_sheets.py --snapshot --max-review-pages 10
  → 更新 5 個 Raw Data Tab

Step 2: Google Sheets
  選單 → 🔄 更新報告 → 重新產生所有分析 Tab
  → 更新 6 個分析 Tab
```

### 修改檔案清單

**Python（Raw Data）**：
| 檔案 | 改動 |
|------|------|
| `scraper/review_scraper.py` | 新增 `has_reply` 欄位解析 |
| `scripts/run_scrape_sheets.py` | `fetch_reviews_for_apps()` 改為分星等爬取 |
| `sheets/writer.py` | Reviews headers 新增 `has_reply` |

**Apps Script（分析報告）**：
| 檔案 | 改動 |
|------|------|
| `appscripts/index.js` | 重構為 6 個分析 Tab，新增 parseRaw_ 中的 has_reply 處理 |

---

## 驗證方式

1. 執行爬蟲：`python scripts/run_scrape_sheets.py --limit 5 --max-review-pages 2`
2. 確認 Reviews Tab 中有各星等的評論（不只是最新的）
3. 確認 Reviews Tab 有 `has_reply` 欄位
4. 在 Google Sheets 中執行 Apps Script `runAll()`
5. 確認 6 個分析 Tab 都正確產生
6. 確認 Executive Summary 的結論欄位有自動填入
7. 完整版執行 + runAll()，讓團隊review 報告內容
