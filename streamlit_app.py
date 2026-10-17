import sys
from datetime import date
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import catalog, params as params_mod  # noqa: E402
from core.i18n import t  # noqa: E402

st.set_page_config(
    page_title="Placoplatre BA13",
    page_icon=":material/domain:",
    layout="wide",
)

st.session_state.setdefault("lang", "ar")
st.session_state.setdefault("lang_label", "العربية")
st.session_state.setdefault("materiels_df", catalog.load_materials())
st.session_state.setdefault("standards", params_mod.load_standards())
st.session_state.setdefault("devis_items", [])
st.session_state.setdefault(
    "facture_meta",
    {"n": f"DEVIS-{date.today():%Y%m%d-%H%M}", "client": "", "chantier": "", "date": str(date.today()), "type": "devis"},
)
st.session_state.setdefault("marge_pct", 10.0)

with st.sidebar:
    st.markdown(f"### :material/settings_suggest: {t('app_title_short')}")
    choice = st.segmented_control(
        t("langue"),
        options=["العربية", "Français"],
        key="lang_label",
    )
    new_lang = "ar" if choice == "العربية" else "fr"
    if new_lang != st.session_state.lang:
        st.session_state.lang = new_lang
        st.rerun()
    st.divider()
    st.caption(
        "📐 " + t("nav_calculs") + " → " + t("nav_facture"),
    )

if st.session_state.lang == "ar":
    st.markdown(
        """
        <style>
        [data-testid="stAppViewContainer"] .main { direction: rtl; }
        [data-testid="stSidebar"] { direction: rtl; }
        [data-testid="stToolbar"] { direction: ltr; }
        </style>
        """,
        unsafe_allow_html=True,
    )

nav = st.navigation(
    [
        st.Page("app_pages/calculs.py", title=t("nav_calculs"), icon=":material/calculate:"),
        st.Page("app_pages/facture.py", title=t("nav_facture"), icon=":material/receipt_long:"),
        st.Page("app_pages/matieres.py", title=t("nav_matieres"), icon=":material/sell:"),
        st.Page("app_pages/parametres.py", title=t("nav_parametres"), icon=":material/settings:"),
    ],
    position="top",
)
nav.run()
