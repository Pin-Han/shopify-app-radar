"""
app.py — Market Overview
Horizontal scan: compare all competitors side-by-side on rating, pricing, BFS, reviews.
"""

import os, sys
import streamlit as st
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dashboard.data_loader import load_apps, load_category_counts, last_updated, data_source
from config.categories import CATEGORIES
from config.watchlist import WATCHLIST

st.set_page_config(
    page_title="Shopify App Radar",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Sidebar: topic selector ────────────────────────────────────
with st.sidebar:
    st.title("🔍 App Radar")
    st.caption(f"Source: {data_source()}")
    st.caption(f"Updated: {last_updated()}")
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
    st.page_link("app.py",                        label="📊 Market Overview",   icon=None)
    st.page_link("pages/01_pain_points.py",        label="💥 Pain Point Radar",  icon=None)
    st.page_link("pages/02_app_deep_dive.py",      label="🔬 App Deep Dive",     icon=None)

category_slug = st.session_state["selected_category"]
cat_config    = next((c for c in CATEGORIES if c["slug"] == category_slug), CATEGORIES[0])

# ── Load data ──────────────────────────────────────────────────
@st.cache_data(ttl=300)
def get_apps(slug):
    return load_apps(slug)

apps_df = get_apps(category_slug)

# ── Header ─────────────────────────────────────────────────────
st.title(f"📊 {cat_config['name']} — Market Overview")
st.caption("Horizontal scan: compare all tracked competitors on the metrics that matter.")

if apps_df.empty:
    st.warning(f"No data for **{cat_config['name']}** yet.")
    st.code(f"python scripts/run_scrape.py --category {category_slug} --snapshot")
    st.stop()

# ── KPI row ────────────────────────────────────────────────────
total      = len(apps_df)
avg_rating = apps_df["rating"].mean()
bfs_count  = int(apps_df["built_for_shopify"].sum()) if "built_for_shopify" in apps_df.columns else 0
free_count = int(apps_df["has_free_plan"].sum())     if "has_free_plan" in apps_df.columns else 0
wl_count   = len(WATCHLIST.get(category_slug, []))

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Apps tracked",         total)
k2.metric("Avg rating",           f"{avg_rating:.2f} ★")
k3.metric("BFS certified",        f"{bfs_count} ({bfs_count/total*100:.0f}%)")
k4.metric("Offer free plan",      f"{free_count} ({free_count/total*100:.0f}%)")
k5.metric("Watchlist (deep data)", wl_count)

st.divider()

# ── Competitor comparison table ────────────────────────────────
st.subheader("Competitor Comparison")
st.caption("Sorted by review count (proxy for market share). Watchlisted apps marked ⭐.")

wl_slugs = [w["slug"] for w in WATCHLIST.get(category_slug, [])]

def build_display(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for rank, (_, r) in enumerate(df.iterrows(), 1):
        slug      = r.get("slug", "")
        name      = r.get("name", slug)
        dev       = str(r.get("developer", ""))[:30]
        rating    = r.get("rating") or 0
        reviews   = int(r.get("review_count") or 0)
        bfs       = "✅" if r.get("built_for_shopify") == 1 else ""
        free_plan = "✅" if r.get("has_free_plan") == 1 else ""
        trial     = "✅" if r.get("has_trial") == 1 else ""
        plan_cnt  = int(r.get("plan_count") or 0)
        min_p     = r.get("min_price")
        max_p     = r.get("max_price")
        wl        = "⭐" if slug in wl_slugs else ""

        if min_p is not None and not pd.isna(min_p):
            if float(min_p) == 0 and max_p and float(max_p) > 0:
                price_str = f"Free – ${max_p:.0f}/mo"
            elif float(min_p) == 0:
                price_str = "Free"
            else:
                price_str = f"${min_p:.0f}–${max_p:.0f}/mo" if max_p else f"${min_p:.0f}/mo"
        else:
            price_str = "—"

        rows.append({
            "#":          rank,
            "WL":         wl,
            "App":        name,
            "Developer":  dev,
            "Rating":     f"{float(rating):.1f} ★" if rating else "—",
            "Reviews":    f"{reviews:,}",
            "Pricing":    price_str,
            "Plans":      plan_cnt,
            "Free Plan":  free_plan,
            "Free Trial": trial,
            "BFS":        bfs,
        })
    return pd.DataFrame(rows)

table = build_display(apps_df)
st.dataframe(table, use_container_width=True, hide_index=True, height=500)

# ── Two charts ─────────────────────────────────────────────────
st.divider()
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Rating Distribution")
    st.caption("How are ratings spread across apps?")
    if "rating" in apps_df.columns:
        bins   = [0, 3.0, 3.5, 4.0, 4.5, 4.8, 5.01]
        labels = ["< 3.0", "3.0–3.5", "3.5–4.0", "4.0–4.5", "4.5–4.8", "4.8+"]
        rating_clean = apps_df["rating"].dropna()
        counts = pd.cut(rating_clean, bins=bins, labels=labels, right=False).value_counts().sort_index()
        st.bar_chart(counts)

with col_right:
    st.subheader("Pricing Strategy Mix")
    st.caption("Breakdown of freemium / free / trial / paid models.")
    if "pricing_type" in apps_df.columns:
        labels_map = {
            "freemium": "Freemium",
            "free":     "Fully Free",
            "trial":    "Trial + Paid",
            "paid":     "Paid Only",
        }
        pt = apps_df["pricing_type"].map(labels_map).fillna("Unknown").value_counts()
        st.bar_chart(pt)

# ── Price range scatter ────────────────────────────────────────
st.divider()
st.subheader("Rating vs. Review Count")
st.caption("Top-right = high quality + high competition. Bottom-right = lots of reviews but poor ratings (opportunity).")

if {"rating", "review_count", "name"}.issubset(apps_df.columns):
    scatter = apps_df[["name", "rating", "review_count"]].dropna().rename(
        columns={"rating": "Rating", "review_count": "Reviews"}
    )
    st.scatter_chart(scatter, x="Reviews", y="Rating", size="Reviews")

# ── Pricing tier distribution ─────────────────────────────────
st.divider()
st.subheader("Pricing Tier Distribution")
st.caption(
    "How many apps land in each monthly price bucket? "
    "Sparse buckets = underserved segments. Dense buckets = crowded competition."
)

if "max_price" in apps_df.columns:
    price_data = apps_df["max_price"].dropna()
    price_data = price_data[price_data > 0]   # exclude fully-free apps from tier chart

    # Define buckets
    tier_bins   = [0, 10, 25, 50, 100, 200, float("inf")]
    tier_labels = ["$1–$10", "$10–$25", "$25–$50", "$50–$100", "$100–$200", "$200+"]

    tier_counts = pd.cut(
        price_data, bins=tier_bins, labels=tier_labels, right=True
    ).value_counts().sort_index()

    # Add free-plan count as a separate bar
    free_count_val = int(apps_df["has_free_plan"].sum()) if "has_free_plan" in apps_df.columns else 0

    tier_df = tier_counts.reset_index()
    tier_df.columns = ["Price Tier", "# Apps"]

    # Prepend Free row
    free_row = pd.DataFrame([{"Price Tier": "Free tier", "# Apps": free_count_val}])
    tier_df  = pd.concat([free_row, tier_df], ignore_index=True)
    tier_df  = tier_df.set_index("Price Tier")

    chart_col, insight_col = st.columns([3, 2])
    with chart_col:
        st.bar_chart(tier_df)

    with insight_col:
        # Find densest and sparsest paid tiers
        paid_tiers = tier_counts[tier_counts > 0]
        if not paid_tiers.empty:
            densest  = paid_tiers.idxmax()
            sparsest = tier_counts[tier_counts == tier_counts.min()].index[0]
            st.markdown("**Reading this chart:**")
            st.markdown(
                "- **Tall bar** = crowded price point — hard to compete on price alone\n"
                "- **Short/empty bar** = pricing gap — fewer competitors, easier to own the segment\n"
                "- Compare with Rating chart to find *low-competition + low-satisfaction* sweet spots"
            )
            st.info(f"Most crowded tier: **{densest}**")
            if tier_counts[sparsest] == 0:
                st.success(f"Empty tier (gap): **{sparsest}**")
            else:
                st.success(f"Least crowded paid tier: **{sparsest}** ({tier_counts[sparsest]} apps)")
else:
    st.info("No pricing data available yet.")

# ── Quick actions ──────────────────────────────────────────────
st.divider()
st.subheader("Next Steps")
a, b, c = st.columns(3)
with a:
    st.info("**💥 Pain Point Radar**\nFind what users complain about across competitors — your market gap.")
    st.page_link("pages/01_pain_points.py", label="Go to Pain Point Radar →")
with b:
    st.info("**🔬 App Deep Dive**\nPick one competitor and read their pricing, feature signals, and review breakdown.")
    st.page_link("pages/02_app_deep_dive.py", label="Go to App Deep Dive →")
with c:
    if not apps_df.empty:
        top_app = apps_df.iloc[0]
        st.info(f"**#1 App: {top_app.get('name', '')}**\n{int(top_app.get('review_count',0)):,} reviews · {top_app.get('rating',0):.1f} ★")
        if st.button("Deep dive into #1 →"):
            st.session_state["detail_slug"] = top_app["slug"]
            st.switch_page("pages/02_app_deep_dive.py")
