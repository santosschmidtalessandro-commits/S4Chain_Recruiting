"""Demo interface for the platform API: python -m streamlit run demo/app.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st

from demo import api
from demo.ui import show_flash
from demo.views import changelog, freelancers, kpis, overview, privacy, recruiting, tenders

st.set_page_config(page_title="SAP Business Platform", layout="wide")


def sign_in_page() -> None:
    st.title("SAP Business Platform")
    with st.form("sign-in"):
        username = st.text_input("User name")
        password = st.text_input("Password", type="password")
        if st.form_submit_button("Sign in", type="primary"):
            try:
                st.session_state.token = api.sign_in(username, password)
                me = api.get("/auth/me")
            except api.ApiError as error:
                st.session_state.pop("token", None)
                st.error(str(error))
            else:
                st.session_state.username, st.session_state.role = me["username"], me["role"]
                st.rerun()


if "token" not in st.session_state:
    sign_in_page()
    st.stop()

show_flash()

with st.sidebar:
    st.caption(f"Signed in as {st.session_state.username}")
    if st.button("Sign out"):
        st.session_state.clear()
        st.rerun()

st.navigation(
    [
        st.Page(overview.page, title="Overview", url_path="overview", default=True),
        st.Page(kpis.page, title="KPIs", url_path="kpis"),
        st.Page(tenders.page, title="Tenders", url_path="tenders"),
        st.Page(freelancers.page, title="Freelancers", url_path="freelancers"),
        st.Page(recruiting.page, title="Recruiting", url_path="recruiting"),
        st.Page(privacy.page, title="Data protection", url_path="data-protection"),
        st.Page(changelog.page, title="Change log", url_path="change-log"),
    ]
).run()
