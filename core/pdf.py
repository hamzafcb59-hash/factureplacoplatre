from datetime import date
from pathlib import Path

import arabic_reshaper
from bidi.algorithm import get_display
from fpdf import FPDF

FONT_CANDIDATES_REG = [
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\tahoma.ttf",
    r"C:\Windows\Fonts\segoeui.ttf",
]
FONT_CANDIDATES_BOLD = [
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\tahomabd.ttf",
    r"C:\Windows\Fonts\segoeuib.ttf",
]


def _find_font(candidates):
    for path in candidates:
        if Path(path).exists():
            return path
    return None


def _shape(text, lang):
    s = str(text)
    if lang != "ar":
        return s
    try:
        return get_display(arabic_reshaper.reshape(s))
    except Exception:
        return s


def _fmt(v):
    return f"{v:,.2f}"


class DevisPDF(FPDF):
    def __init__(self, lang, devise):
        super().__init__(format="A4")
        self.lang = lang
        self.devise = devise
        self.set_auto_page_break(True, margin=18)
        reg = _find_font(FONT_CANDIDATES_REG)
        bold = _find_font(FONT_CANDIDATES_BOLD)
        if reg:
            self.add_font("Main", "", reg)
            self.add_font("Main", "B", bold or reg)
        else:
            self.add_font("Main", "", "helvetica")
            self.add_font("Main", "B", "helvetica")

    def sh(self, text):
        return _shape(text, self.lang)

    def header(self):
        pass

    def footer(self):
        self.set_y(-14)
        self.set_draw_color(200, 206, 215)
        self.set_line_width(0.2)
        self.line(10, self.get_y(), 200, self.get_y())
        self.set_y(-12)
        self.set_font("Main", "", 8)
        self.set_text_color(110, 118, 129)
        self.cell(0, 6, f"{self.sh('صفحة')} / {self.sh('Page')} {self.page_no()}", align="C")


