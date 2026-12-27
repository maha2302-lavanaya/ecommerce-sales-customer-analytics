"""Entry point:  streamlit run dashboard/app.py   (Executive Overview + navigation)"""
import plotly.express as px
import streamlit as st

import ui
from src import analysis

st.set_page_config(page_title="E-Commerce Analytics", page_icon=":material/analytics:", layout="wide")
ui.inject_css()


def overview():
    df = ui.get_data()
    ui.page_header("Executive Overview", "E-Commerce Sales & Customer Intelligence Analytics - live from MySQL")
    ui.kpi_row(df)
    st.write("")
    a, b = st.columns([3, 2])
    m = analysis.monthly_summary(df)
    with a, st.container(border=True):
        fig = px.area(m, x="month", y="revenue", markers=True, title="Monthly revenue trend")
        st.plotly_chart(ui.style(fig))
    with b, st.container(border=True):
        c = analysis.category_performance(df)
        fig = px.bar(c, x="revenue", y="category_label", orientation="h", title="Sales by category")
        fig.update_yaxes(categoryorder="total ascending", title="")
        st.plotly_chart(ui.style(fig))
    c1, c2, c3 = st.columns(3)
    with c1, st.container(border=True):
        s = analysis.segment_summary(df)
        fig = px.pie(s, names="segment", values="customers", hole=0.55, title="Customer segmentation")
        st.plotly_chart(ui.style(fig, 340))
    with c2, st.container(border=True):
        p = analysis.payment_analysis(df)
        fig = px.pie(p, names="payment_label", values="revenue", hole=0.55, title="Revenue by payment method")
        st.plotly_chart(ui.style(fig, 340))
    with c3, st.container(border=True):
        loc = analysis.location_revenue(df).head(10)
        fig = px.bar(loc, x="revenue", y="location_label", orientation="h", title="Top 10 locations by revenue")
        fig.update_yaxes(categoryorder="total ascending", title="")
        st.plotly_chart(ui.style(fig, 340))


pages = [
    st.Page(overview, title="Executive Overview", icon=":material/dashboard:", default=True),
    st.Page("pages/1_Sales_Analytics.py", title="Sales Analytics", icon=":material/trending_up:"),
    st.Page("pages/2_Customer_Intelligence.py", title="Customer Intelligence", icon=":material/groups:"),
    st.Page("pages/3_Product_Analytics.py", title="Product Analytics", icon=":material/inventory_2:"),
    st.Page("pages/4_Business_Insights.py", title="Business Insights", icon=":material/lightbulb:"),
]
nav = st.navigation(pages,expanded=True)
try:
    ui.render_filters()
except Exception as exc:  # noqa: BLE001
    ui.db_error(exc)
nav.run()
