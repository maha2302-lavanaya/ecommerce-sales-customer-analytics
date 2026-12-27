import plotly.express as px
import streamlit as st

import ui
from src import analysis

df = ui.get_data()
ui.page_header("Customer Intelligence", "Segmentation, repeat purchase behaviour and top customers")
ui.kpi_row(df)
st.write("")
r = analysis.repeat_stats(df)
cols = st.columns(3)
ui.kpi_card(cols[0], "Repeat customers", f"{r['repeat']:,}", f"of {r['buyers']:,} buying customers")
ui.kpi_card(cols[1], "Repeat rate", f"{r['repeat_rate_pct']:.1f}%", "buyers with 2+ orders")
ui.kpi_card(cols[2], "Repeat revenue share", f"{r['repeat_revenue_share_pct']:.1f}%", "of customer revenue")
st.write("")

s = analysis.segment_summary(df)
a, b = st.columns(2)
with a, st.container(border=True):
    fig = px.bar(s, x="segment", y="customers", title="Customers by segment")
    st.plotly_chart(ui.style(fig))
with b, st.container(border=True):
    fig = px.pie(s[s["revenue"] > 0], names="segment", values="revenue", hole=0.55, title="Revenue share by segment")
    st.plotly_chart(ui.style(fig))
st.caption("Segments by number of orders: No purchase = 0, One-time buyer = 1, Repeat buyer = 2-3, Loyal buyer = 4+.")

a, b = st.columns(2)
with a, st.container(border=True):
    f = analysis.purchase_frequency(df)
    fig = px.bar(f, x="orders_per_customer", y="customers", title="Purchase frequency (orders per buying customer)")
    st.plotly_chart(ui.style(fig))
with b, st.container(border=True):
    st.markdown("**Segment summary**")
    st.dataframe(s.round(2), hide_index=True)

with st.container(border=True):
    st.markdown("**Top 10 customers by revenue**")
    st.dataframe(analysis.top_customers(df).round(2), hide_index=True)
