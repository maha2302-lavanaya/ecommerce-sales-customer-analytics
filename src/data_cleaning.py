"""Load, validate and clean Ecommerce.csv, and build the dimension tables."""
import pandas as pd

from src import config

RENAME = {"product_category": "category_code", "payment_method": "payment_code", "location": "location_code"}
# Redundant with visit_date (verified identical in clean), so they are not stored.
DERIVED = ["visit_day", "visit_month", "visit_weekday"]

SESSION_COLUMNS = [
    "session_id", "customer_id", "visit_date", "device_type", "user_type", "marketing_channel",
    "product_id", "category_code", "location_code", "payment_code", "unit_price", "quantity",
    "discount_percent", "discount_amount", "revenue", "pages_viewed", "time_on_site_sec",
    "added_to_cart", "purchased", "cart_abandoned", "rating", "review_text", "review_helpful_votes",
    "visit_season", "session_duration_bucket", "revenue_normalized",
]


def load_raw(path=config.DATA_PATH) -> pd.DataFrame:
    return pd.read_csv(path)


def validate(df: pd.DataFrame) -> dict:
    """Quality report computed from the raw file."""
    p = df[df["purchased"] == 1]
    return {
        "rows": len(df),
        "columns": df.shape[1],
        "missing_values": int(df.isna().sum().sum()),
        "duplicate_rows": int(df.duplicated().sum()),
        "unique_customers": int(df["customer_id"].nunique()),
        "unique_sessions": int(df["session_id"].nunique()),
        "purchased_sessions": int(p.shape[0]),
        "total_revenue": round(float(df["revenue"].sum()), 2),
        "revenue_in_non_purchased_sessions": float(df.loc[df["purchased"] == 0, "revenue"].sum()),
        "max_revenue_formula_error": float(
            (p["unit_price"] * p["quantity"] - p["discount_amount"] - p["revenue"]).abs().max()
        ),
    }


def clean(df: pd.DataFrame) -> pd.DataFrame:
    out = df.drop_duplicates().copy()
    out["visit_date"] = pd.to_datetime(out["visit_date"], format="%d-%m-%Y")
    if (out["visit_date"].dt.month != out["visit_month"]).any() or (out["visit_date"].dt.day != out["visit_day"]).any():
        raise ValueError("visit_day / visit_month disagree with visit_date")
    if (out["visit_date"].dt.weekday != out["visit_weekday"]).any():
        raise ValueError("visit_weekday disagrees with visit_date")
    out = out.rename(columns=RENAME).drop(columns=DERIVED)
    return out[SESSION_COLUMNS].reset_index(drop=True)


def build_dimensions(df: pd.DataFrame) -> dict:
    """Lookup tables. Labels are neutral because no data dictionary exists."""
    def dim(col, name_col, prefix):
        d = pd.DataFrame({col: sorted(df[col].unique())})
        d[name_col] = d[col].map(lambda c: config.label(prefix, c))
        return d

    return {
        "customers": pd.DataFrame({"customer_id": sorted(df["customer_id"].unique())}),
        "products": pd.DataFrame({"product_id": sorted(df["product_id"].unique())}),
        "categories": dim("category_code", "category_label", "Category"),
        "payment_methods": dim("payment_code", "payment_label", "Payment Method"),
        "locations": dim("location_code", "location_label", "Location"),
    }


def with_labels(df: pd.DataFrame) -> pd.DataFrame:
    """Same shape the dashboard gets from MySQL (sessions JOIN dimension labels)."""
    out = df.copy()
    out["category_label"] = out["category_code"].map(lambda c: config.label("Category", c))
    out["payment_label"] = out["payment_code"].map(lambda c: config.label("Payment Method", c))
    out["location_label"] = out["location_code"].map(lambda c: config.label("Location", c))
    return out
