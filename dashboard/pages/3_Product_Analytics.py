import plotly.express as px
import streamlit as st

import ui
from src import analysis

df = ui.get_data()
ui.page_header("Product Analytics", "Category performance and best-selling products")
ui.kpi_row(df)
st.write("")
c = analysis.category_performance(df)

a, b = st.columns(2)
with a, st.container(border=True):
    fig = px.bar(c, x="category_label", y="revenue", title="Revenue by category")
    st.plotly_chart(ui.style(fig))
with b, st.container(border=True):
    fig = px.bar(c, x="category_label", y="conversion_pct", title="Conversion rate by category (%)")
    st.plotly_chart(ui.style(fig))

a, b = st.columns(2)
with a, st.container(border=True):
    t = analysis.top_products(df, 10, by="revenue")
    fig = px.bar(t, x="revenue", y="product", orientation="h", title="Top 10 products by revenue")
    fig.update_yaxes(categoryorder="total ascending", title="")
    st.plotly_chart(ui.style(fig))
with b, st.container(border=True):
    t = analysis.top_products(df, 10, by="units")
    fig = px.bar(t, x="units", y="product", orientation="h", title="Top 10 best-selling products (units)")
    fig.update_yaxes(categoryorder="total ascending", title="")
    st.plotly_chart(ui.style(fig))

with st.container(border=True):
    st.markdown("**Category performance**")
    st.dataframe(c.round(2), hide_index=True)
    st.caption("A product_id appears under several category codes in this dataset, so products are not assigned to one category.")
