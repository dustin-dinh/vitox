"""Run from the repository root: streamlit run app/main.py."""

import streamlit as st

st.set_page_config(page_title="ViTox", page_icon="💬", layout="wide")
page = st.navigation(
    [
        st.Page("views/analysis.py", title="Phân tích", icon="💬", default=True),
        st.Page("views/results.py", title="Kết quả", icon="📊", url_path="results"),
    ]
)
page.run()
