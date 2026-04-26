"""
pages/02_app_deep_dive.py — App Deep Dive

Vertical analysis of a single competitor:
  - Pricing plans breakdown
  - Review rating distribution
  - What users love (feature signals from 5★)
  - What users hate (pain points from 1★/2★)
  - Full review browser with star filter
"""

import os, sys, re
import streamlit as st
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from dashboard.data_loader import load_app_detail, load_reviews, load_apps
from analysis.keywords import positive_keywords, negative_keywords, rating_distribution
from config.categories import CATEGORIES
from config.watchlist import WATCHLIST

st.set_page_config(page_title="App Deep Dive | App Radar", layout="wide")

# ── Sidebar ────────────────────────────────────────────────────
with st.sidebar:
    st.title("🔍 App Radar")
    st.divider()
    st.subheader("Topic")
    if "selected_category" not in st.session_state:
        st.session_state["selected_category"] = CATEGORIES[0]["slug"]

    for cat in CATEGORIES:
        is_sel = st.session_state["selected_category"] == cat["slug"]
        label  = f"{'▶ ' if is_sel else '   '}{cat['name']}"
        if st.button(label, key=f"nav_{cat['slug']}", use_container_width=True):
            st.session_state["selected_category"] = cat["slug"]
            st.session_state.pop("detail_slug", None)
            st.rerun()

    st.divider()
    st.caption("Pages")
    st.page_link("app.py",                    label="📊 Market Overview")
    st.page_link("pages/01_pain_points.py",   label="💥 Pain Point Radar")
    st.page_link("pages/02_app_deep_dive.py", label="🔬 App Deep Dive")

category_slug = st.session_state["selected_category"]
cat_config    = next((c for c in CATEGORIES if c["slug"] == category_slug), CATEGORIES[0])
watchlist     = WATCHLIST.get(category_slug, [])

# ── App selector ───────────────────────────────────────────────
@st.cache_data(ttl=300)
def get_apps(slug):
    return load_apps(slug)

apps_df = get_apps(category_slug)

# Build a combined list: watchlist first (have deep data), then rest
wl_slugs  = [w["slug"] for w in watchlist]
wl_names  = {w["slug"]: w.get("name", w["slug"]) for w in watchlist}
if not apps_df.empty and "slug" in apps_df.columns and "name" in apps_df.columns:
    for _, r in apps_df.iterrows():
        wl_names[r["slug"]] = r.get("name", r["slug"])

# Watchlist apps with labels
all_slugs = wl_slugs.copy()
if not apps_df.empty:
    for slug in apps_df["slug"].tolist():
        if slug not in all_slugs:
            all_slugs.append(slug)

def slug_label(s):
    name = wl_names.get(s, s)
    return f"⭐ {name}" if s in wl_slugs else name

# If coming from Market Overview via button
preselected = st.session_state.get("detail_slug", all_slugs[0] if all_slugs else "")

st.title(f"🔬 App Deep Dive — {cat_config['name']}")
st.caption("Select a competitor to analyze its pricing, review distribution, feature signals, and pain points.")

if not all_slugs:
    st.warning("No apps found. Run the scraper first.")
    st.stop()

selected_slug = st.selectbox(
    "Choose a competitor",
    options=all_slugs,
    index=all_slugs.index(preselected) if preselected in all_slugs else 0,
    format_func=slug_label,
)
st.session_state["detail_slug"] = selected_slug

# ── Load data ──────────────────────────────────────────────────
@st.cache_data(ttl=300)
def get_detail(s):
    return load_app_detail(s)

@st.cache_data(ttl=300)
def get_reviews(s):
    return load_reviews(s)

app    = get_detail(selected_slug)
rev_df = get_reviews(selected_slug)

# Fallback: build app dict from apps_df if load_app_detail returns None
if not app and not apps_df.empty:
    rows = apps_df[apps_df["slug"] == selected_slug]
    if not rows.empty:
        app = rows.iloc[0].to_dict()
        app["pricing_plans"] = pd.DataFrame()

if not app:
    st.error(f"No data for `{selected_slug}`. Run the scraper first:")
    st.code(f"python scripts/run_scrape.py --category {category_slug} --snapshot")
    st.stop()

