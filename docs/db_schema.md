# 資料庫 Schema 說明

資料庫：`data/shopify_apps.db`（SQLite）

---

## 資料表總覽

| 資料表 | 說明 |
|--------|------|
| `apps` | App 基本資料（每個 App 一筆） |
| `pricing_plans` | 定價方案（一個 App 多筆） |
| `reviews` | 評論內容（第二階段實作） |
| `snapshots` | 歷史快照（用於趨勢分析） |

---

## apps

| 欄位 | 型別 | 說明 |
|------|------|------|
| `id` | INTEGER PK | 自動遞增 |
| `slug` | TEXT UNIQUE | URL slug，如 `plug-in-seo` |
| `url` | TEXT | 完整 URL |
| `name` | TEXT | App 名稱 |
| `developer` | TEXT | 開發者/公司名稱（來自 JSON-LD brand） |
| `tagline` | TEXT | 簡短描述（來自 `<title>` tag） |
| `description` | TEXT | 完整描述（來自 JSON-LD description） |
| `rating` | REAL | 平均評分（0.0–5.0） |
| `review_count` | INTEGER | 評論總數 |
| `built_for_shopify` | INTEGER | 1=有 BFS 認證，0=沒有 |
| `scraped_at` | TEXT | 爬取時間（ISO8601） |

---

## pricing_plans

| 欄位 | 型別 | 說明 |
|------|------|------|
| `id` | INTEGER PK | 自動遞增 |
| `app_id` | INTEGER FK | 對應 `apps.id` |
| `plan_name` | TEXT | 方案名稱，如 `Free`、`Standard`、`Pro` |
| `price_text` | TEXT | 原始文字，如 `$9.99/month`、`Free` |
| `price_monthly` | REAL | 月費數字（0.0 = 免費） |
| `is_free` | INTEGER | 1=免費方案，0=付費 |
| `has_free_trial` | INTEGER | 1=有免費試用期，0=無 |

---

## reviews

| 欄位 | 型別 | 說明 |
|------|------|------|
| `id` | INTEGER PK | 自動遞增 |
| `app_id` | INTEGER FK | 對應 `apps.id` |
| `rating` | INTEGER | 評分（1–5） |
| `content` | TEXT | 評論內文 |
| `author` | TEXT | 評論者名稱 |
| `reviewed_at` | TEXT | 評論日期（YYYY-MM-DD，如有） |
| `scraped_at` | TEXT | 爬取時間 |

---

## snapshots

| 欄位 | 型別 | 說明 |
|------|------|------|
| `id` | INTEGER PK | 自動遞增 |
| `app_id` | INTEGER FK | 對應 `apps.id` |
| `rating` | REAL | 當時評分 |
| `review_count` | INTEGER | 當時評論數 |
| `snapshot_date` | TEXT | 快照日期（YYYY-MM-DD） |

**注意**：同一個 App 同一天只保留一筆快照，重複執行不會重複插入。

---

## 常用查詢範例

```sql
-- SEO 分類前 20 名（需先確認 description 包含 seo）
SELECT name, developer, rating, review_count
FROM apps
ORDER BY review_count DESC
LIMIT 20;

-- 有 Built for Shopify 認證的 App 平均評分
SELECT AVG(rating) FROM apps WHERE built_for_shopify = 1;

-- 定價策略分佈
SELECT
  CASE
    WHEN MIN(price_monthly) = 0 AND MAX(price_monthly) > 0 THEN 'freemium'
    WHEN MAX(price_monthly) = 0 THEN 'free'
    ELSE 'paid'
  END AS strategy,
  COUNT(DISTINCT app_id) AS app_count
FROM pricing_plans
GROUP BY strategy;

-- 追蹤某 App 的評論成長
SELECT snapshot_date, review_count
FROM snapshots
WHERE app_id = (SELECT id FROM apps WHERE slug = 'plug-in-seo')
ORDER BY snapshot_date;
```
