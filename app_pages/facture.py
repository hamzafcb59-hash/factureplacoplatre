import json
from datetime import date

import pandas as pd
import streamlit as st

from core import calcul, catalog
from core.i18n import t
from core.paths import data_dir
from core.pdf import generer_pdf, texte_pdfs

st.title(f":material/receipt_long: {t('facture_t')}")
st.caption(t("facture_caption"))

INVOICES_DIR = data_dir() / "invoices"

meta = st.session_state.facture_meta
std = st.session_state.standards
materiels = st.session_state.materiels_df
prix = catalog.prix_map(materiels)
infos = catalog.infos_map(materiels)

with st.container(border=True):
    st.markdown(f"**{t('meta_t')}**")
    c1, c2 = st.columns(2)
    doc_type = c1.segmented_control(
        t("meta_type"),
        options=["devis", "facture"],
        format_func=lambda v: t("type_devis") if v == "devis" else t("type_facture"),
        key="meta_type",
        default=meta.get("type", "devis"),
    )
    meta["n"] = c2.text_input(t("meta_n"), value=meta.get("n", f"DEVIS-{date.today():%Y%m%d-%H%M}"), key="meta_n")
    c3, c4, c5 = st.columns([2, 2, 1])
    meta["client"] = c3.text_input(t("meta_client"), value=meta.get("client", ""), key="meta_client")
    meta["chantier"] = c4.text_input(t("meta_chantier"), value=meta.get("chantier", ""), key="meta_chantier")
    meta["date"] = str(c5.date_input(t("meta_date"), value=date.today(), key="meta_date"))
    meta["type"] = doc_type or "devis"
    marge_pct = st.slider(t("marge_t"), min_value=0.0, max_value=30.0, step=1.0, key="marge_pct")
    st.caption(t("marge_hint"))

items = st.session_state.devis_items

if not items:
    st.warning(t("no_items_msg"))
else:
    synthese = calcul.agreger_devis(items, std, prix, infos, marge_pct)
    lignes = synthese["lignes"]

    st.subheader(t("table_t"))
    st.caption(t("global_note"))
    df = pd.DataFrame(
        [
            {
                "#": i + 1,
                t("col_designation"): l["designation"],
                t("col_unite"): l["unite"],
                t("col_qte"): l["qte"],
                t("col_qte_marge"): l["qte_marge"],
                t("col_pu"): l["pu"],
                t("col_montant"): l["montant"],
            }
            for i, l in enumerate(lignes)
        ]
    )
    st.dataframe(
        df,
        hide_index=True,
        width="stretch",
        column_config={
            t("col_pu"): st.column_config.NumberColumn(format="%.2f"),
            t("col_montant"): st.column_config.NumberColumn(format="%.2f"),
        },
    )

    devise = std.get("devise", "دج")
    b1, b2, b3 = st.columns(3)
    b1.metric(t("brut_t"), f"{synthese['total_brut']:,.2f} {devise}")
    b2.metric(t("marge_amount_t"), f"{synthese['total_marge'] - synthese['total_brut']:,.2f} {devise}")
    b3.metric(t("total_t"), f"{synthese['total_marge']:,.2f} {devise}")

    def enregistrer():
        INVOICES_DIR.mkdir(parents=True, exist_ok=True)
        payload = {
            "meta": {k: meta.get(k, "") for k in ("n", "client", "chantier", "date", "type")},
            "marge_pct": marge_pct,
            "items": items,
            "synthese": synthese,
            "devise": devise,
        }
        nom = str(meta.get("n", "facture")).replace("/", "_").replace("\\", "_").replace(":", "_")
        (INVOICES_DIR / f"{nom}.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    type_label = t("type_devis") if meta.get("type") == "devis" else t("type_facture")
    pdf_bytes = generer_pdf(
        {**meta, "type_label": type_label},
        synthese,
        std,
        texte_pdfs(
            st.session_state.lang,
            type_label,
            {
                "pdf_client": t("pdf_client"),
                "pdf_chantier": t("pdf_chantier"),
                "pdf_date": t("pdf_date"),
                "pdf_num": t("pdf_num"),
                "pdf_col_num": t("pdf_col_num"),
                "col_designation": t("col_designation"),
                "col_unite": t("col_unite"),
                "col_qte_marge": t("col_qte_marge"),
                "col_pu": t("col_pu"),
                "col_montant": t("col_montant"),
                "pdf_matieres_header": t("pdf_matieres_header"),
                "pdf_sous_total": t("pdf_sous_total"),
                "pdf_marge_line": t("pdf_marge_line"),
                "pdf_total": t("pdf_total"),
                "pdf_signature_client": t("pdf_signature_client"),
                "pdf_stamp": t("pdf_stamp"),
                "pdf_conditions": t("pdf_conditions"),
            },
        ),
    )

    with st.container(horizontal=True, horizontal_alignment="right"):
        if st.button(t("save_facture"), type="primary", icon=":material/save:"):
            enregistrer()
            st.toast(t("facture_saved"))
        st.download_button(
            t("download_pdf"),
            data=pdf_bytes,
            file_name=f"{meta.get('n', 'facture')}.pdf",
            mime="application/pdf",
            type="primary",
            icon=":material/picture_as_pdf:",
        )
        if st.button(t("clear_facture"), icon=":material/delete_sweep:"):
            st.session_state.devis_items = []
            st.toast(t("del_all_confirm"))
            st.rerun()

st.divider()
st.subheader(t("saved_invoices_t"))
INVOICES_DIR.mkdir(parents=True, exist_ok=True)
saved = sorted(INVOICES_DIR.glob("*.json"), reverse=True)
if not saved:
    st.info(t("no_saved"))
else:
    for f in saved:
        try:
            payload = json.loads(f.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, ValueError):
            continue
        m = payload.get("meta", {})
        tot = payload.get("synthese", {}).get("total_marge", 0)
        with st.container(border=True):
            r1, r2, r3 = st.columns([4, 3, 1])
            r1.markdown(f"**{m.get('n', f.stem)}** — {m.get('client', '')} — {m.get('chantier', '')}")
            r2.markdown(f"{tot:,.2f} {payload.get('devise', '')}")
            if r3.button(t("load"), key=f"load_{f.stem}", icon=":material/folder_open:"):
                st.session_state.devis_items = payload.get("items", [])
                st.session_state.facture_meta = {**meta, **m}
                st.session_state.marge_pct = float(payload.get("marge_pct", 10.0))
                st.rerun()