# ── App header ─────────────────────────────────────────────────
st.divider()
h1, h2 = st.columns([5, 2])
with h1:
    name = app.get("name", selected_slug)
    dev  = app.get("developer", "")
    st.markdown(f"## {name}")
    if dev:
        st.caption(f"by {dev}   ·   [View on Shopify ↗](https://apps.shopify.com/{selected_slug})")
    tagline = app.get("tagline", "")
    if tagline:
        st.markdown(f"*{tagline}*")

with h2:
    bfs = app.get("built_for_shopify", 0)
    if bfs:
        st.success("🏆 Built for Shopify")
    rating = app.get("rating") or 0
    rcount = app.get("review_count") or 0
    st.metric("Shopify Rating",  f"{float(rating):.1f} ★" if rating else "—")
    st.metric("Shopify Reviews", f"{int(rcount):,}")

st.divider()

# ═══════════════════════════════════════════════════════════════
# SECTION 1: Pricing Plans
# ═══════════════════════════════════════════════════════════════
st.subheader("💰 Pricing Plans")

plans_df = app.get("pricing_plans", pd.DataFrame())
if plans_df is None or (hasattr(plans_df, "empty") and plans_df.empty):
    st.info("No pricing data. Re-run scraper to refresh.")
else:
    # Summary metrics
    min_p     = plans_df["price_monthly"].min() if "price_monthly" in plans_df.columns else None
    max_p     = plans_df["price_monthly"].max() if "price_monthly" in plans_df.columns else None
    has_free  = int(plans_df["is_free"].max())        if "is_free" in plans_df.columns else 0
    has_trial = int(plans_df["has_free_trial"].max()) if "has_free_trial" in plans_df.columns else 0
    plan_cnt  = len(plans_df)

    # Parse trial days from price_text
    trial_days = "Yes"
    if has_trial and "price_text" in plans_df.columns:
        for txt in plans_df[plans_df["has_free_trial"] == 1]["price_text"].dropna():
            m = re.search(r"(\d+)[- ]?day", str(txt), re.IGNORECASE)
            if m:
                trial_days = f"{m.group(1)}-day trial"
                break

    p1, p2, p3, p4 = st.columns(4)
    p1.metric("# Plans",      plan_cnt)
    p2.metric("Starting at",  "Free" if min_p == 0 else (f"${min_p:.0f}/mo" if min_p else "—"))
    p3.metric("Max price",    f"${max_p:.0f}/mo" if max_p else "—")
    p4.metric("Free trial",   trial_days if has_trial else "No")

    # Plans table
    show = plans_df.copy()
    for col, label in [("is_free", "Free Plan"), ("has_free_trial", "Free Trial")]:
        if col in show.columns:
            show[col] = show[col].apply(lambda x: "✅" if x == 1 else "")
    rename = {"plan_name": "Plan", "price_text": "Price (text)",
              "price_monthly": "Monthly ($)", "is_free": "Free", "has_free_trial": "Trial"}
    show = show.rename(columns={k: v for k, v in rename.items() if k in show.columns})
    cols_order = [v for k, v in rename.items() if v in show.columns]
    st.dataframe(show[cols_order], use_container_width=True, hide_index=True)

st.divider()

# ═══════════════════════════════════════════════════════════════
# SECTION 2 + 3: Review Distribution + Keywords side by side
# ═══════════════════════════════════════════════════════════════
rev_left, rev_right = st.columns([2, 3])

with rev_left:
    st.subheader("⭐ Review Distribution")
    if rev_df.empty:
        st.info("No scraped reviews yet.")
        st.caption("Run:")
        st.code(f"python scripts/run_scrape.py --deep-reviews --category {category_slug}")
    else:
        total  = len(rev_df)
        avg    = rev_df["rating"].mean() if "rating" in rev_df.columns else None
        rev_list = rev_df.to_dict("records")
        dist   = rating_distribution(rev_list)

        ra1, ra2 = st.columns(2)
        ra1.metric("Reviews scraped", f"{total:,}")
        ra2.metric("Avg rating",      f"{avg:.2f} ★" if avg else "—")

        st.markdown("---")
        for star in [5, 4, 3, 2, 1]:
            cnt = dist.get(star, 0)
            pct = cnt / max(total, 1)
            col_s, col_b, col_n = st.columns([1, 5, 1])
            col_s.write(f"{'★'*star}")
            col_b.progress(pct)
            col_n.write(str(cnt))

