"""Offline verification (no MySQL needed). Run from the project root:  python tests/verify_project.py

1. Compiles every .py file.
2. Checks the dataset against the documented facts.
3. Checks analysis.py calculations.
4. Runs sql/data_analysis.sql in an in-memory SQLite database as a LOGIC check and compares it with pandas.
   SQLite is not MySQL: this validates query logic, not MySQL syntax or the MySQL schema (use the MySQL check for that).
"""
import py_compile
import re
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from src import analysis, data_cleaning  # noqa: E402

failures = []


def check(name, cond, detail=""):
    print(("PASS  " if cond else "FAIL  ") + name + (f"  {detail}" if detail and not cond else ""))
    if not cond:
        failures.append(name)


# 1. compile
for f in sorted(ROOT.rglob("*.py")):
    try:
        py_compile.compile(str(f), doraise=True)
        check(f"compile {f.relative_to(ROOT)}", True)
    except py_compile.PyCompileError as e:
        check(f"compile {f.relative_to(ROOT)}", False, str(e))

# 2. data facts
raw = data_cleaning.load_raw()
rep = data_cleaning.validate(raw)
check("25,000 rows / 29 columns", rep["rows"] == 25000 and rep["columns"] == 29)
check("8,442 unique customers", rep["unique_customers"] == 8442)
check("5,616 purchased sessions", rep["purchased_sessions"] == 5616)
check("total revenue 10,116,169.06", abs(rep["total_revenue"] - 10116169.06) < 0.01, str(rep["total_revenue"]))
check("no missing / duplicates", rep["missing_values"] == 0 and rep["duplicate_rows"] == 0)
check("revenue = price*qty - discount (purchased)", rep["max_revenue_formula_error"] < 0.011)
check("non-purchased sessions have 0 revenue", rep["revenue_in_non_purchased_sessions"] == 0)
df = data_cleaning.with_labels(data_cleaning.clean(raw))
dims = data_cleaning.build_dimensions(df)
check("date range within 2024", df.visit_date.min().year == 2024 and df.visit_date.max().year == 2024)

# 3. analysis
k = analysis.kpis(df)
check("kpi orders", k["orders"] == 5616)
check("kpi AOV", abs(k["aov"] - 10116169.06 / 5616) < 1e-6)
check("kpi conversion", abs(k["conversion_pct"] - 5616 * 100 / 25000) < 1e-9)
check("monthly revenue sums to total", abs(analysis.monthly_summary(df)["revenue"].sum() - k["revenue"]) < 0.01)
check("category revenue sums to total", abs(analysis.category_performance(df)["revenue"].sum() - k["revenue"]) < 0.01)
check("payment revenue sums to total", abs(analysis.payment_analysis(df)["revenue"].sum() - k["revenue"]) < 0.01)
check("segment customers sum to all customers", analysis.segment_summary(df)["customers"].sum() == 8442)
check("empty-filter safety", analysis.generate_insights(df.iloc[0:0]) == ["No orders match the current filters."])

# 4. SQL logic check in SQLite
con = sqlite3.connect(":memory:")
con.create_function("DATE_FORMAT", 2, lambda d, f: datetime.strptime(d, "%Y-%m-%d").strftime(f) if d else None)
for name, frame in dims.items():
    frame.to_sql(name, con, index=False)
s = data_cleaning.clean(raw)
s["visit_date"] = s["visit_date"].dt.strftime("%Y-%m-%d")
s.to_sql("sessions", con, index=False)
views = re.sub(r"--[^\n]*", "", (ROOT / "sql/views.sql").read_text())
views = views.replace("USE ecommerce_db;", "").replace("CREATE OR REPLACE VIEW", "CREATE VIEW")
for stmt in [x.strip() for x in views.split(";") if x.strip()]:
    con.execute(stmt)

