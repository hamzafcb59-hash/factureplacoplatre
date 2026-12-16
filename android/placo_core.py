# -*- coding: utf-8 -*-
"""Placoplatre BA13 - المحرّك الحسابي المشترك (حسابات + قاعدة بيانات + PDF).
هذا الملف لا يعتمد على أي واجهة، ويُستخدم من تطبيق Kivy على أندرويد ومن سطح المكتب.
"""

import json
import math
import os
import sqlite3
from datetime import date
from itertools import product
from pathlib import Path

APP_TITLE = "Placoplatre BA13 - حسابات الأسقف والأسعار"
LONGUEURS_FOURRURE = [5.3, 4.0, 3.0]
CODES_FOURRURE = {5.3: "FOURRURE53", 4.0: "FOURRURE40", 3.0: "FOURRURE30"}

DEFAULT_MATERIALS = [
    ("PLAQUE", "Plaque de plâtre BA13 (1.20×3.00)", "pièce", 450.0),
    ("FOURRURE53", "Fourrure 5.3 m", "pièce", 350.0),
    ("FOURRURE40", "Fourrure 4 m", "pièce", 280.0),
    ("FOURRURE30", "Fourrure 3 m", "pièce", 210.0),
    ("CORNIERE", "Cornière 30×30 (3 m)", "pièce", 120.0),
    ("RAY48", "Ray 48 (3 m)", "pièce", 300.0),
    ("MONTANT48", "Montant 48 (3 m)", "pièce", 280.0),
    ("TIGE_M6", "Tige filetée M6 (1 m)", "pièce", 45.0),
    ("CAVALIER", "Cavalier pivot", "pièce", 40.0),
    ("PAPILLON", "Cheville Papillon", "pièce", 35.0),
    ("FRAPPER", "Cheville à frapper", "pièce", 12.0),
    ("VIS25", "Vis Placo 25 (boîte)", "boîte", 350.0),
    ("BANDE", "Bande à joint (rouleau 90 m)", "rouleau", 130.0),
    ("ENDUIT25", "Enduit de jointage 25 kg", "sac", 900.0),
    ("PERFIX", "Perfix", "pièce", 55.0),
    ("CROUX", "Croux (écrou M6)", "pièce", 5.0),
    ("RENDILLE", "Rendille (rondelle M6)", "pièce", 5.0),
]

DEFAULT_STANDARDS = {
    "plaque_surface": 3.6,
    "fourrure_espacement": 0.60,
    "suspension_espacement": 1.10,
    "croux_par_point": 2,
    "rendille_par_point": 2,
    "corniere_barre": 3.0,
    "cheville_frapper_espacement": 0.40,
    "ray_barre": 3.0,
    "montant_barre": 3.0,
    "montant_espacement": 0.60,
    "vis_par_m2": 7.0,
    "vis_par_boite": 500.0,
    "bande_par_m2": 1.5,
    "bande_rouleau_ml": 90.0,
    "enduit_couverture_m2": 20.0,
    "entreprise": "",
    "telephone": "",
    "devise": "دج",
}

SETTING_LABELS = [
    ("plaque_surface", "مساحة اللوح الواحد (م²)", "float"),
    ("fourrure_espacement", "المسافة بين صفوف Fourrure (م)", "float"),
    ("suspension_espacement", "المسافة بين نقاط التعليق على الصف (م)", "float"),
    ("croux_par_point", "عدد Croux لكل نقطة تعليق", "int"),
    ("rendille_par_point", "عدد Rendille لكل نقطة تعليق", "int"),
    ("corniere_barre", "طول قضيب Cornière (م)", "float"),
    ("cheville_frapper_espacement", "تثبيت Cheville à frapper كل (م)", "float"),
    ("ray_barre", "طول قضيب Ray 48 (م)", "float"),
    ("montant_barre", "طول قضيب Montant 48 (م)", "float"),
    ("montant_espacement", "توزيع Montant كل (م)", "float"),
    ("vis_par_m2", "عدد Vis لكل م² (حبة)", "float"),
    ("vis_par_boite", "عدد Vis في العلبة", "float"),
    ("bande_par_m2", "طول Bande à joint لكل م² (م)", "float"),
    ("bande_rouleau_ml", "طول Bande في الرول (م)", "float"),
    ("enduit_couverture_m2", "تغطية كيس Enduit 25kg (م²)", "float"),
    ("entreprise", "اسم المؤسسة", "str"),
    ("telephone", "الهاتف", "str"),
    ("devise", "العملة", "str"),
]


