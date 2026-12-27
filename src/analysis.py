"""Reusable analysis functions. Every function takes the sessions DataFrame (with label columns)
exactly as the dashboard loads it from MySQL, so the same code serves dashboard, reports and tests."""
from pathlib import Path

import numpy as np
import pandas as pd

from src import config


def orders(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["purchased"] == 1]


def kpis(df: pd.DataFrame) -> dict:
    o = orders(df)
    carts = int(df["added_to_cart"].sum())
    return {
        "revenue": float(o["revenue"].sum()),
        "orders": int(len(o)),
        "customers": int(df["customer_id"].nunique()),
        "buying_customers": int(o["customer_id"].nunique()),
        "aov": float(o["revenue"].mean()) if len(o) else 0.0,
        "sessions": int(len(df)),
        "conversion_pct": len(o) * 100 / len(df) if len(df) else 0.0,
        "cart_abandonment_pct": float(df["cart_abandoned"].sum()) * 100 / carts if carts else 0.0,
    }


def monthly_summary(df: pd.DataFrame) -> pd.DataFrame:
    d = df.assign(month=df["visit_date"].dt.to_period("M").astype(str))
    m = d.groupby("month").agg(sessions=("session_id", "count"), orders=("purchased", "sum"),
                               revenue=("revenue", "sum")).reset_index()
    m["conversion_pct"] = m["orders"] * 100 / m["sessions"]
    m["mom_growth_pct"] = m["revenue"].pct_change().replace([np.inf, -np.inf], np.nan) * 100
    return m


def category_performance(df: pd.DataFrame) -> pd.DataFrame:
    s = df.groupby("category_label").agg(sessions=("session_id", "count")).reset_index()
    o = orders(df).groupby("category_label").agg(orders=("session_id", "count"), units=("quantity", "sum"),
                                                 revenue=("revenue", "sum"), aov=("revenue", "mean")).reset_index()
    out = s.merge(o, on="category_label", how="left").fillna(0)
    out["conversion_pct"] = out["orders"] * 100 / out["sessions"]
    out["revenue_share_pct"] = out["revenue"] * 100 / out["revenue"].sum() if out["revenue"].sum() else 0
    return out.sort_values("revenue", ascending=False).reset_index(drop=True)


def top_products(df: pd.DataFrame, n: int = 10, by: str = "revenue") -> pd.DataFrame:
    p = orders(df).groupby("product_id").agg(orders=("session_id", "count"), units=("quantity", "sum"),
                                             revenue=("revenue", "sum")).reset_index()
    p["product"] = "Product " + p["product_id"].astype(str)
    sort_cols = [by, "product_id"]
    return p.sort_values(sort_cols, ascending=[False, True]).head(n).reset_index(drop=True)


