import streamlit as st

from core import catalog
from core.i18n import t

st.title(f":material/sell: {t('matieres_t')}")
st.caption(t("matieres_caption"))

df = st.session_state.materiels_df

edited = st.data_editor(
    df,
    key="editor_matieres",
    num_rows="dynamic",
    hide_index=True,
    column_config={
        "code": st.column_config.TextColumn(t("pdf_col_num"), help="code interne / رمز داخلي"),
        "nom": st.column_config.TextColumn(t("col_designation"), width="large"),
        "unite": st.column_config.TextColumn(t("col_unite")),
        "prix": st.column_config.NumberColumn(t("col_prix"), min_value=0.0, step=1.0, format="%.2f"),
    },
)

st.caption(t("default_prices_note"))

with st.container(horizontal=True, horizontal_alignment="right"):
    if st.button(t("save_prices"), type="primary", icon=":material/save:"):
        st.session_state.materiels_df = edited.copy()
        catalog.save_materials(edited)
        st.toast(t("prices_saved"))
    if st.button(t("reset_prices"), icon=":material/undo:"):
        st.session_state.materiels_df = catalog.default_dataframe()
        catalog.save_materials(st.session_state.materiels_df)
        if "editor_matieres" in st.session_state:
            del st.session_state["editor_matieres"]
        st.toast(t("prices_reset"))
        st.rerun()
