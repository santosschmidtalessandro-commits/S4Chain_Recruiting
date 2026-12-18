"""Demo interface for the platform API: python -m streamlit run demo/app.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from demo.ui import show_flash
from demo.views import tenders

st.set_page_config(page_title="SAP Business Platform", layout="wide")
show_flash()

st.navigation(
    [
        st.Page(tenders.page, title="Tenders", url_path="tenders", default=True),
    ]
).run()