def generer_pdf(meta: dict, synthese: dict, std: dict, texts: dict) -> bytes:
    lang = texts["lang"]
    devise = std.get("devise", "دج")
    pdf = DevisPDF(lang, devise)
    pdf.add_page()
    page_w = 210
    margin = 10
    usable = page_w - 2 * margin

    pdf.set_fill_color(21, 101, 192)
    pdf.rect(0, 0, page_w, 26, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Main", "B", 15)
    entreprise = std.get("entreprise") or texts["default_company"]
    phone = std.get("telephone") or ""
    align_ent = "R" if lang == "ar" else "L"
    pdf.set_xy(margin, 7)
    pdf.cell(usable * 0.62, 7, pdf.sh(entreprise), align=align_ent)
    pdf.set_font("Main", "", 9)
    pdf.set_xy(margin, 15)
    pdf.cell(usable * 0.62, 5, pdf.sh(phone), align=align_ent)
    pdf.set_font("Main", "B", 16)
    pdf.set_xy(margin + usable * 0.62, 10)
    pdf.cell(usable * 0.38, 8, pdf.sh(meta["type_label"]), align="C")

    pdf.set_y(32)
    box_h = 13
    labels = [
        (texts["pdf_client"], meta.get("client", "")),
        (texts["pdf_num"], meta.get("n", "")),
        (texts["pdf_chantier"], meta.get("chantier", "")),
        (texts["pdf_date"], meta.get("date", "")),
    ]
    col_w = usable / 2
    pdf.set_draw_color(200, 206, 215)
    pdf.set_text_color(33, 37, 41)
    for i, (lab, val) in enumerate(labels):
        row = i // 2
        col = i % 2
        x = margin + col * col_w
        y = 32 + row * box_h
        pdf.rect(x, y, col_w, box_h)
        pdf.set_xy(x + 2, y + 1.5)
        pdf.set_font("Main", "B", 8)
        pdf.set_text_color(110, 118, 129)
        pdf.cell(col_w - 4, 4, pdf.sh(lab))
        pdf.set_xy(x + 2, y + 6)
        pdf.set_font("Main", "", 11)
        pdf.set_text_color(33, 37, 41)
        pdf.cell(col_w - 4, 5, pdf.sh(val))
    pdf.set_y(32 + 2 * box_h + 6)

    pdf.set_fill_color(21, 101, 192)
    pdf.rect(margin, pdf.get_y(), 2.5, 6, "F")
    pdf.set_x(margin + 4)
    pdf.set_font("Main", "B", 12)
    pdf.set_text_color(33, 37, 41)
    pdf.cell(usable - 4, 6, pdf.sh(texts["pdf_matieres_header"]))
    pdf.ln(9)

    widths = [10, 72, 24, 22, 30, 36]
    headers = [
        texts["pdf_col_num"],
        texts["col_designation"],
        texts["col_unite"],
        texts["col_qte_marge"],
        texts["col_pu"],
        texts["col_montant"],
    ]
    pdf.set_font("Main", "B", 9)
    pdf.set_fill_color(232, 240, 254)
    pdf.set_text_color(21, 71, 138)
    pdf.set_draw_color(180, 190, 205)
    aligns = ["C", "R" if lang == "ar" else "L", "C", "C", "C", "C"]
    for w, h, a in zip(widths, headers, aligns):
        pdf.cell(w, 8, pdf.sh(h), border=1, fill=True, align=a)
    pdf.ln()

    pdf.set_font("Main", "", 9)
    pdf.set_text_color(33, 37, 41)
    for idx, ligne in enumerate(synthese["lignes"]):
        if pdf.get_y() > 270:
            pdf.add_page()
        if idx % 2 == 1:
            pdf.set_fill_color(246, 248, 250)
            fill = True
        else:
            fill = False
        vals = [
            str(idx + 1),
            ligne["designation"],
            ligne["unite"],
            str(ligne["qte_marge"]),
            f"{_fmt(ligne['pu'])} {devise}",
            f"{_fmt(ligne['montant'])} {devise}",
        ]
        for w, v, a in zip(widths, vals, aligns):
            pdf.cell(w, 7.5, pdf.sh(v), border=1, fill=fill, align=a)
        pdf.ln()

    pdf.ln(6)
    tot_w = 88
    tot_x = page_w - margin - tot_w
    align_lab = "R" if lang == "ar" else "L"
    align_val = "L" if lang == "ar" else "R"
    rows = [
        (texts["pdf_sous_total"], f"{_fmt(synthese['total_brut'])} {devise}", False),
        (
            f"{texts['pdf_marge_line']} ({synthese['marge_pct']:.0f} %)",
            f"+ {_fmt(synthese['total_marge'] - synthese['total_brut'])} {devise}",
            False,
        ),
        (texts["pdf_total"], f"{_fmt(synthese['total_marge'])} {devise}", True),
    ]
    for lab, val, strong in rows:
        pdf.set_font("Main", "B" if strong else "", 10 if strong else 9)
        if strong:
            pdf.set_fill_color(21, 101, 192)
            pdf.set_text_color(255, 255, 255)
            pdf.rect(tot_x, pdf.get_y(), tot_w, 9, "F")
        else:
            pdf.set_text_color(33, 37, 41)
        y = pdf.get_y()
        pdf.set_xy(tot_x, y + 1.5)
        pdf.cell(tot_w * 0.55, 6, pdf.sh(lab), align=align_lab)
        pdf.set_xy(tot_x + tot_w * 0.55, y + 1.5)
        pdf.cell(tot_w * 0.45, 6, pdf.sh(val), align=align_val)
        pdf.set_y(y + 9)

    pdf.ln(8)
    pdf.set_font("Main", "", 8)
    pdf.set_text_color(110, 118, 129)
    cond = texts["pdf_conditions"]
    pdf.multi_cell(usable, 4.5, pdf.sh(cond))

    pdf.ln(10)
    pdf.set_font("Main", "", 9)
    pdf.set_text_color(33, 37, 41)
    sig_w = usable / 2 - 5
    y_sig = pdf.get_y()
    pdf.set_xy(margin, y_sig)
    pdf.cell(sig_w, 5, pdf.sh(texts["pdf_signature_client"]), align="C")
    pdf.set_xy(margin + usable / 2 + 5, y_sig)
    pdf.cell(sig_w, 5, pdf.sh(texts["pdf_stamp"]), align="C")
    pdf.line(margin + 5, y_sig + 14, margin + sig_w + 5, y_sig + 14)
    pdf.line(margin + usable / 2 + 10, y_sig + 14, margin + usable / 2 + sig_w + 5, y_sig + 14)

    return bytes(pdf.output())


def texte_pdfs(lang: str, type_label: str, strings: dict) -> dict:
    return {
        "lang": lang,
        "type_label": type_label,
        "default_company": "Placoplatre BA13" if lang != "ar" else "مؤسسة البنيان — Placoplatre",
        **strings,
    }


def date_du_jour():
    return date.today().isoformat()
