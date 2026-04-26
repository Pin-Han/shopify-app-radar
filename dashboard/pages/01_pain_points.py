"""
pages/01_pain_points.py — Pain Point Radar

Cross-competitor analysis:
  - What are users complaining about in each app? (1★ / 2★ reviews)
  - Which complaints are common across multiple apps? (table stakes that everyone fails at)
  - What are the top positive signals? (must-have features users love)
  - Gap finder: problems no one is solving well
"""

import os, sys, re
import streamlit as st
import pandas as pd
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from dashboard.data_loader import load_reviews, load_apps
from analysis.keywords import positive_keywords, negative_keywords
from config.categories import CATEGORIES
from config.watchlist import WATCHLIST

st.set_page_config(page_title="Pain Point Radar | App Radar", layout="wide")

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
            st.rerun()

    st.divider()
    st.caption("Pages")
    st.page_link("app.py",                    label="📊 Market Overview")
    st.page_link("pages/01_pain_points.py",   label="💥 Pain Point Radar")
    st.page_link("pages/02_app_deep_dive.py", label="🔬 App Deep Dive")

category_slug = st.session_state["selected_category"]
cat_config    = next((c for c in CATEGORIES if c["slug"] == category_slug), CATEGORIES[0])
watchlist     = WATCHLIST.get(category_slug, [])

# ── Header ─────────────────────────────────────────────────────
st.title(f"💥 {cat_config['name']} — Pain Point Radar")
st.caption(
    "Aggregated signals from 1★ / 2★ reviews across all watchlisted competitors. "
    "Recurring complaints = market gaps. Recurring praise = table-stakes features."
)

if not watchlist:
    st.warning(f"No watchlist apps configured for **{cat_config['name']}**. Add slugs to `config/watchlist.py`.")
    st.stop()

# ── Load reviews per watchlist app ────────────────────────────
@st.cache_data(ttl=300)
def load_all_reviews(slug_list: tuple) -> dict:
    """Load reviews for each app. Returns {app_slug: [reviews]}"""
    result = {}
    for slug in slug_list:
        df = load_reviews(slug)
        if not df.empty:
            result[slug] = df.to_dict("records")
    return result

@st.cache_data(ttl=300)
def get_apps(slug):
    return load_apps(slug)

wl_slugs  = tuple(w["slug"] for w in watchlist)
all_revs  = load_all_reviews(wl_slugs)
apps_df   = get_apps(category_slug)

# Name map: slug → display name
name_map = {w["slug"]: w.get("name", w["slug"]) for w in watchlist}
if not apps_df.empty and "slug" in apps_df.columns and "name" in apps_df.columns:
    for _, r in apps_df.iterrows():
        name_map[r["slug"]] = r["name"]

covered_apps = [s for s in wl_slugs if s in all_revs]

if not covered_apps:
    st.warning("No review data yet. Run:")
    st.code(f"python scripts/run_scrape.py --deep-reviews --category {category_slug}")
    st.stop()

# ── Stats bar ─────────────────────────────────────────────────
total_reviews = sum(len(v) for v in all_revs.values())
neg_reviews   = sum(
    sum(1 for r in v if r.get("rating") and int(r["rating"]) <= 2)
    for v in all_revs.values()
)

k1, k2, k3 = st.columns(3)
k1.metric("Apps with review data", len(covered_apps))
k2.metric("Total reviews scraped", f"{total_reviews:,}")
k3.metric("Negative reviews (1–2★)", f"{neg_reviews:,}")

st.divider()

# ═══════════════════════════════════════════════════════════════
# SECTION 1: Cross-competitor Pain Frequency
# ═══════════════════════════════════════════════════════════════
st.subheader("🎯 Cross-Competitor Pain Frequency")
st.caption("Keywords that appear in negative reviews of **multiple** apps = systemic market gaps.")

# Collect negative keywords per app, then count across apps
kw_app_presence: Counter = Counter()  # keyword → how many apps mention it
kw_total_count:  Counter = Counter()  # keyword → total frequency across all apps

for slug in covered_apps:
    revs   = all_revs[slug]
    neg_kw = negative_keywords(revs, top_n=30)
    seen_this_app = set()
    for kw, cnt in neg_kw:
        kw_total_count[kw] += cnt
        if kw not in seen_this_app:
            kw_app_presence[kw] += 1
            seen_this_app.add(kw)

# Only show keywords that appear in ≥2 apps (real market gaps)
cross_app_kw = [(kw, app_cnt, kw_total_count[kw])
                for kw, app_cnt in kw_app_presence.most_common(40)
                if app_cnt >= 2 and len(kw) >= 4]

if cross_app_kw:
    gap_df = pd.DataFrame(cross_app_kw, columns=["Pain keyword", "Apps affected", "Total mentions"])
    gap_df = gap_df.sort_values(["Apps affected", "Total mentions"], ascending=False).reset_index(drop=True)
    gap_df.index += 1

    # Color the "Apps affected" column
    col_g, col_desc = st.columns([2, 3])
    with col_g:
        st.dataframe(gap_df, use_container_width=True, height=350)
    with col_desc:
        st.markdown("**How to read this:**")
        st.markdown(
            "- **Apps affected**: how many competitors share this complaint\n"
            "- **Total mentions**: raw frequency across all negative reviews\n"
            "- Keywords with high *Apps affected* = industry-wide failures\n"
            "- These are your **biggest differentiation opportunities** ✅"
        )
        if cross_app_kw:
            top3 = [r[0] for r in cross_app_kw[:3]]
            st.success(f"Top gaps: **{' · '.join(top3)}**")