text = (ROOT / "sql/data_analysis.sql").read_text()
blocks = re.split(r"^-- (Q\d+): (.*)$", text, flags=re.M)
res = {}
for i in range(1, len(blocks), 3):
    qid, sql = blocks[i], re.sub(r"--[^\n]*", "", blocks[i + 2]).replace("USE ecommerce_db;", "").strip().rstrip(";")
    try:
        res[qid] = pd.read_sql(sql, con)
        check(f"SQL {qid} executes ({len(res[qid])} rows)", len(res[qid]) > 0)
    except Exception as e:  # noqa: BLE001
        check(f"SQL {qid} executes", False, str(e))

def close(a, b, tol=0.02):
    return abs(float(a) - float(b)) <= tol

try:
    check("SQL Q01 revenue = pandas", close(res["Q01"].iloc[0, 0], k["revenue"]))
    check("SQL Q02 orders = pandas", int(res["Q02"].iloc[0, 0]) == k["orders"])
    check("SQL Q03 customers = pandas", int(res["Q03"].iloc[0, 0]) == k["customers"] and int(res["Q03"].iloc[0, 1]) == k["buying_customers"])
    check("SQL Q04 AOV = pandas", close(res["Q04"].iloc[0, 0], k["aov"]))
    m = analysis.monthly_summary(df)
    check("SQL Q05 monthly revenue = pandas", all(close(a, b) for a, b in zip(res["Q05"]["revenue"], m["revenue"])))
    check("SQL Q06 MoM = pandas", all(close(a, b, 0.02) for a, b in zip(res["Q06"]["mom_growth_pct"].dropna(), m["mom_growth_pct"].dropna())))
    t = analysis.top_customers(df)
    check("SQL Q07 top customers = pandas", list(res["Q07"]["customer_id"]) == list(t["customer_id"]))
    tp = analysis.top_products(df, 10, by="units")
    check("SQL Q08 best-selling products = pandas", list(res["Q08"]["product_id"]) == list(tp["product_id"]))
    c = analysis.category_performance(df)
    check("SQL Q09 categories = pandas", all(close(a, b) for a, b in zip(res["Q09"]["revenue"], c["revenue"])))
    check("SQL Q09 conversion = pandas", all(close(a, b) for a, b in zip(res["Q09"]["conversion_rate_pct"], c["conversion_pct"])))
    r = analysis.repeat_stats(df)
    check("SQL Q10 repeat = pandas", int(res["Q10"]["repeat_customers"][0]) == r["repeat"] and close(res["Q10"]["repeat_rate_pct"][0], r["repeat_rate_pct"]))
    f = analysis.purchase_frequency(df)
    check("SQL Q11 frequency = pandas", list(res["Q11"]["customers"]) == list(f["customers"]))
    p = analysis.payment_analysis(df)
    check("SQL Q12 payments = pandas", all(close(a, b) for a, b in zip(res["Q12"]["revenue"], p["revenue"])))
    l = analysis.location_revenue(df)
    check("SQL Q13 locations = pandas", all(close(a, b) for a, b in zip(res["Q13"]["revenue"], l["revenue"].head(15))))
    check("SQL Q14 conversion = pandas", close(res["Q14"]["conversion_rate_pct"][0], k["conversion_pct"]) and close(res["Q14"]["cart_abandonment_rate_pct"][0], k["cart_abandonment_pct"]))
    sg = analysis.segment_summary(df)
    check("SQL Q15 segments = pandas", list(res["Q15"]["customers"]) == list(sg["customers"].astype(int)) and all(close(a, b) for a, b in zip(res["Q15"]["revenue"], sg["revenue"])))
    check("SQL Q16 monthly conversion = pandas", all(close(a, b) for a, b in zip(res["Q16"]["conversion_rate_pct"], m["conversion_pct"])))
except KeyError as e:
    check(f"SQL comparison (missing result {e})", False)

print("\nFAILED: " + ", ".join(failures) if failures else "\nALL CHECKS PASSED")
sys.exit(1 if failures else 0)