def customer_summary(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("customer_id").agg(sessions=("session_id", "count"), orders=("purchased", "sum"),
                                      revenue=("revenue", "sum")).reset_index()
    g["segment"] = pd.cut(g["orders"], [-1, 0, 1, 3, np.inf], labels=config.SEGMENT_ORDER).astype(str)
    return g


def segment_summary(df: pd.DataFrame) -> pd.DataFrame:
    cs = customer_summary(df)
    s = cs.groupby("segment").agg(customers=("customer_id", "count"), orders=("orders", "sum"),
                                  revenue=("revenue", "sum")).reindex(config.SEGMENT_ORDER).fillna(0).reset_index()
    s["revenue_share_pct"] = s["revenue"] * 100 / s["revenue"].sum() if s["revenue"].sum() else 0
    return s


def purchase_frequency(df: pd.DataFrame) -> pd.DataFrame:
    cs = customer_summary(df)
    f = cs[cs["orders"] > 0]["orders"].value_counts().sort_index().rename_axis("orders_per_customer").reset_index(name="customers")
    f["pct_of_buyers"] = f["customers"] * 100 / f["customers"].sum() if len(f) else 0
    return f


def repeat_stats(df: pd.DataFrame) -> dict:
    cs = customer_summary(df)
    b = cs[cs["orders"] > 0]
    r = b[b["orders"] >= 2]
    tot = b["revenue"].sum()
    return {"buyers": len(b), "repeat": len(r),
            "repeat_rate_pct": len(r) * 100 / len(b) if len(b) else 0.0,
            "repeat_revenue_share_pct": r["revenue"].sum() * 100 / tot if tot else 0.0}


def top_customers(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    o = orders(df).groupby("customer_id").agg(orders=("session_id", "count"), revenue=("revenue", "sum"),
                                              avg_order_value=("revenue", "mean")).reset_index()
    return o.sort_values(["revenue", "customer_id"], ascending=[False, True]).head(n).reset_index(drop=True)


def payment_analysis(df: pd.DataFrame) -> pd.DataFrame:
    p = orders(df).groupby("payment_label").agg(orders=("session_id", "count"), revenue=("revenue", "sum"),
                                                aov=("revenue", "mean")).reset_index()
    p["order_share_pct"] = p["orders"] * 100 / p["orders"].sum() if len(p) else 0
    return p.sort_values("revenue", ascending=False).reset_index(drop=True)


def location_revenue(df: pd.DataFrame) -> pd.DataFrame:
    l = orders(df).groupby("location_label").agg(orders=("session_id", "count"), revenue=("revenue", "sum")).reset_index()
    l = l.sort_values(["revenue", "location_label"], ascending=[False, True]).reset_index(drop=True)
    l["cumulative_share_pct"] = l["revenue"].cumsum() * 100 / l["revenue"].sum() if len(l) else 0
    return l


def discount_analysis(df: pd.DataFrame) -> pd.DataFrame:
    s = df.groupby("discount_percent").agg(sessions=("session_id", "count")).reset_index()
    o = orders(df).groupby("discount_percent").agg(orders=("session_id", "count"), revenue=("revenue", "sum"),
                                                   aov=("revenue", "mean")).reset_index()
    out = s.merge(o, on="discount_percent", how="left").fillna(0)
    out["conversion_pct"] = out["orders"] * 100 / out["sessions"]
    return out


def weekday_revenue(df: pd.DataFrame) -> pd.DataFrame:
    o = orders(df)
    w = o.groupby(o["visit_date"].dt.dayofweek).agg(orders=("session_id", "count"), revenue=("revenue", "sum"))
    w = w.reindex(range(7), fill_value=0)
    w["weekday"] = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    return w.reset_index(drop=True)


def funnel(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({"stage": ["Sessions", "Added to cart", "Purchased"],
                         "count": [len(df), int(df["added_to_cart"].sum()), int(df["purchased"].sum())]})


def generate_insights(df: pd.DataFrame) -> list:
    """Plain-language findings computed from the filtered data. Descriptive only (no causal claims)."""
    o = orders(df)
    if o.empty:
        return ["No orders match the current filters."]
    k, out = kpis(df), []
    out.append(f"{k['orders']:,} orders from {k['buying_customers']:,} buying customers generated revenue of "
               f"{k['revenue']:,.2f} (average order value {k['aov']:,.2f}); {k['conversion_pct']:.1f}% of "
               f"{k['sessions']:,} sessions ended in a purchase.")
    m = monthly_summary(df)
    mo = m[m["orders"] > 0]
    if len(mo) > 1:
        hi, lo = mo.loc[mo["revenue"].idxmax()], mo.loc[mo["revenue"].idxmin()]
        out.append(f"Revenue peaked in {hi['month']} ({hi['revenue']:,.0f}) and was lowest in {lo['month']} ({lo['revenue']:,.0f}).")
        g = m.dropna(subset=["mom_growth_pct"])
        if len(g):
            up, dn = g.loc[g["mom_growth_pct"].idxmax()], g.loc[g["mom_growth_pct"].idxmin()]
            out.append(f"Largest month-over-month rise: {up['month']} ({up['mom_growth_pct']:+.1f}%); "
                       f"largest fall: {dn['month']} ({dn['mom_growth_pct']:+.1f}%).")
    c = category_performance(df)
    c = c[c["revenue"] > 0]
    if len(c):
        top = c.iloc[0]
        out.append(f"{top['category_label']} is the top category with {top['revenue_share_pct']:.1f}% of revenue; "
                   f"the top 3 categories together account for {c['revenue_share_pct'].head(3).sum():.1f}%.")
        best = c.loc[c["conversion_pct"].idxmax()]
        out.append(f"Conversion is highest in {best['category_label']} ({best['conversion_pct']:.1f}%) versus "
                   f"{k['conversion_pct']:.1f}% overall.")
    r = repeat_stats(df)
    out.append(f"{r['repeat_rate_pct']:.1f}% of buying customers ordered more than once and they account for "
               f"{r['repeat_revenue_share_pct']:.1f}% of customer revenue.")
    cs = customer_summary(df)
    b = cs[cs["orders"] > 0].sort_values("revenue", ascending=False)
    top_n = max(1, int(np.ceil(len(b) * 0.10)))
    out.append(f"The top 10% of buying customers ({top_n:,}) generate {b['revenue'].head(top_n).sum() * 100 / b['revenue'].sum():.1f}% of revenue.")
    if k["cart_abandonment_pct"]:
        out.append(f"{k['cart_abandonment_pct']:.1f}% of sessions that added an item to the cart did not purchase.")
    p = payment_analysis(df)
    if len(p):
        out.append(f"{p.iloc[0]['payment_label']} brings the most revenue ({p.iloc[0]['revenue'] * 100 / p['revenue'].sum():.1f}% of the total).")
    loc = location_revenue(df)
    if len(loc):
        out.append(f"Orders come from {len(loc)} location codes; the top 10 account for "
                   f"{loc['revenue'].head(10).sum() * 100 / loc['revenue'].sum():.1f}% of revenue.")
    d = discount_analysis(df)
    nd, dd = o[o["discount_percent"] == 0], o[o["discount_percent"] > 0]
    if len(nd) and len(dd):
        out.append(f"{len(dd) * 100 / len(o):.1f}% of orders used a discount; their average order value is "
                   f"{dd['revenue'].mean():,.2f} versus {nd['revenue'].mean():,.2f} without a discount.")
    tp = top_products(df, 1)
    if len(tp):
        out.append(f"{tp.iloc[0]['product']} is the top product by revenue ({tp.iloc[0]['revenue']:,.0f} from {int(tp.iloc[0]['orders'])} orders).")
    return out


def save_static_charts(df: pd.DataFrame, out_dir=config.ASSETS_DIR) -> list:
    """Matplotlib/Seaborn charts saved as PNG (used in the README)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import seaborn as sns

    sns.set_theme(style="whitegrid", palette="Blues_r")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []

    def done(fig, name):
        p = out_dir / name
        fig.tight_layout(); fig.savefig(p, dpi=130); plt.close(fig); paths.append(p)

    m = monthly_summary(df)
    fig, ax = plt.subplots(figsize=(9, 4))
    sns.lineplot(data=m, x="month", y="revenue", marker="o", color="#1F5FBF", ax=ax)
    ax.set_title("Monthly revenue"); ax.set_xlabel(""); ax.tick_params(axis="x", rotation=45)
    done(fig, "monthly_revenue.png")

    c = category_performance(df)
    fig, ax = plt.subplots(figsize=(8, 4))
    sns.barplot(data=c, x="revenue", y="category_label", color="#1F5FBF", ax=ax)
    ax.set_title("Revenue by category"); ax.set_ylabel("")
    done(fig, "category_revenue.png")

    s = segment_summary(df)
    fig, ax = plt.subplots(figsize=(7, 4))
    sns.barplot(data=s, x="segment", y="customers", color="#1F5FBF", ax=ax)
    ax.set_title("Customers by segment"); ax.set_xlabel("")
    done(fig, "customer_segments.png")

    f = purchase_frequency(df)
    fig, ax = plt.subplots(figsize=(7, 4))
    sns.barplot(data=f, x="orders_per_customer", y="customers", color="#1F5FBF", ax=ax)
    ax.set_title("Orders per buying customer")
    done(fig, "purchase_frequency.png")
    return paths
