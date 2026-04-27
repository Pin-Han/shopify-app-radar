# Shopify App Radar 📡

A personal research tool for analyzing the Shopify App Store — competitor landscape, pricing strategy, and review insights.

> **Open to clone** — No scraped data is included in this repo. You run the scraper yourself and build your own local database.

---

## Features

- **Market Overview** — Side-by-side competitor comparison table, pricing tier distribution, rating vs. review count scatter
- **Pain Point Radar** — Aggregated negative keywords across competitors to surface market gaps; cross-app table-stakes features from positive reviews
- **App Deep Dive** — Per-app pricing breakdown, review rating distribution, positive/negative keyword analysis, and filterable review browser

## Architecture

```
Shopify App Store (sitemap discovery + SSR detail pages)
        ↓
Python scraper (requests + BeautifulSoup)
        ↓
SQLite (local dev) → CSV export (Streamlit Cloud)
        ↓
Streamlit dashboard (3 pages)
```

## Getting Started

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Initialize the database
python scripts/init_db.py

# 3. Scrape basic app data for a topic
python scripts/run_scrape.py --category seo --snapshot

# 4. Scrape full reviews for watchlisted competitors
python scripts/run_scrape.py --deep-reviews --category seo

# 5. Launch the dashboard
streamlit run dashboard/app.py
```

## Adding Your Own Topics & Competitors

Edit `config/categories.py` to add a new topic, and `config/watchlist.py` to specify which apps to deep-analyze. The scraper and dashboard pick up changes automatically.

## Data Updates

Scraped data is not committed to this repo. Run the scraper locally to populate your own `data/shopify_apps.db`. Automated weekly scraping is managed via Cowork scheduled tasks (every Sunday at noon).

## License

MIT License — feel free to fork and adapt for your own research.  
Copyright © 2026 Pin-Han.
