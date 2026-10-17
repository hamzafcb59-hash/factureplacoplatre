import streamlit as st

from core import params as params_mod
from core.i18n import t

st.title(f":material/settings: {t('param_t')}")
st.caption(t("param_caption"))

std = st.session_state.standards

c1, c2 = st.columns(2)

with c1:
    with st.container(border=True):
        st.subheader(t("grp_plaque"), divider="rainbow")
        plaque_surface = st.number_input(
            t("plaque_surface"), min_value=0.5, step=0.1, value=float(std["plaque_surface"]), format="%.2f"
        )
    with st.container(border=True):
        st.subheader(t("grp_fourrure"), divider="rainbow")
        fourrure_esp = st.number_input(
            t("fourrure_esp"), min_value=0.2, step=0.05, value=float(std["fourrure_espacement"]), format="%.2f"
        )
        susp_esp = st.number_input(
            t("susp_esp"), min_value=0.3, step=0.05, value=float(std["suspension_espacement"]), format="%.2f"
        )
        croux_pp = st.number_input(
            t("croux_pp"), min_value=0, max_value=10, step=1, value=int(std["croux_par_point"])
        )
        rendille_pp = st.number_input(
            t("rendille_pp"), min_value=0, max_value=10, step=1, value=int(std["rendille_par_point"])
        )
    with st.container(border=True):
        st.subheader(t("grp_couloir"), divider="rainbow")
        ray_barre = st.number_input(
            t("ray_barre"), min_value=1.0, step=0.1, value=float(std["ray_barre"]), format="%.2f"
        )
        montant_barre = st.number_input(
            t("montant_barre"), min_value=1.0, step=0.1, value=float(std["montant_barre"]), format="%.2f"
        )
        montant_esp = st.number_input(
            t("montant_esp"), min_value=0.2, step=0.05, value=float(std["montant_espacement"]), format="%.2f"
        )

with c2:
    with st.container(border=True):
        st.subheader(t("grp_corniere"), divider="rainbow")
        corniere_barre = st.number_input(
            t("corniere_barre"), min_value=1.0, step=0.1, value=float(std["corniere_barre"]), format="%.2f"
        )
        frapper_esp = st.number_input(
            t("frapper_esp"), min_value=0.1, step=0.05, value=float(std["cheville_frapper_espacement"]), format="%.2f"
        )
    with st.container(border=True):
        st.subheader(t("grp_finition"), divider="rainbow")
        vis_par_m2 = st.number_input(
            t("vis_par_m2"), min_value=0.0, step=0.5, value=float(std["vis_par_m2"]), format="%.2f"
        )
        vis_par_boite = st.number_input(
            t("vis_par_boite"), min_value=1.0, step=10.0, value=float(std["vis_par_boite"]), format="%.0f"
        )
        bande_par_m2 = st.number_input(
            t("bande_par_m2"), min_value=0.0, step=0.1, value=float(std["bande_par_m2"]), format="%.2f"
        )
        bande_rouleau = st.number_input(
            t("bande_rouleau"), min_value=1.0, step=5.0, value=float(std["bande_rouleau_ml"]), format="%.0f"
        )
        enduit_couvert = st.number_input(
            t("enduit_couvert"), min_value=1.0, step=1.0, value=float(std["enduit_couverture_m2"]), format="%.1f"
        )
    with st.container(border=True):
        st.subheader(t("grp_societe"), divider="rainbow")
        entreprise = st.text_input(t("entreprise"), value=std.get("entreprise", ""))
        telephone = st.text_input(t("telephone"), value=std.get("telephone", ""))
        devise = st.text_input(t("devise"), value=std.get("devise", "دج"))

with st.container(horizontal=True, horizontal_alignment="right"):
    if st.button(t("save_params"), type="primary", icon=":material/save:"):
        st.session_state.standards = {
            "plaque_surface": float(plaque_surface),
            "fourrure_espacement": float(fourrure_esp),
            "suspension_espacement": float(susp_esp),
            "croux_par_point": int(croux_pp),
            "rendille_par_point": int(rendille_pp),
            "corniere_barre": float(corniere_barre),
            "cheville_frapper_espacement": float(frapper_esp),
            "ray_barre": float(ray_barre),
            "montant_barre": float(montant_barre),
            "montant_espacement": float(montant_esp),
            "vis_par_m2": float(vis_par_m2),
            "vis_par_boite": float(vis_par_boite),
            "bande_par_m2": float(bande_par_m2),
            "bande_rouleau_ml": float(bande_rouleau),
            "enduit_couverture_m2": float(enduit_couvert),
            "entreprise": entreprise.strip(),
            "telephone": telephone.strip(),
            "devise": devise.strip() or "دج",
        }
        params_mod.save_standards(st.session_state.standards)
        st.toast(t("params_saved"))
    if st.button(t("reset_params"), icon=":material/undo:"):
        st.session_state.standards = dict(params_mod.DEFAULT_STANDARDS)
        params_mod.save_standards(st.session_state.standards)
        st.rerun()
