# Shopify App Radar

A team research tool for analyzing the Shopify App Store — competitor landscape, pricing strategy, feature comparison, and review insights. Data is written to Google Sheets for team collaboration.

> **Open to clone** — No scraped data is included in this repo. You run the scraper yourself and populate your own Google Sheets.

---

## Features

- **Auto-Discovery** — Finds all SEO apps from Shopify's sitemap (~300 apps), filters into Top Players (by review count) and New Entrants (launched within 6 months)
- **App Metadata** — Name, developer, rating, review count, launch date, official categories, third-party integrations, free trial days
- **Pricing Plans** — Full pricing breakdown per app, including plan name, monthly price, free tier, free trial
- **Plan Features** — Per-plan feature list with quantity limits (e.g., "50 images", "100 pages")
- **Reviews** — Raw review data with rating, author, duration of use, review text
- **Trend Tracking** — Weekly snapshots of rating and review count for trend analysis

## Architecture

```
Shopify App Store (sitemap discovery + SSR detail pages)
        |
Python scraper (requests + BeautifulSoup)
        |
    Filter: Top 10 by reviews + New Entrants (last 6 months)
        |
Google Sheets (5 tabs: Apps, Pricing, Plan Features, Reviews, Snapshots)
```

## Getting Started

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set up Google Sheets credentials (see below)
cp .env.example .env
# Edit .env with your Service Account path and Spreadsheet ID

# 3. Run the full pipeline
python scripts/run_scrape_sheets.py --snapshot --max-review-pages 10

# 4. Test with a small batch first
python scripts/run_scrape_sheets.py --limit 5 --max-review-pages 1
```

## Google Sheets Setup

1. Create a GCP Service Account with Google Sheets API and Google Drive API enabled
2. Download the JSON key to `credentials/service-account.json`
3. Create a Google Spreadsheet and share it with the Service Account email as Editor
4. Copy the Spreadsheet ID into `.env`

## Adding Your Own Topics & Competitors

Edit `config/categories.py` to add a new topic, and `config/watchlist.py` to specify which apps to deep-analyze. The scraper picks up changes automatically.

## Data Updates

Run the scraper to populate your Google Sheets. Automated weekly scraping can be set up via `run_weekly_pipeline.sh`.

## License

MIT License — feel free to fork and adapt for your own research.
Copyright 2026 Pin-Han.
