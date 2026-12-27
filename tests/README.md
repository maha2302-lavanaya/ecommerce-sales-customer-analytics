# E-Commerce Sales & Customer Intelligence Analytics

An end-to-end analytics project: a **MySQL** database, **SQL** analysis, reusable **Python/Pandas** modules and a multi-page **Streamlit + Plotly** dashboard, built on 25,000 website sessions from 2024.

## Business problem
An online store wants to know where revenue comes from, how well sessions convert into orders, which customers return, and which categories, payment methods and locations matter most - in one place, from one trusted data source.

## Objectives
- Load the raw session log into a clean relational model without inventing structure the data does not have.
- Answer core sales, customer and product questions in SQL.
- Serve every dashboard KPI, chart, table and insight directly from MySQL.

## Technology stack
Python, Pandas, NumPy, Matplotlib, Seaborn, MySQL 8.0+, mysql-connector-python, Streamlit, Plotly, python-dotenv.

## Dataset facts (verified by `tests/verify_project.py`)
25,000 sessions, 29 columns, 8,442 customers, 5,616 purchased sessions (= orders), revenue 10,116,169.06 (no currency is specified), 1 Jan - 30 Dec 2024, no missing values or duplicates. Revenue = unit_price x quantity - discount_amount for purchased sessions; non-purchased sessions have zero revenue.

**Labels:** category, payment and location values are numeric codes and no data dictionary exists, so they are shown as neutral labels (`Category 3`, `Payment Method 2`, `Location 46`). Replace the label text in the lookup tables if you obtain a dictionary.

## Database architecture
```
customers(customer_id PK)        categories(category_code PK, label)
products(product_id PK)          payment_methods(payment_code PK, label)
locations(location_code PK, label)
              \   |   |   |   /
             sessions(session_id PK, FKs to all five, plus the session facts)
orders  = VIEW of sessions WHERE purchased = 1
```
Relationships are limited to what the data supports. Checked on the file: a `product_id` appears under all 8 category codes with many prices, and a customer appears with several locations/user types - so **products have no category FK**, and location/user type stay on the session. `visit_day/month/weekday` equal values derived from `visit_date`, so they are not stored. Extra views: `customer_summary`, `monthly_revenue`.

## SQL analysis (`sql/data_analysis.sql`)
16 queries using JOINs, GROUP BY, CTEs, CASE WHEN, subqueries and window functions (LAG, RANK, SUM OVER): revenue, orders, customers, AOV, monthly revenue, MoM growth, top 10 customers, best-selling products, category performance, repeat customers, purchase frequency, payment analysis, location revenue, conversion rate, customer segmentation, monthly conversion.

## Dashboard features
Five pages (Executive Overview, Sales Analytics, Customer Intelligence, Product Analytics, Business Insights), sidebar filters for date range, category, location and payment method, KPI cards, and Plotly charts. Locations are codes without geography, so they are shown as ranked bars, not a map.

## Installation
1. Install Python 3.10+ and **MySQL 8.0+** (window functions and CHECK constraints need 8.0).
2. `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and set `DB_USER` and `DB_PASSWORD` (and `DB_HOST`/`DB_PORT` if not default).
4. Create and load the database (once): `python -m src.database` (use `python -m src.database --check` to test the connection first).
5. Launch: `streamlit run dashboard/app.py`

Verify without MySQL: `python tests/verify_project.py`

## Screenshots
Static Matplotlib/Seaborn charts generated from the data are in `assets/`. Add dashboard screenshots here after you run it:
`assets/dashboard_overview.png`, `assets/dashboard_sales.png`.

![Monthly revenue](assets/monthly_revenue.png)
![Revenue by category](assets/category_revenue.png)

## Business insights (computed from the full dataset; the dashboard regenerates them for any filter)
- 5,616 orders from 4,176 buying customers; average order value 1,801.31; 22.5% of sessions convert.
- Revenue peaked in 2024-08 (917,973), lowest in 2024-11 (771,484); biggest MoM rise 2024-08 (+15.1%), biggest fall 2024-02 (-11.2%).
- Category 2 is the top category (20.1% of revenue); the top 3 categories hold 56.3%. Category 6 has the highest conversion (24.7%).
- 27.8% of buyers ordered more than once and generate 45.6% of customer revenue; the top 10% of buyers generate 28.8%.
- 65.2% of sessions that added to cart did not purchase.
- Revenue is spread across 225 location codes; the top 10 account for 7.0%.
- 60.2% of orders used a discount; discounted orders average 1,675.04 vs 1,992.34 without (descriptive, not causal).

## Future improvements
Obtain a data dictionary for real labels; add a customer lifetime value and cohort page; add automated MySQL integration tests in CI; cache layer or aggregated views for larger data; deploy on Streamlit Community Cloud with managed MySQL.
