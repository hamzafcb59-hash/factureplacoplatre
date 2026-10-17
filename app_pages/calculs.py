import uuid

import pandas as pd
import streamlit as st

from core import calcul
from core.i18n import t

st.title(f":material/calculate: {t('calculs_t')}")
st.caption(t("calculs_caption"))

std = st.session_state.standards
infos = st.session_state.materiels_df.set_index("code").to_dict("index")


def lignes_depuis_aplati(plate: dict) -> pd.DataFrame:
    rows = []
    for code, qte in plate.items():
        info = infos.get(code, {})
        rows.append(
            {
                t("col_designation"): info.get("nom", code),
                t("col_unite"): info.get("unite", ""),
                t("lbl_qte"): qte,
            }
        )
    return pd.DataFrame(rows)


tab_piece, tab_couloir = st.tabs([t("tab_piece"), t("tab_couloir")])

with tab_piece:
    k = "piece"
    c1, c2, c3 = st.columns(3)
    nom_p = c1.text_input(t("f_nom"), placeholder=t("f_nom_ph_piece"), key=f"{k}_nom")
    long_p = c2.number_input(t("f_longueur"), min_value=0.0, step=0.1, key=f"{k}_l", format="%.2f")
    larg_p = c3.number_input(t("f_largeur"), min_value=0.0, step=0.1, key=f"{k}_w", format="%.2f")
    c4, c5 = st.columns([2, 1])
    sens_p = c4.segmented_control(
        t("f_sens"),
        options=["longueur", "largeur"],
        format_func=lambda v: t("sens_long") if v == "longueur" else t("sens_large"),
        key=f"{k}_sens",
        default="longueur",
    )
    sec_p = c5.number_input(t("f_securite"), min_value=0.0, max_value=50.0, step=1.0, value=0.0, key=f"{k}_sec")
    st.caption(t("sens_hint"))

    if long_p > 0 and larg_p > 0:
        res = calcul.calculer_piece(long_p, larg_p, sens_p or "longueur", std, sec_p)
        with st.container(border=True):
            st.markdown(f"**{t('preview_t')}**")
            m1, m2, m3, m4 = st.columns(4)
            m1.metric(t("lbl_surface"), f"{res['surface']:.2f} م²")
            m2.metric(t("lbl_perimetre"), f"{res['perimetre']:.2f} م")
            m3.metric(t("lbl_plaques"), res["plaques"])
            m4.metric(t("lbl_cornieres"), res["cornieres"])
            n1, n2, n3, n4 = st.columns(4)
            n1.metric(t("lbl_lignes"), res["lignes_fourrure"])
            n2.metric(t("lbl_points"), res["points_suspension"])
            n3.metric(t("lbl_pts_ligne"), res["points_par_ligne"])
            n4.metric(t("lbl_chevilles"), res["chevilles_frapper"])
            st.dataframe(lignes_depuis_aplati(calcul.aplatir(res)), hide_index=True, width="stretch")

        if st.button(t("add_devis"), type="primary", icon=":material/add:", key=f"{k}_add"):
            st.session_state.devis_items.append(
                {
                    "id": uuid.uuid4().hex,
                    "type": "piece",
                    "nom": nom_p.strip() or f"Pièce {len(st.session_state.devis_items) + 1}",
                    "longueur": float(long_p),
                    "largeur": float(larg_p),
                    "sens": sens_p or "longueur",
                    "securite": float(sec_p),
                }
            )
            st.toast(t("added_ok"))
            st.rerun()
    else:
        st.info(t("sec_error") if (long_p > 0 or larg_p > 0) else "")

with tab_couloir:
    k = "couloir"
    c1, c2, c3 = st.columns(3)
    nom_c = c1.text_input(t("f_nom"), placeholder=t("f_nom_ph_couloir"), key=f"{k}_nom")
    long_c = c2.number_input(t("f_longueur"), min_value=0.0, step=0.1, key=f"{k}_l", format="%.2f")
    larg_c = c3.number_input(t("f_largeur"), min_value=0.0, step=0.1, key=f"{k}_w", format="%.2f")
    sec_c = st.number_input(t("f_securite"), min_value=0.0, max_value=50.0, step=1.0, value=0.0, key=f"{k}_sec")

    if long_c > 0 and larg_c > 0:
        res = calcul.calculer_couloir(long_c, larg_c, std, sec_c)
        with st.container(border=True):
            st.markdown(f"**{t('preview_t')}**")
            m1, m2, m3, m4 = st.columns(4)
            m1.metric(t("lbl_surface"), f"{res['surface']:.2f} م²")
            m2.metric(t("lbl_perimetre"), f"{res['perimetre']:.2f} م")
            m3.metric(t("lbl_plaques"), res["plaques"])
            m4.metric(t("lbl_cornieres"), res["cornieres"])
            n1, n2, n3, n4 = st.columns(4)
            n1.metric(t("lbl_ray"), res["ray"])
            n2.metric(t("lbl_montant"), res["montant"])
            n3.metric(t("lbl_lignes_montant"), res["lignes_montant"])
            n4.metric(t("lbl_chevilles"), res["chevilles_frapper"])
            st.caption(t("lbl_no_susp"))
            st.dataframe(lignes_depuis_aplati(calcul.aplatir(res)), hide_index=True, width="stretch")

        if st.button(t("add_devis"), type="primary", icon=":material/add:", key=f"{k}_add"):
            st.session_state.devis_items.append(
                {
                    "id": uuid.uuid4().hex,
                    "type": "couloir",
                    "nom": nom_c.strip() or f"Couloir {len(st.session_state.devis_items) + 1}",
                    "longueur": float(long_c),
                    "largeur": float(larg_c),
                    "securite": float(sec_c),
                }
            )
            st.toast(t("added_ok"))
            st.rerun()
    else:
        st.info(t("sec_error") if (long_c > 0 or larg_c > 0) else "")

st.divider()
st.subheader(t("devis_list_t"))

items = st.session_state.devis_items
if not items:
    st.info(t("empty_devis"))
else:
    surf_p = surf_c = 0.0
    for it in items:
        if it["type"] == "couloir":
            res = calcul.calculer_couloir(it["longueur"], it["largeur"], std, it.get("securite", 0.0))
            surf_c += res["surface"]
        else:
            res = calcul.calculer_piece(it["longueur"], it["largeur"], it.get("sens", "longueur"), std, it.get("securite", 0.0))
            surf_p += res["surface"]
        type_lab = t("tab_couloir") if it["type"] == "couloir" else t("tab_piece")
        with st.container(border=True):
            h1, h2, h3 = st.columns([6, 2, 1])
            h1.markdown(f"**{it['nom']}** — {it['longueur']:.2f} × {it['largeur']:.2f} م — {type_lab}")
            h2.metric(t("lbl_surface"), f"{res['surface']:.2f}", label_visibility="collapsed")
            if h3.button(t("del_item"), key=f"del_{it['id']}", icon=":material/delete:"):
                st.session_state.devis_items = [x for x in st.session_state.devis_items if x["id"] != it["id"]]
                st.rerun()
            with st.expander(t("lbl_resultats")):
                st.dataframe(lignes_depuis_aplati(calcul.aplatir(res)), hide_index=True, width="stretch")

    st.subheader(t("summary_t"))
    s1, s2, s3, s4 = st.columns(4)
    s1.metric(t("sum_items"), len(items))
    s2.metric(t("sum_surface"), f"{surf_p + surf_c:.2f}")
    s3.metric(t("sum_area_piece"), f"{surf_p:.2f}")
    s4.metric(t("sum_area_couloir"), f"{surf_c:.2f}")