else:
    st.info("Not enough negative reviews across multiple apps. Scrape more reviews first.")

st.divider()

# ═══════════════════════════════════════════════════════════════
# SECTION 2: Per-app breakdown
# ═══════════════════════════════════════════════════════════════
st.subheader("📋 Per-App Review Breakdown")
st.caption("Select an app to see its specific pain points and praise signals.")

selected_app_slug = st.selectbox(
    "Choose an app",
    options=covered_apps,
    format_func=lambda s: name_map.get(s, s),
)

if selected_app_slug:
    revs     = all_revs[selected_app_slug]
    neg_revs = [r for r in revs if r.get("rating") and int(r["rating"]) <= 2]
    pos_revs = [r for r in revs if r.get("rating") and int(r["rating"]) >= 4]
    total    = len(revs)
    avg      = sum(int(r["rating"]) for r in revs if r.get("rating")) / max(len([r for r in revs if r.get("rating")]), 1)

    # Star distribution
    dist = {i: 0 for i in range(1, 6)}
    for r in revs:
        s = r.get("rating")
        if s and 1 <= int(s) <= 5:
            dist[int(s)] += 1

    ma1, ma2, ma3 = st.columns(3)
    ma1.metric(f"Reviews scraped", f"{total:,}")
    ma2.metric("Avg rating (scraped)", f"{avg:.2f} ★")
    ma3.metric("Negative (1–2★)", f"{len(neg_revs)} ({len(neg_revs)/max(total,1)*100:.0f}%)")

    # Rating bars
    st.markdown("**Rating breakdown**")
    for star in [5, 4, 3, 2, 1]:
        cnt = dist[star]
        pct = cnt / max(total, 1)
        c1, c2, c3 = st.columns([1, 6, 1])
        c1.write(f"{'★'*star}")
        c2.progress(pct)
        c3.write(str(cnt))

    st.markdown("---")
    kw_col, praise_col = st.columns(2)

    with kw_col:
        st.markdown("### ❌ Pain Points (1★–2★)")
        neg_kw = negative_keywords(revs, top_n=20)
        if neg_kw:
            ndf = pd.DataFrame(neg_kw, columns=["Keyword", "Count"])
            ndf.index += 1
            st.dataframe(ndf, use_container_width=True, height=350)
        else:
            st.caption("Not enough negative reviews.")

        # Show sample negative reviews
        if neg_revs:
            with st.expander(f"📖 Sample negative reviews ({len(neg_revs)})"):
                for r in neg_revs[:8]:
                    st.markdown(f"**★{''.join(['★']*int(r['rating']))}** — {r.get('author','')}")
                    st.markdown(f"> {r.get('body','')[:300]}")
                    st.markdown("---")

    with praise_col:
        st.markdown("### ✅ Praise Signals (4★–5★)")
        pos_kw = positive_keywords(revs, top_n=20)
        if pos_kw:
            pdf = pd.DataFrame(pos_kw, columns=["Keyword", "Count"])
            pdf.index += 1
            st.dataframe(pdf, use_container_width=True, height=350)
        else:
            st.caption("Not enough positive reviews.")

        # Show sample positive reviews
        if pos_revs:
            with st.expander(f"📖 Sample positive reviews ({len(pos_revs)})"):
                for r in pos_revs[:5]:
                    st.markdown(f"**★★★★★** — {r.get('author','')}")
                    st.markdown(f"> {r.get('body','')[:300]}")
                    st.markdown("---")

st.divider()

# ═══════════════════════════════════════════════════════════════
# SECTION 3: Feature table-stakes (positive keywords that appear everywhere)
# ═══════════════════════════════════════════════════════════════
st.subheader("🏆 Table-Stakes Features")
st.caption("Keywords praised across **multiple** apps = must-have features for your roadmap.")

pos_kw_presence: Counter = Counter()
pos_kw_total:    Counter = Counter()

for slug in covered_apps:
    pos_kw = positive_keywords(all_revs[slug], top_n=30)
    seen   = set()
    for kw, cnt in pos_kw:
        pos_kw_total[kw] += cnt
        if kw not in seen:
            pos_kw_presence[kw] += 1
            seen.add(kw)

must_have = [(kw, app_cnt, pos_kw_total[kw])
             for kw, app_cnt in pos_kw_presence.most_common(30)
             if app_cnt >= 2 and len(kw) >= 4]

if must_have:
    mh_df = pd.DataFrame(must_have, columns=["Feature signal", "Apps mentioning", "Total mentions"])
    mh_df = mh_df.sort_values(["Apps mentioning", "Total mentions"], ascending=False).reset_index(drop=True)
    mh_df.index += 1

    col_mh, col_insight = st.columns([2, 3])
    with col_mh:
        st.dataframe(mh_df, use_container_width=True, height=300)
    with col_insight:
        st.markdown("**How to read this:**")
        st.markdown(
            "- High *Apps mentioning* = feature users love across the category\n"
            "- These are table stakes — **you must have them** to compete\n"
            "- Unique high-count features (only 1 app) = **differentiation opportunities**"
        )
        if must_have:
            top3 = [r[0] for r in must_have[:3]]
            st.success(f"Must-have features: **{' · '.join(top3)}**")
else:
    st.info("Need review data from multiple apps to identify table-stakes features.")