# ------------------------------------------------------------------ المسارات
_data_dir = None


def set_data_dir(path):
    """يُستدعى من تطبيق Kivy بمسار قابل للكتابة على أندرويد."""
    global _data_dir
    _data_dir = Path(path)
    try:
        _data_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass


def data_dir():
    if _data_dir is not None:
        return _data_dir
    env = os.environ.get("ANDROID_PRIVATE") or os.environ.get("ANDROID_APP_PATH")
    if env:
        return Path(env)
    return Path(__file__).resolve().parent


def db_path():
    return data_dir() / "placoplatre.db"


def base_dir():
    """مجلد الملفات المرفقة (الخطوط...)."""
    return Path(__file__).resolve().parent


def pf(value, default=0.0):
    try:
        return float(str(value).replace(",", ".").strip())
    except (ValueError, AttributeError):
        return default


def to_float(value, default=0.0):
    s = str(value).strip().replace(" ", "")
    if not s:
        return default
    if "," in s and "." in s:
        s = s.replace(",", "")
    else:
        s = s.replace(",", ".")
    try:
        return round(float(s), 2)
    except ValueError:
        return default


# ------------------------------------------------------------------ قاعدة البيانات
class DB:
    def __init__(self, path=None):
        self.conn = sqlite3.connect(str(path or db_path()))
        self.conn.row_factory = sqlite3.Row
        self._init()

    def _init(self):
        c = self.conn.cursor()
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS materials(
                code TEXT PRIMARY KEY, nom TEXT, unite TEXT, prix REAL);
            CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
            CREATE TABLE IF NOT EXISTS invoices(
                id INTEGER PRIMARY KEY AUTOINCREMENT, numero TEXT, client TEXT,
                chantier TEXT, date TEXT, marge_pct REAL, total REAL, created_at TEXT);
            CREATE TABLE IF NOT EXISTS invoice_items(
                id INTEGER PRIMARY KEY AUTOINCREMENT, invoice_id INTEGER,
                designation TEXT, unite TEXT, qte REAL, qte_marge REAL,
                pu REAL, montant REAL);
            """
        )
        self.conn.commit()
        if not c.execute("SELECT 1 FROM materials LIMIT 1").fetchone():
            c.executemany(
                "INSERT INTO materials(code,nom,unite,prix) VALUES(?,?,?,?)",
                DEFAULT_MATERIALS,
            )
            self.conn.commit()
        for key, val in DEFAULT_STANDARDS.items():
            c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", (key, json.dumps(val)))
        self.conn.commit()

    def materials(self):
        rows = self.conn.execute("SELECT code,nom,unite,prix FROM materials ORDER BY rowid")
        return [dict(r) for r in rows]

    def save_material(self, code, nom, unite, prix):
        self.conn.execute(
            "INSERT OR REPLACE INTO materials(code,nom,unite,prix) VALUES(?,?,?,?)",
            (code, nom, unite, float(prix)),
        )
        self.conn.commit()

    def delete_material(self, code):
        self.conn.execute("DELETE FROM materials WHERE code=?", (code,))
        self.conn.commit()

    def get_settings(self):
        std = dict(DEFAULT_STANDARDS)
        for row in self.conn.execute("SELECT key,value FROM settings"):
            try:
                std[row["key"]] = json.loads(row["value"])
            except (json.JSONDecodeError, TypeError):
                pass
        return std

    def save_settings(self, std):
        for key, val in std.items():
            self.conn.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (key, json.dumps(val)))
        self.conn.commit()

    def save_invoice(self, meta, lignes):
        from datetime import datetime
        cur = self.conn.execute(
            "INSERT INTO invoices(numero,client,chantier,date,marge_pct,total,created_at)"
            " VALUES(?,?,?,?,?,?,?)",
            (meta["numero"], meta["client"], meta["chantier"], meta["date"],
             meta["marge_pct"], meta["total"], datetime.now().isoformat(timespec="seconds")),
        )
        inv_id = cur.lastrowid
        for l in lignes:
            self.conn.execute(
                "INSERT INTO invoice_items(invoice_id,designation,unite,qte,qte_marge,pu,montant)"
                " VALUES(?,?,?,?,?,?,?)",
                (inv_id, l["designation"], l["unite"], l["qte"], l["qte_marge"], l["pu"], l["montant"]),
            )
        self.conn.commit()
        return inv_id

    def list_invoices(self):
        return [dict(r) for r in self.conn.execute("SELECT * FROM invoices ORDER BY id DESC")]

    def invoice_items(self, inv_id):
        rows = self.conn.execute(
            "SELECT designation,unite,qte,qte_marge,pu,montant FROM invoice_items"
            " WHERE invoice_id=? ORDER BY id", (inv_id,))
        return [dict(r) for r in rows]

    def delete_invoice(self, inv_id):
        self.conn.execute("DELETE FROM invoice_items WHERE invoice_id=?", (inv_id,))
        self.conn.execute("DELETE FROM invoices WHERE id=?", (inv_id,))
        self.conn.commit()


# ------------------------------------------------------------------ محرك الحساب
def optimiser_barres(longueur, longueurs=None):
    if longueur <= 0:
        return {}
    ls = sorted({round(float(x), 2) for x in (longueurs or LONGUEURS_FOURRURE)}, reverse=True)
    best = None
    bornes = [int(math.ceil(longueur / L)) + 1 for L in ls]
    for counts in product(*[range(b + 1) for b in bornes]):
        couvert = sum(c * L for c, L in zip(counts, ls))
        if couvert + 1e-9 < longueur:
            continue
        cle = (sum(counts), round(couvert - longueur, 4))
        if best is None or cle < best[0]:
            best = (cle, {L: c for L, c in zip(ls, counts) if c})
    return best[1] if best else {}


def calculer_piece(longueur, largeur, sens, std, securite=0.0):
    perimetre = 2.0 * (longueur + largeur)
    surface = longueur * largeur
    plaques = math.ceil((surface / std["plaque_surface"]) * (1.0 + max(securite, 0.0) / 100.0))
    cornieres = math.ceil(perimetre / std["corniere_barre"])
    chevilles = math.ceil(perimetre / std["cheville_frapper_espacement"])
    if sens == "largeur":
        lignes = int(math.floor(longueur / std["fourrure_espacement"])) + 1
        long_ligne = largeur
    else:
        lignes = int(math.floor(largeur / std["fourrure_espacement"])) + 1
        long_ligne = longueur
    fourrures = {}
    for L, n in optimiser_barres(long_ligne).items():
        code = CODES_FOURRURE.get(round(L, 1), "FOURRURE")
        fourrures[code] = fourrures.get(code, 0) + n * lignes
    points_par_ligne = int(math.floor(long_ligne / std["suspension_espacement"])) + 1
    points = lignes * points_par_ligne
    return {
        "type": "piece", "surface": round(surface, 4), "perimetre": round(perimetre, 4),
        "plaques": plaques, "cornieres": cornieres, "chevilles_frapper": chevilles,
        "lignes_fourrure": lignes, "longueur_par_ligne": round(long_ligne, 4),
        "fourrures": fourrures, "points_suspension": points, "points_par_ligne": points_par_ligne,
        "tige": points, "cavalier": points, "papillon": points,
        "croux": points * int(std["croux_par_point"]),
        "rendille": points * int(std["rendille_par_point"]),
    }


def calculer_couloir(longueur, largeur, std, securite=0.0):
    perimetre = 2.0 * (longueur + largeur)
    surface = longueur * largeur
    plaques = math.ceil((surface / std["plaque_surface"]) * (1.0 + max(securite, 0.0) / 100.0))
    cornieres = math.ceil(perimetre / std["corniere_barre"])
    chevilles = math.ceil(perimetre / std["cheville_frapper_espacement"])
    ray = math.ceil(perimetre / std["ray_barre"])
    lignes_montant = int(math.floor(longueur / std["montant_espacement"])) + 1
    montants = math.ceil((lignes_montant * largeur) / std["montant_barre"])
    return {
        "type": "couloir", "surface": round(surface, 4), "perimetre": round(perimetre, 4),
        "plaques": plaques, "cornieres": cornieres, "chevilles_frapper": chevilles,
        "ray": ray, "lignes_montant": lignes_montant, "montant": montants,
    }


def calculer_cloison(longueur, hauteur, double_parement, std, securite=0.0):
    cotes = 2 if double_parement else 1
    surface_face = longueur * hauteur
    surface_finition = surface_face * cotes
    rails = math.ceil((longueur * 2.0) / std["ray_barre"])
    nb_montants = int(math.floor(longueur / std["montant_espacement"])) + 1
    montants = math.ceil((nb_montants * hauteur) / std["montant_barre"])
    plaques = math.ceil((surface_finition / std["plaque_surface"]) * (1.0 + max(securite, 0.0) / 100.0))
    chevilles = math.ceil((longueur * 2.0) / std["cheville_frapper_espacement"])
    return {
        "type": "cloison", "surface": round(surface_face, 4),
        "surface_finition": round(surface_finition, 4),
        "perimetre": round(2.0 * (longueur + hauteur), 4),
        "longueur": round(longueur, 4), "hauteur": round(hauteur, 4),
        "double": cotes == 2, "cotes": cotes,
        "rail": rails, "nb_montants": nb_montants, "montant": montants,
        "plaques": plaques, "chevilles_frapper": chevilles,
    }


def aplatir(res):
    d = {}

    def add(code, qte):
        if code and qte:
            d[code] = d.get(code, 0) + int(qte)

    add("PLAQUE", res.get("plaques"))
    add("CORNIERE", res.get("cornieres"))
    add("FRAPPER", res.get("chevilles_frapper"))
    if res.get("type") == "piece":
        for code, n in (res.get("fourrures") or {}).items():
            add(code, n)
        add("TIGE_M6", res.get("tige"))
        add("CAVALIER", res.get("cavalier"))
        add("PAPILLON", res.get("papillon"))
        add("CROUX", res.get("croux"))
        add("RENDILLE", res.get("rendille"))
    elif res.get("type") == "cloison":
        add("RAY48", res.get("rail"))
        add("MONTANT48", res.get("montant"))
    else:
        add("RAY48", res.get("ray"))
        add("MONTANT48", res.get("montant"))
    return d


def finition_globale(surface_totale, std):
    fin = {}
    if std["vis_par_m2"] > 0 and std["vis_par_boite"] > 0:
        n = math.ceil(surface_totale * std["vis_par_m2"] / std["vis_par_boite"])
        if n > 0:
            fin["VIS25"] = n
    if std["bande_par_m2"] > 0 and std["bande_rouleau_ml"] > 0:
        n = math.ceil(surface_totale * std["bande_par_m2"] / std["bande_rouleau_ml"])
        if n > 0:
            fin["BANDE"] = n
    if std["enduit_couverture_m2"] > 0:
        n = math.ceil(surface_totale / std["enduit_couverture_m2"])
        if n > 0:
            fin["ENDUIT25"] = n
    return fin


def calculer_element(item, std):
    if item["type"] == "couloir":
        return calculer_couloir(item["longueur"], item["largeur"], std, item.get("securite", 0.0))
    if item["type"] == "cloison":
        return calculer_cloison(item["longueur"], item["hauteur"], item.get("double", True), std, item.get("securite", 0.0))
    return calculer_piece(item["longueur"], item["largeur"], item.get("sens", "longueur"), std, item.get("securite", 0.0))


def agreger(items, std, prix, infos, marge_pct):
    totaux = {}
    surface_totale = 0.0
    surface_pieces = 0.0
    surface_couloirs = 0.0
    surface_cloisons = 0.0
    surface_finition = 0.0
    for it in items:
        res = calculer_element(it, std)
        if it["type"] == "couloir":
            surface_couloirs += res["surface"]
        elif it["type"] == "cloison":
            surface_cloisons += res["surface"]
        else:
            surface_pieces += res["surface"]
        surface_totale += res["surface"]
        surface_finition += res.get("surface_finition", res["surface"])
        for code, qte in aplatir(res).items():
            totaux[code] = totaux.get(code, 0) + qte
    for code, qte in finition_globale(surface_finition, std).items():
        totaux[code] = totaux.get(code, 0) + qte

    lignes = []
    brut = 0.0
    total_marge = 0.0
    # ترتيب البنود حسب ترتيب الكتالوج (مطابق لنسخة سطح المكتب/Streamlit)
    ordre = list(infos.keys())
    codes = sorted(totaux.keys(), key=lambda c: ordre.index(c) if c in ordre else len(ordre))
    for code in codes:
        qte = totaux[code]
        if qte <= 0:
            continue
        qte_marge = math.ceil(qte * (1.0 + max(marge_pct, 0.0) / 100.0))
        pu = float(prix.get(code, 0.0))
        info = infos.get(code, {})
        montant = qte_marge * pu
        brut += qte * pu
        total_marge += montant
        lignes.append({
            "code": code, "designation": info.get("nom", code), "unite": info.get("unite", ""),
            "qte": qte, "qte_marge": qte_marge, "pu": pu, "montant": montant,
        })
    return {
        "lignes": lignes, "surface_totale": round(surface_totale, 2),
        "surface_pieces": round(surface_pieces, 2), "surface_couloirs": round(surface_couloirs, 2),
        "surface_cloisons": round(surface_cloisons, 2), "surface_finition": round(surface_finition, 2),
        "total_brut": round(brut, 2), "total_marge": round(total_marge, 2), "marge_pct": marge_pct,
    }


# ------------------------------------------------------------------ PDF
FONT_REG = "Amiri-Regular.ttf"
FONT_BOLD = "Amiri-Bold.ttf"


def _find_font():
    roots = [base_dir(), base_dir() / "assets", data_dir(), data_dir() / "assets"]
    reg = None
    bold = None
    for r in roots:
        if reg is None and (r / FONT_REG).exists():
            reg = r / FONT_REG
        if bold is None and (r / FONT_BOLD).exists():
            bold = r / FONT_BOLD
    if reg is None:
        win = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
        for name in ("arial.ttf", "tahoma.ttf", "segoeui.ttf"):
            if (win / name).exists():
                reg = win / name
                break
        for name in ("arialbd.ttf", "tahomabd.ttf", "segoeuib.ttf"):
            if (win / name).exists():
                bold = win / name
                break
    return reg, (bold or reg)


def sh(text):
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        return get_display(arabic_reshaper.reshape(str(text)))
    except Exception:
        return str(text)


def gen_pdf(path, meta, lignes, brut, marge_pct, total, devise):
    from fpdf import FPDF
    reg, bold = _find_font()
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(True, margin=18)
    if reg:
        pdf.add_font("Main", "", str(reg))
        pdf.add_font("Main", "B", str(bold or reg))
        fam = "Main"
    else:
        fam = "helvetica"

    def f(txt):
        return sh(txt) if fam == "Main" else str(txt)

    pdf.add_page()
    pdf.set_fill_color(21, 101, 192)
    pdf.rect(0, 0, 210, 26, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font(fam, "B", 15)
    pdf.set_xy(10, 7)
    pdf.cell(113, 7, f(meta.get("entreprise") or "Placoplatre BA13"), align="R")
    pdf.set_font(fam, "", 9)
    pdf.set_xy(10, 15)
    pdf.cell(113, 5, f(meta.get("telephone", "")), align="R")
    pdf.set_font(fam, "B", 16)
    pdf.set_xy(123, 10)
    pdf.cell(77, 8, f(meta["type"]), align="C")

    pdf.set_text_color(33, 37, 41)
    pdf.set_draw_color(200, 206, 215)
    box_h, col_w = 13, 95
    infos = [("الزبون", meta.get("client", "")), ("رقم", meta.get("numero", "")),
             ("الورشة", meta.get("chantier", "")), ("التاريخ", meta.get("date", ""))]
    for i, (lab, val) in enumerate(infos):
        row, col = divmod(i, 2)
        x, y = 10 + col * col_w, 32 + row * box_h
        pdf.rect(x, y, col_w, box_h)
        pdf.set_xy(x + 2, y + 1.5)
        pdf.set_font(fam, "B", 8)
        pdf.set_text_color(110, 118, 129)
        pdf.cell(col_w - 4, 4, f(lab), align="R")
        pdf.set_xy(x + 2, y + 6)
        pdf.set_font(fam, "", 11)
        pdf.set_text_color(33, 37, 41)
        pdf.cell(col_w - 4, 5, f(val), align="R")

    pdf.set_y(32 + 2 * box_h + 6)
    pdf.set_fill_color(21, 101, 192)
    pdf.rect(10, pdf.get_y(), 2.5, 6, "F")
    pdf.set_x(15)
    pdf.set_font(fam, "B", 12)
    pdf.cell(180, 6, f("المواد والكميات"), align="R")
    pdf.ln(9)

    widths = [10, 72, 24, 22, 30, 36]
    heads = ["رقم", "التسمية", "الوحدة", "الكمية", "سعر الوحدة", "المبلغ"]
    aligns = ["C", "R", "C", "C", "C", "C"]
    pdf.set_font(fam, "B", 9)
    pdf.set_fill_color(232, 240, 254)
    pdf.set_text_color(21, 71, 138)
    pdf.set_draw_color(180, 190, 205)
    for w, h, a in zip(widths, heads, aligns):
        pdf.cell(w, 8, f(h), border=1, fill=True, align=a)
    pdf.ln()
    pdf.set_font(fam, "", 9)
    pdf.set_text_color(33, 37, 41)
    for idx, l in enumerate(lignes):
        if pdf.get_y() > 270:
            pdf.add_page()
        fill = idx % 2 == 1
        if fill:
            pdf.set_fill_color(246, 248, 250)
        vals = [str(idx + 1), l["designation"], l["unite"], str(l["qte_marge"]),
                f"{l['pu']:,.2f} {devise}", f"{l['montant']:,.2f} {devise}"]
        for w, v, a in zip(widths, vals, aligns):
            pdf.cell(w, 7.5, f(v), border=1, fill=fill, align=a)
        pdf.ln()

    pdf.ln(6)
    tot_w, tot_x = 88, 112
    rows = [("المجموع قبل الهيار", f"{brut:,.2f} {devise}", False),
            (f"الهيار ({marge_pct:.0f}%)", f"+ {total - brut:,.2f} {devise}", False),
            ("المجموع العام", f"{total:,.2f} {devise}", True)]
    for lab, val, strong in rows:
        pdf.set_font(fam, "B" if strong else "", 10 if strong else 9)
        if strong:
            pdf.set_fill_color(21, 101, 192)
            pdf.set_text_color(255, 255, 255)
            pdf.rect(tot_x, pdf.get_y(), tot_w, 9, "F")
        else:
            pdf.set_text_color(33, 37, 41)
        y = pdf.get_y()
        pdf.set_xy(tot_x, y + 1.5)
        pdf.cell(tot_w * 0.55, 6, f(lab), align="R")
        pdf.set_xy(tot_x + tot_w * 0.55, y + 1.5)
        pdf.cell(tot_w * 0.45, 6, f(val), align="L")
        pdf.set_y(y + 9)

    pdf.ln(8)
    pdf.set_font(fam, "", 8)
    pdf.set_text_color(110, 118, 129)
    pdf.multi_cell(180, 4.5, f("الأسعار بالدينار وصالحة لمدة 15 يوماً. الكميات محسوبة آلياً وفق المعايير الهندسية."))
    pdf.ln(10)
    pdf.set_font(fam, "", 9)
    pdf.set_text_color(33, 37, 41)
    y = pdf.get_y()
    pdf.set_xy(10, y)
    pdf.cell(90, 5, f("إمضاء الزبون"), align="C")
    pdf.set_xy(100, y)
    pdf.cell(90, 5, f("الختم والإمضاء"), align="C")
    pdf.line(15, y + 14, 95, y + 14)
    pdf.line(105, y + 14, 185, y + 14)
    pdf.output(path)
    return path
