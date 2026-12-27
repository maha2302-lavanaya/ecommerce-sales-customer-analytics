import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import ui
from src import analysis

df = ui.get_data()
ui.page_header("Sales Analytics", "Revenue trends, growth, conversion, payments and locations")
ui.kpi_row(df)
st.write("")
m = analysis.monthly_summary(df)

a, b = st.columns(2)
with a, st.container(border=True):
    fig = px.bar(m, x="month", y="revenue", title="Monthly revenue")
    st.plotly_chart(ui.style(fig))
with b, st.container(border=True):
    g = m.dropna(subset=["mom_growth_pct"])
    fig = px.bar(g, x="month", y="mom_growth_pct", title="Month-over-month growth (%)")
    fig.update_traces(marker_color=[ui.BLUE if v >= 0 else "#C0392B" for v in g["mom_growth_pct"]])
    st.plotly_chart(ui.style(fig))

a, b = st.columns(2)
with a, st.container(border=True):
    fig = px.line(m, x="month", y="conversion_pct", markers=True, title="Monthly conversion rate (%)")
    st.plotly_chart(ui.style(fig))
with b, st.container(border=True):
    f = analysis.funnel(df)
    fig = go.Figure(go.Funnel(y=f["stage"], x=f["count"], marker=dict(color=ui.BLUES[:3])))
    fig.update_layout(title="Session funnel")
    st.plotly_chart(ui.style(fig))

a, b = st.columns(2)
with a, st.container(border=True):
    w = analysis.weekday_revenue(df)
    fig = px.bar(w, x="weekday", y="revenue", title="Revenue by weekday")
    st.plotly_chart(ui.style(fig))
with b, st.container(border=True):
    d = analysis.discount_analysis(df)
    d["discount"] = d["discount_percent"].astype(str) + "%"
    fig = px.bar(d, x="discount", y="conversion_pct", title="Conversion rate by discount level (%)")
    st.plotly_chart(ui.style(fig))

a, b = st.columns(2)
with a, st.container(border=True):
    p = analysis.payment_analysis(df)
    fig = px.bar(p, x="payment_label", y="revenue", title="Revenue by payment method")
    st.plotly_chart(ui.style(fig))
    st.dataframe(p.round(2), hide_index=True)
with b, st.container(border=True):
    loc = analysis.location_revenue(df)
    fig = px.bar(loc.head(15), x="location_label", y="revenue", title="Top 15 locations by revenue")
    st.plotly_chart(ui.style(fig))
    st.caption("Locations are numeric codes without geography in the dataset, so no map is drawn.")
