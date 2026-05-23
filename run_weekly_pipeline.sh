#!/bin/bash
set -e

PROJECT="/Users/linpinhan/webroot/shopify-app-radar"
LOG="$PROJECT/data/pipeline_run.log"
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')

log() {
    echo "[$TIMESTAMP] $1" | tee -a "$LOG"
}

notify_fail() {
    osascript -e "display notification \"$1\" with title \"Shopify App Radar ❌\" sound name \"Basso\""
}

log "=== Pipeline start ==="
cd "$PROJECT"
source venv/bin/activate

# Step 1 — 完整爬取 + 寫入 Google Sheets
log "Step 1: Scraping SEO apps + writing to Google Sheets"
if ! python3 scripts/run_scrape_sheets.py --snapshot --max-review-pages 10; then
    notify_fail "Scrape failed. Check logs."
    log "FAILED: Scrape"
    exit 1
fi
log "Step 1: Scrape complete"

# Step 2 — Success
osascript -e 'display notification "Weekly scrape complete. Google Sheets updated." with title "Shopify App Radar ✅" sound name "Glass"'
log "=== Pipeline complete ==="
