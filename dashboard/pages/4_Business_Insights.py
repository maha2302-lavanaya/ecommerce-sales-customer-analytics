import streamlit as st

import ui
from src import analysis

df = ui.get_data()
ui.page_header("Business Insights", "Generated from the filtered MySQL data - they update with the filters")
ui.kpi_row(df)
st.write("")
for text in analysis.generate_insights(df):
    st.markdown(f'<div class="insight">{text}</div>', unsafe_allow_html=True)
with st.expander("About the data"):
    st.markdown(
        "- Each purchased session is one order; revenue = unit price x quantity - discount amount.\n"
        "- Category, payment and location values are numeric codes. No data dictionary was provided, so neutral labels are used.\n"
        "- No currency is specified in the dataset, so amounts are shown without a currency symbol.\n"
        "- Insights are descriptive: they report patterns in the data, not causes.")
