# HTML Selector 對照表

> 當爬蟲回傳空資料時，用此文件對照目前 Shopify App Store 頁面結構。
> 更新日期：2026-04-26

---

## App 詳細頁（`apps.shopify.com/{slug}`）

頁面類型：**伺服器端渲染（SSR）**，可用 `requests` 直接爬取。

### 核心資料（JSON-LD）

位置：`<script type="application/ld+json">`

```json
{
  "@type": "SoftwareApplication",
  "name": "Plug in SEO",
  "description": "...",
  "brand": "Plug in Useful",
  "aggregateRating": {
    "ratingValue": 4.6,
    "ratingCount": 665
  }
}
```

驗證方式：`soup.find("script", {"type": "application/ld+json"})`

---

### Tagline（簡短描述）

來源：`<title>` tag

格式：`App Name - tagline | Shopify App Store`

解析：`title.split(" | ")[0].split(" - ", 1)[1]`

---

### 定價方案

**方案卡片容器**
```
class 包含：pricing-plan-card
備用 class：pricingCard
```

**方案名稱**
```
data-test-id="name"
class 包含：tw-text-label-md tw-text-fg-secondary
```

**方案價格**
```
data-pricing-component-target="cardHeadingPrice"
  └── <h3 aria-label="$49.99/month">
        ├── <span>$49.99</span>
        └── <span>/ month</span>
```

免費方案的 aria-label 為 `"Free"` 或 `"Free to install"`。

**免費試用**
卡片內有文字 `"free trial"` 或 `"day free"`（不分大小寫）。

---

### Built for Shopify 認證

檢查頁面文字是否包含：`"Built for Shopify"`

HTML 位置（參考）：
```html
<span class="tw-ml-xs">Built for Shopify</span>
```

---

## 搜尋/列表頁（`apps.shopify.com/search?q=seo`）

頁面類型：**JavaScript 動態渲染**，無法用 `requests` 直接爬取。

目前 class 觀察到的是 skeleton 載入狀態：
```html
<div class="app-card-skeleton-component tw-flex tw-animate-pulse">
```

**解決方案**：改用 `sitemap.xml` 取得所有 App URL，再逐一爬取詳細頁。

---

## Sitemap

URL：`https://apps.shopify.com/sitemap.xml`

App URL 格式：`https://apps.shopify.com/{slug}`

非 App URL 需過濾：`/categories/`、`/search`、`/stories`、`/sitemap`

---

## 維護注意事項

1. Shopify 約每季會調整 CSS class names（以 `tw-` 開頭的 Tailwind 類別尤其不穩定）
2. JSON-LD 結構相對穩定，優先依賴 JSON-LD
3. `aria-label` 屬性比 CSS class 更穩定，定價解析優先用 aria-label
4. 若爬蟲某欄位回傳 None：
   - 先 `print(soup.prettify())` 確認頁面有沒有正確載入
   - 再對照此文件找到對應 selector
   - 更新 `scraper/app_detail_scraper.py` 對應函式
   - 更新此文件的更新日期
