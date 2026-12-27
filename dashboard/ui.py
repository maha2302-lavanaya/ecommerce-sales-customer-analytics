"""Shared dashboard helpers: styling, MySQL data loading with filters, KPI cards, chart styling."""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import database  # noqa: E402

from src import data_cleaning

NAVY, BLUE, LIGHT = "#0B1B3A", "#2F6FED", "#EEF3FB"
BLUES = ["#0B3C91", "#2F6FED", "#5B9BFF", "#8EBBFF", "#BBD6FF", "#1F4FB0", "#74A7F7", "#A9C8FA"]

CSS = f"""
<style>
.stApp {{ background: {LIGHT}; }}
.block-container {{ padding-top: 1.5rem; max-width: 1500px; }}
[data-testid="stSidebar"] {{ background: {NAVY}; }}
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3,
[data-testid="stSidebar"] label p, [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {{ color: #FFFFFF !important; }}
.hdr {{ background: linear-gradient(90deg, {NAVY}, #153A7A); color: #fff; padding: 1.1rem 1.5rem;
        border-radius: 16px; margin-bottom: 1rem; }}
.hdr h2 {{ margin: 0; color: #fff; font-size: 1.5rem; }}
.hdr p {{ margin: .2rem 0 0; color: #BBD6FF; font-size: .9rem; }}
.kpi {{ background: #fff; border-radius: 16px; padding: 1rem 1.2rem; border-left: 6px solid {BLUE};
        box-shadow: 0 2px 8px rgba(11,27,58,.08); }}
.kpi-t {{ color: #5A6B8C; font-size: .78rem; text-transform: uppercase; letter-spacing: .05em; }}
.kpi-v {{ color: {NAVY}; font-size: 1.7rem; font-weight: 700; line-height: 1.2; }}
.kpi-s {{ color: #5A6B8C; font-size: .78rem; }}
.insight {{ background: #fff; border-radius: 12px; padding: .8rem 1rem; margin-bottom: .6rem;
            border-left: 5px solid {BLUE}; color: {NAVY}; box-shadow: 0 1px 4px rgba(11,27,58,.06); }}
[data-testid="stVerticalBlockBorderWrapper"] {{ background: #fff; border-radius: 16px; }}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def page_header(title: str, subtitle: str):
    st.markdown(f'<div class="hdr"><h2>{title}</h2><p>{subtitle}</p></div>', unsafe_allow_html=True)


def kpi_card(col, title: str, value: str, sub: str = ""):
    col.markdown(f'<div class="kpi"><div class="kpi-t">{title}</div><div class="kpi-v">{value}</div>'
                 f'<div class="kpi-s">{sub}&nbsp;</div></div>', unsafe_allow_html=True)


def style(fig, height: int = 360):
    fig.update_layout(template="plotly_white", height=height, margin=dict(l=10, r=10, t=45, b=10),
                      colorway=BLUES, font=dict(family="Segoe UI, Arial", color=NAVY),
                      title_font=dict(size=15, color=NAVY), legend_title_text="")
    return fig


def db_error(exc: Exception):
    st.error("Could not read data from MySQL.")
    st.markdown("1. Make sure MySQL is running.  \n2. Copy `.env.example` to `.env` and fill in your credentials.  \n"
                "3. Run `python -m src.database` once from the project folder to create and load `ecommerce_db`.")
    st.code(str(exc))
    st.stop()


@st.cache_data
def load_csv_data():
    raw = data_cleaning.load_raw()
    cleaned = data_cleaning.clean(raw)
    return data_cleaning.with_labels(cleaned)


@st.cache_data(ttl=600)
def load_meta() -> dict:
    df = load_csv_data()
    return {
        "d0": df["visit_date"].min().date(),
        "d1": df["visit_date"].max().date(),
        "categories": sorted(df["category_label"].unique().tolist()),
        "payments": sorted(df["payment_label"].unique().tolist()),
        "locations": sorted(df["location_label"].unique().tolist()),
    }


@st.cache_data(ttl=600, show_spinner="Loading CSV data...")
def load_sessions(d0, d1, cats: tuple, pays: tuple, locs: tuple) -> pd.DataFrame:
    df = load_csv_data()
    dates = df["visit_date"].dt.date
    df = df[(dates >= d0) & (dates <= d1)]

    if cats:
        df = df[df["category_label"].isin(cats)]
    if pays:
        df = df[df["payment_label"].isin(pays)]
    if locs:
        df = df[df["location_label"].isin(locs)]

    return df.copy()


def render_filters():
    """Sidebar filters shared by every page (widget state lives in st.session_state)."""
    meta = load_meta()
    st.sidebar.markdown("### Filters")
    st.sidebar.date_input("Date range", value=(meta["d0"], meta["d1"]), min_value=meta["d0"],
                          max_value=meta["d1"], key="f_dates")
    st.sidebar.multiselect("Category", meta["categories"], key="f_cats", placeholder="All categories")
    st.sidebar.multiselect("Location", meta["locations"], key="f_locs", placeholder="All locations")
    st.sidebar.multiselect("Payment method", meta["payments"], key="f_pays", placeholder="All payment methods")
    st.sidebar.caption("Empty selection = all. Payment method is recorded on every session in the dataset, "
                       "so all filters apply to sessions and orders alike.")


def get_data() -> pd.DataFrame:
    try:
        meta = load_meta()
        dr = st.session_state.get("f_dates", (meta["d0"], meta["d1"]))
        d0, d1 = (dr[0], dr[1]) if isinstance(dr, (tuple, list)) and len(dr) == 2 else (
            (dr[0], dr[0]) if isinstance(dr, (tuple, list)) and len(dr) == 1 else (meta["d0"], meta["d1"]))
        df = load_sessions(d0, d1, tuple(st.session_state.get("f_cats", [])),
                           tuple(st.session_state.get("f_pays", [])), tuple(st.session_state.get("f_locs", [])))
    except Exception as exc:  # noqa: BLE001
        db_error(exc)
    if df.empty:
        st.warning("No sessions match the current filters.")
        st.stop()
    return df


def kpi_row(df):
    from src import analysis
    k = analysis.kpis(df)
    cols = st.columns(5)
    kpi_card(cols[0], "Revenue", f"{k['revenue']:,.0f}", f"{k['orders']:,} orders")
    kpi_card(cols[1], "Orders", f"{k['orders']:,}", f"{k['sessions']:,} sessions")
    kpi_card(cols[2], "Customers", f"{k['customers']:,}", f"{k['buying_customers']:,} purchased")
    kpi_card(cols[3], "Avg Order Value", f"{k['aov']:,.2f}", "revenue / orders")
    kpi_card(cols[4], "Conversion Rate", f"{k['conversion_pct']:.2f}%", f"cart abandonment {k['cart_abandonment_pct']:.1f}%")
    return k