with rev_right:
    if not rev_df.empty:
        rev_list = rev_df.to_dict("records")
        neg_ct   = sum(1 for r in rev_list if r.get("rating") and int(r["rating"]) <= 2)
        pos_ct   = sum(1 for r in rev_list if r.get("rating") and int(r["rating"]) >= 4)

        tab_neg, tab_pos = st.tabs([
            f"❌ Pain Points  ({neg_ct} neg. reviews)",
            f"✅ Praise Signals  ({pos_ct} pos. reviews)",
        ])

        with tab_neg:
            neg_kw = negative_keywords(rev_list, top_n=20)
            if neg_kw:
                ndf = pd.DataFrame(neg_kw, columns=["Keyword", "Count"])
                ndf.index += 1
                st.dataframe(ndf, use_container_width=True, height=340)
            else:
                st.caption("Not enough negative review data.")

        with tab_pos:
            pos_kw = positive_keywords(rev_list, top_n=20)
            if pos_kw:
                pdf = pd.DataFrame(pos_kw, columns=["Keyword", "Count"])
                pdf.index += 1
                st.dataframe(pdf, use_container_width=True, height=340)
            else:
                st.caption("Not enough positive review data.")

st.divider()

# ═══════════════════════════════════════════════════════════════
# SECTION 4: Review Browser
# ═══════════════════════════════════════════════════════════════
st.subheader("💬 Review Browser")

if rev_df.empty:
    st.info("No scraped reviews. Run `--deep-reviews` to populate.")
else:
    # Filter controls
    fc1, fc2, fc3 = st.columns([2, 2, 3])
    with fc1:
        star_filter = st.multiselect(
            "Stars", options=[5, 4, 3, 2, 1],
            default=[1, 2],
            format_func=lambda x: f"{'★'*x}",
        )
    with fc2:
        search_kw = st.text_input("Search keyword", placeholder="e.g. support, slow, schema")
    with fc3:
        sort_by = st.radio("Sort by", ["Newest first", "Oldest first", "Lowest rating", "Highest rating"],
                           horizontal=True)

    filtered = rev_df.copy()
    if star_filter:
        filtered = filtered[filtered["rating"].isin(star_filter)]
    if search_kw:
        mask = filtered["body"].str.contains(search_kw, case=False, na=False)
        filtered = filtered[mask]

    sort_map = {
        "Newest first":    ("reviewed_at", False),
        "Oldest first":    ("reviewed_at", True),
        "Lowest rating":   ("rating", True),
        "Highest rating":  ("rating", False),
    }
    sort_col, asc = sort_map[sort_by]
    if sort_col in filtered.columns:
        filtered = filtered.sort_values(sort_col, ascending=asc)

    st.caption(f"Showing {len(filtered)} of {len(rev_df)} reviews")

    # Display reviews as cards
    for _, row in filtered.head(30).iterrows():
        star = int(row.get("rating") or 0)
        with st.container(border=True):
            rc1, rc2 = st.columns([6, 2])
            with rc1:
                stars_str = "★" * star + "☆" * (5 - star)
                author    = row.get("author", "Anonymous")
                duration  = row.get("duration_of_use", "")
                date_str  = str(row.get("reviewed_at", ""))[:10]
                st.markdown(f"**{stars_str}** &nbsp; {author}")
                if duration or date_str:
                    st.caption(f"{duration}  ·  {date_str}")
            with rc2:
                st.markdown(f"### {'★'*star}")

            body = str(row.get("body", "")).strip()
            if body:
                st.markdown(body[:500] + ("…" if len(body) > 500 else ""))

    if len(filtered) > 30:
        st.caption(f"Showing first 30 of {len(filtered)} matching reviews.")

# ── App description ────────────────────────────────────────────
if app.get("description"):
    with st.expander("📝 App Description"):
        st.markdown(str(app["description"])[:2000])
