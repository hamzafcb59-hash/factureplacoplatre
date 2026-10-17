# -*- coding: utf-8 -*-
"""Placoplatre BA13 - حساب أسقف الجبس بورد والأسعار (Tkinter + SQLite)."""

import json
import math
import os
import sqlite3
import sys
import tempfile
import webbrowser
from datetime import date, datetime
from itertools import product
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from fpdf import FPDF
import arabic_reshaper
from bidi.algorithm import get_display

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


def app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


DB_PATH = app_dir() / "placoplatre.db"
FONT_CANDIDATES_REG = ["arial.ttf", "tahoma.ttf", "segoeui.ttf"]
FONT_CANDIDATES_BOLD = ["arialbd.ttf", "tahomabd.ttf", "segoeuib.ttf"]


# ---------------------------------------------------------------- قاعدة البيانات
class DB:
    def __init__(self, path):
        self.conn = sqlite3.connect(str(path))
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
            c.execute(
                "INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)",
                (key, json.dumps(val)),
            )
        self.conn.commit()

    def materials(self):
        rows = self.conn.execute(
            "SELECT code,nom,unite,prix FROM materials ORDER BY rowid"
        )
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
            self.conn.execute(
                "INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)",
                (key, json.dumps(val)),
            )
        self.conn.commit()

    def save_invoice(self, meta, lignes):
        cur = self.conn.execute(
            "INSERT INTO invoices(numero,client,chantier,date,marge_pct,total,created_at)"
            " VALUES(?,?,?,?,?,?,?)",
            (
                meta["numero"], meta["client"], meta["chantier"], meta["date"],
                meta["marge_pct"], meta["total"], datetime.now().isoformat(timespec="seconds"),
            ),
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
        rows = self.conn.execute("SELECT * FROM invoices ORDER BY id DESC")
        return [dict(r) for r in rows]

    def invoice_items(self, inv_id):
        rows = self.conn.execute(
            "SELECT designation,unite,qte,qte_marge,pu,montant FROM invoice_items"
            " WHERE invoice_id=? ORDER BY id",
            (inv_id,),
        )
        return [dict(r) for r in rows]

    def delete_invoice(self, inv_id):
        self.conn.execute("DELETE FROM invoice_items WHERE invoice_id=?", (inv_id,))
        self.conn.execute("DELETE FROM invoices WHERE id=?", (inv_id,))
        self.conn.commit()


# ---------------------------------------------------------------- محرك الحساب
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
    for code, qte in totaux.items():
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


# ---------------------------------------------------------------- PDF
def _find_font():
    win = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    reg = next((win / n for n in FONT_CANDIDATES_REG if (win / n).exists()), None)
    bold = next((win / n for n in FONT_CANDIDATES_BOLD if (win / n).exists()), reg)
    return reg, bold


def sh(text):
    try:
        return get_display(arabic_reshaper.reshape(str(text)))
    except Exception:
        return str(text)


def gen_pdf(path, meta, lignes, brut, marge_pct, total, devise):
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
    entreprise = meta.get("entreprise") or "Placoplatre BA13"
    pdf.set_xy(10, 7)
    pdf.cell(113, 7, f(entreprise), align="R")
    pdf.set_font(fam, "", 9)
    pdf.set_xy(10, 15)
    pdf.cell(113, 5, f(meta.get("telephone", "")), align="R")
    pdf.set_font(fam, "B", 16)
    pdf.set_xy(123, 10)
    pdf.cell(77, 8, f(meta["type"]), align="C")

    pdf.set_text_color(33, 37, 41)
    pdf.set_draw_color(200, 206, 215)
    box_h = 13
    col_w = 95
    infos = [("الزبون", meta.get("client", "")), ("رقم", meta.get("numero", "")),
             ("الورشة", meta.get("chantier", "")), ("التاريخ", meta.get("date", ""))]
    for i, (lab, val) in enumerate(infos):
        row, col = divmod(i, 2)
        x = 10 + col * col_w
        y = 32 + row * box_h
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


# ---------------------------------------------------------------- الواجهة
def pf(value, default=0.0):
    try:
        return float(str(value).replace(",", ".").strip())
    except (ValueError, AttributeError):
        return default


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1180x780")
        self.minsize(1020, 660)
        self.db = DB(DB_PATH)
        self.standards = self.db.get_settings()
        self.items = []
        self.aggregate = None
        self.overrides = {}
        self.custom_lines = []
        self.removed = set()
        self._custom_seq = 0
        self.setting_vars = {}
        self._style()
        self._build_tabs()
        self._center()
        self.protocol("WM_DELETE_WINDOW", self.destroy)

    # -------------------------------------------------- helpers
    def _style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        base = ("Segoe UI", 10)
        bold = ("Segoe UI", 10, "bold")
        style.configure(".", font=base)
        style.configure("TLabel", font=base)
        style.configure("TButton", font=base, padding=(10, 5))
        style.configure("Accent.TButton", font=bold)
        style.configure("Treeview", font=base, rowheight=26, fieldbackground="#ffffff")
        style.configure("Treeview.Heading", font=bold, background="#1565c0", foreground="#ffffff")
        style.map("Treeview.Heading", background=[("active", "#0d47a1")])
        style.map("Treeview", background=[("selected", "#1565c0")], foreground=[("selected", "#ffffff")])
        style.configure("TNotebook.Tab", font=bold, padding=(18, 9))
        style.configure("TLabelframe.Label", font=bold, foreground="#0d47a1")
        style.configure("Title.TLabel", font=("Segoe UI", 15, "bold"), foreground="#0d47a1")
        style.configure("Metric.TLabel", font=("Segoe UI", 11, "bold"), foreground="#1565c0")
        style.configure("Total.TLabel", font=("Segoe UI", 14, "bold"), foreground="#0d47a1")

    def _center(self):
        self.update_idletasks()
        w, h = self.winfo_width(), self.winfo_height()
        x = (self.winfo_screenwidth() - w) // 2
        y = (self.winfo_screenheight() - h) // 2
        self.geometry(f"+{x}+{y}")

    def _tree(self, parent, columns, widths, height=12):
        tree = ttk.Treeview(parent, columns=[c[0] for c in columns], show="headings", height=height)
        for (key, head, anchor), w in zip(columns, widths):
            tree.heading(key, text=head)
            tree.column(key, width=w, anchor=anchor)
        return tree

    @staticmethod
    def _fill(tree, rows):
        tree.delete(*tree.get_children())
        for r in rows:
            tree.insert("", "end", values=r)

    def _mat_maps(self):
        mats = self.db.materials()
        prix = {m["code"]: float(m["prix"]) for m in mats}
        infos = {m["code"]: {"nom": m["nom"], "unite": m["unite"]} for m in mats}
        return prix, infos

    # -------------------------------------------------- tabs
    def _build_tabs(self):
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=8, pady=(8, 4))
        self.tab_materials = ttk.Frame(nb, padding=10)
        self.tab_room = ttk.Frame(nb, padding=10)
        self.tab_corridor = ttk.Frame(nb, padding=10)
        self.tab_wall = ttk.Frame(nb, padding=10)
        self.tab_invoice = ttk.Frame(nb, padding=10)
        self.tab_saved = ttk.Frame(nb, padding=10)
        self.tab_settings = ttk.Frame(nb, padding=10)
        nb.add(self.tab_materials, text="المواد والأسعار")
        nb.add(self.tab_room, text="حساب غرفة")
        nb.add(self.tab_corridor, text="حساب ممر")
        nb.add(self.tab_wall, text="جدار فاصل")
        nb.add(self.tab_invoice, text="الفاتورة")
        nb.add(self.tab_saved, text="الفواتير المحفوظة")
        nb.add(self.tab_settings, text="الإعدادات")

        bar = ttk.Frame(self, padding=(10, 2))
        ttk.Label(bar, text=f"قاعدة البيانات: {DB_PATH.name}", foreground="#6e7681").pack(side="right")
        self.status = ttk.Label(bar, text="جاهز", foreground="#1565c0")
        self.status.pack(side="left")

        self._build_materials(self.tab_materials)
        self._build_room(self.tab_room)
        self._build_corridor(self.tab_corridor)
        self._build_wall(self.tab_wall)
        self._build_invoice(self.tab_invoice)
        self._build_saved(self.tab_saved)
        self._build_settings(self.tab_settings)

        bar.pack(fill="x")

    # -------------------------------------------------- materials
    def _build_materials(self, parent):
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(0, weight=1)
        cols = [("code", "الرمز", "center"), ("nom", "التسمية", "w"),
                ("unite", "الوحدة", "center"), ("prix", "سعر الوحدة", "e")]
        self.mat_tree = self._tree(parent, cols, [120, 460, 120, 160], height=15)
        self.mat_tree.grid(row=0, column=0, sticky="nsew")
        self.mat_tree.bind("<<TreeviewSelect>>", self._mat_select)

        form = ttk.LabelFrame(parent, text="إضافة / تعديل مادة", padding=12)
        form.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        for i in range(8):
            form.columnconfigure(i, weight=1 if i in (1, 3, 5) else 0)
        self.m_code = tk.StringVar()
        self.m_nom = tk.StringVar()
        self.m_unite = tk.StringVar()
        self.m_prix = tk.StringVar()
        ttk.Label(form, text="الرمز:").grid(row=0, column=0, padx=4, pady=4, sticky="e")
        ttk.Entry(form, textvariable=self.m_code).grid(row=0, column=1, padx=4, sticky="ew")
        ttk.Label(form, text="التسمية:").grid(row=0, column=2, padx=4, sticky="e")
        ttk.Entry(form, textvariable=self.m_nom).grid(row=0, column=3, padx=4, sticky="ew")
        ttk.Label(form, text="الوحدة:").grid(row=0, column=4, padx=4, sticky="e")
        ttk.Entry(form, textvariable=self.m_unite, width=14).grid(row=0, column=5, padx=4, sticky="ew")
        ttk.Label(form, text="السعر:").grid(row=0, column=6, padx=4, sticky="e")
        ttk.Entry(form, textvariable=self.m_prix, width=14).grid(row=0, column=7, padx=4, sticky="ew")
        btns = ttk.Frame(form)
        btns.grid(row=1, column=0, columnspan=8, pady=(10, 0), sticky="e")
        ttk.Button(btns, text="إضافة", style="Accent.TButton", command=self._mat_add).pack(side="right", padx=3)
        ttk.Button(btns, text="تعديل", command=self._mat_update).pack(side="right", padx=3)
        ttk.Button(btns, text="حذف", command=self._mat_delete).pack(side="right", padx=3)
        ttk.Button(btns, text="تفريغ الحقول", command=self._mat_clear).pack(side="right", padx=3)
        self._refresh_materials()

    def _refresh_materials(self):
        rows = [[m["code"], m["nom"], m["unite"], f"{float(m['prix']):,.2f}"] for m in self.db.materials()]
        self._fill(self.mat_tree, rows)
        self.status.config(text=f"عدد المواد: {len(rows)}")

    def _mat_select(self, _event=None):
        sel = self.mat_tree.selection()
        if not sel:
            return
        vals = self.mat_tree.item(sel[0], "values")
        self.m_code.set(vals[0])
        self.m_nom.set(vals[1])
        self.m_unite.set(vals[2])
        self.m_prix.set(str(pf(vals[3])))

    def _mat_add(self):
        code = self.m_code.get().strip()
        nom = self.m_nom.get().strip()
        if not code or not nom:
            messagebox.showwarning("تنبيه", "الرمز والتسمية مطلوبان.", parent=self)
            return
        self.db.save_material(code, nom, self.m_unite.get().strip(), pf(self.m_prix.get()))
        self._refresh_materials()
        self.status.config(text=f"تم حفظ المادة: {nom}")

    def _mat_update(self):
        if not self.m_code.get().strip():
            messagebox.showinfo("معلومة", "اختر مادة من الجدول أولاً.", parent=self)
            return
        self._mat_add()

    def _mat_delete(self):
        code = self.m_code.get().strip()
        if not code:
            messagebox.showinfo("معلومة", "اختر مادة من الجدول أولاً.", parent=self)
            return
        if messagebox.askyesno("تأكيد", f"حذف المادة {code} ؟", parent=self):
            self.db.delete_material(code)
            self._mat_clear()
            self._refresh_materials()

    def _mat_clear(self):
        for var in (self.m_code, self.m_nom, self.m_unite, self.m_prix):
            var.set("")
        self.mat_tree.selection_remove(*self.mat_tree.selection())

    # -------------------------------------------------- room
    def _build_room(self, parent):
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(3, weight=1)
        ttk.Label(parent, text="حساب متطلبات الغرفة (سقف Placoplatre)", style="Title.TLabel").grid(
            row=0, column=0, sticky="w")
        inp = ttk.LabelFrame(parent, text="بيانات الغرفة", padding=12)
        inp.grid(row=1, column=0, sticky="ew", pady=8)
        self.r_nom = tk.StringVar(value="")
        self.r_l = tk.StringVar()
        self.r_w = tk.StringVar()
        self.r_sens = tk.StringVar(value="على الطول (Fourrure بطول الغرفة)")
        self.r_sec = tk.StringVar(value="0")
        ttk.Label(inp, text="التسمية:").grid(row=0, column=0, padx=4, sticky="e")
        ttk.Entry(inp, textvariable=self.r_nom, width=22).grid(row=0, column=1, padx=4, sticky="w")
        ttk.Label(inp, text="الطول (م):").grid(row=0, column=2, padx=4, sticky="e")
        ttk.Entry(inp, textvariable=self.r_l, width=12).grid(row=0, column=3, padx=4, sticky="w")
        ttk.Label(inp, text="العرض (م):").grid(row=0, column=4, padx=4, sticky="e")
        ttk.Entry(inp, textvariable=self.r_w, width=12).grid(row=0, column=5, padx=4, sticky="w")
        ttk.Label(inp, text="اتجاه Fourrure:").grid(row=1, column=0, padx=4, pady=6, sticky="e")
        ttk.Combobox(inp, textvariable=self.r_sens, width=30, state="readonly", values=[
            "على الطول (Fourrure بطول الغرفة)", "على العرض (Fourrure بعرض الغرفة)"]).grid(
            row=1, column=1, columnspan=3, padx=4, sticky="w")
        ttk.Label(inp, text="نسبة أمان الألواح (%):").grid(row=1, column=4, padx=4, sticky="e")
        ttk.Entry(inp, textvariable=self.r_sec, width=12).grid(row=1, column=5, padx=4, sticky="w")
        act = ttk.Frame(inp)
        act.grid(row=2, column=0, columnspan=6, pady=(10, 0), sticky="e")
        ttk.Button(act, text="احسب", style="Accent.TButton", command=self._calc_room).pack(side="right", padx=3)
        ttk.Button(act, text="أضف إلى الفاتورة", command=self._add_room).pack(side="right", padx=3)

        self.room_metrics = ttk.LabelFrame(parent, text="النتائج", padding=10)
        self.room_metrics.grid(row=2, column=0, sticky="ew")
        self.room_metrics_labels = {}
        names = [("surface", "المساحة (م²)"), ("perimetre", "المحيط (م)"), ("plaques", "ألواح BA13"),
                 ("cornieres", "Cornière"), ("lignes", "صفوف Fourrure"), ("points", "نقاط التعليق"),
                 ("chevilles", "Cheville à frapper")]
        for i, (key, lab) in enumerate(names):
            f = ttk.Frame(self.room_metrics)
            f.grid(row=0, column=i, padx=8, pady=2)
            ttk.Label(f, text=lab, foreground="#6e7681").pack()
            v = ttk.Label(f, text="-", style="Metric.TLabel")
            v.pack()
            self.room_metrics_labels[key] = v

        cols = [("nom", "المادة", "w"), ("qte", "الكمية", "center"), ("unite", "الوحدة", "center")]
        self.room_tree = self._tree(parent, cols, [520, 130, 130], height=9)
        self.room_tree.grid(row=3, column=0, sticky="nsew", pady=(8, 0))

    def _calc_room(self):
        l, w = pf(self.r_l.get()), pf(self.r_w.get())
        if l <= 0 or w <= 0:
            messagebox.showwarning("تنبيه", "أدخل الطول والعرض (أكبر من صفر).", parent=self)
            return None
        sens = "longueur" if self.r_sens.get().startswith("على الطول") else "largeur"
        res = calculer_piece(l, w, sens, self.standards, pf(self.r_sec.get()))
        self._room_result = res
        m = self.room_metrics_labels
        m["surface"].config(text=f"{res['surface']:.2f}")
        m["perimetre"].config(text=f"{res['perimetre']:.2f}")
        m["plaques"].config(text=str(res["plaques"]))
        m["cornieres"].config(text=str(res["cornieres"]))
        m["lignes"].config(text=str(res["lignes_fourrure"]))
        m["points"].config(text=str(res["points_suspension"]))
        m["chevilles"].config(text=str(res["chevilles_frapper"]))
        self._show_lines(self.room_tree, res)
        self.status.config(text=f"تم حساب الغرفة: {res['surface']:.2f} م²")
        return res

    def _add_room(self):
        res = self._calc_room()
        if res is None:
            return
        l, w = pf(self.r_l.get()), pf(self.r_w.get())
        sens = "longueur" if self.r_sens.get().startswith("على الطول") else "largeur"
        self.items.append({
            "type": "piece", "nom": self.r_nom.get().strip() or f"غرفة {len(self.items) + 1}",
            "longueur": l, "largeur": w, "sens": sens, "securite": pf(self.r_sec.get()),
        })
        self._refresh_elements()
        self.status.config(text="أُضيفت الغرفة إلى الفاتورة.")

    # -------------------------------------------------- corridor
    def _build_corridor(self, parent):
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(3, weight=1)
        ttk.Label(parent, text="حساب متطلبات الممر (نظام Ray & Montant)", style="Title.TLabel").grid(
            row=0, column=0, sticky="w")
        inp = ttk.LabelFrame(parent, text="بيانات الممر", padding=12)
        inp.grid(row=1, column=0, sticky="ew", pady=8)
        self.c_nom = tk.StringVar()
        self.c_l = tk.StringVar()
        self.c_w = tk.StringVar()
        self.c_sec = tk.StringVar(value="0")
        ttk.Label(inp, text="التسمية:").grid(row=0, column=0, padx=4, sticky="e")
        ttk.Entry(inp, textvariable=self.c_nom, width=22).grid(row=0, column=1, padx=4, sticky="w")
        ttk.Label(inp, text="الطول (م):").grid(row=0, column=2, padx=4, sticky="e")
        ttk.Entry(inp, textvariable=self.c_l, width=12).grid(row=0, column=3, padx=4, sticky="w")
        ttk.Label(inp, text="العرض (م):").grid(row=0, column=4, padx=4, sticky="e")
        ttk.Entry(inp, textvariable=self.c_w, width=12).grid(row=0, column=5, padx=4, sticky="w")
        ttk.Label(inp, text="نسبة أمان الألواح (%):").grid(row=1, column=0, padx=4, pady=6, sticky="e")
        ttk.Entry(inp, textvariable=self.c_sec, width=12).grid(row=1, column=1, padx=4, sticky="w")
        ttk.Label(inp, text="ملاحظة: الممرات بدون معلقات (تثبيت مباشر)", foreground="#6e7681").grid(
            row=1, column=2, columnspan=4, sticky="w")
        act = ttk.Frame(inp)
        act.grid(row=2, column=0, columnspan=6, pady=(10, 0), sticky="e")
        ttk.Button(act, text="احسب", style="Accent.TButton", command=self._calc_corridor).pack(side="right", padx=3)
        ttk.Button(act, text="أضف إلى الفاتورة", command=self._add_corridor).pack(side="right", padx=3)

        self.cor_metrics = ttk.LabelFrame(parent, text="النتائج", padding=10)
        self.cor_metrics.grid(row=2, column=0, sticky="ew")
        self.cor_metrics_labels = {}
        names = [("surface", "المساحة (م²)"), ("perimetre", "المحيط (م)"), ("plaques", "ألواح BA13"),
                 ("cornieres", "Cornière"), ("ray", "Ray 48"), ("montant", "Montant 48"),
                 ("chevilles", "Cheville à frapper")]
        for i, (key, lab) in enumerate(names):
            f = ttk.Frame(self.cor_metrics)
            f.grid(row=0, column=i, padx=8, pady=2)
            ttk.Label(f, text=lab, foreground="#6e7681").pack()
            v = ttk.Label(f, text="-", style="Metric.TLabel")
            v.pack()
            self.cor_metrics_labels[key] = v

        cols = [("nom", "المادة", "w"), ("qte", "الكمية", "center"), ("unite", "الوحدة", "center")]
        self.cor_tree = self._tree(parent, cols, [520, 130, 130], height=9)
        self.cor_tree.grid(row=3, column=0, sticky="nsew", pady=(8, 0))

    def _calc_corridor(self):
        l, w = pf(self.c_l.get()), pf(self.c_w.get())
        if l <= 0 or w <= 0:
            messagebox.showwarning("تنبيه", "أدخل الطول والعرض (أكبر من صفر).", parent=self)
            return None
        res = calculer_couloir(l, w, self.standards, pf(self.c_sec.get()))
        self._cor_result = res
        m = self.cor_metrics_labels
        m["surface"].config(text=f"{res['surface']:.2f}")
        m["perimetre"].config(text=f"{res['perimetre']:.2f}")
        m["plaques"].config(text=str(res["plaques"]))
        m["cornieres"].config(text=str(res["cornieres"]))
        m["ray"].config(text=str(res["ray"]))
        m["montant"].config(text=str(res["montant"]))
        m["chevilles"].config(text=str(res["chevilles_frapper"]))
        self._show_lines(self.cor_tree, res)
        self.status.config(text=f"تم حساب الممر: {res['surface']:.2f} م²")
        return res

    def _add_corridor(self):
        res = self._calc_corridor()
        if res is None:
            return
        self.items.append({
            "type": "couloir", "nom": self.c_nom.get().strip() or f"ممر {len(self.items) + 1}",
            "longueur": pf(self.c_l.get()), "largeur": pf(self.c_w.get()),
            "securite": pf(self.c_sec.get()),
        })
        self._refresh_elements()
        self.status.config(text="أُضيف الممر إلى الفاتورة.")

    # -------------------------------------------------- جدار فاصل
    def _build_wall(self, parent):
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(3, weight=1)
        ttk.Label(parent, text="حساب الجدار الفاصل (Cloison de séparation)", style="Title.TLabel").grid(
            row=0, column=0, sticky="w")
        inp = ttk.LabelFrame(parent, text="بيانات الجدار", padding=12)
        inp.grid(row=1, column=0, sticky="ew", pady=8)
        self.w_nom = tk.StringVar()
        self.w_l = tk.StringVar()
        self.w_h = tk.StringVar(value="2.60")
        self.w_sec = tk.StringVar(value="0")
        self.w_double = tk.BooleanVar(value=True)
        ttk.Label(inp, text="التسمية:").grid(row=0, column=0, padx=4, sticky="e")
        ttk.Entry(inp, textvariable=self.w_nom, width=22).grid(row=0, column=1, padx=4, sticky="w")
        ttk.Label(inp, text="طول الجدار (م):").grid(row=0, column=2, padx=4, sticky="e")
        ttk.Entry(inp, textvariable=self.w_l, width=12).grid(row=0, column=3, padx=4, sticky="w")
        ttk.Label(inp, text="ارتفاع الجدار (م):").grid(row=0, column=4, padx=4, sticky="e")
        ttk.Entry(inp, textvariable=self.w_h, width=12).grid(row=0, column=5, padx=4, sticky="w")
        ttk.Checkbutton(inp, text="تغليف من جهتين (Double parement)", variable=self.w_double).grid(
            row=1, column=0, columnspan=3, padx=4, pady=6, sticky="w")
        ttk.Label(inp, text="نسبة أمان الألواح (%):").grid(row=1, column=4, padx=4, sticky="e")
        ttk.Entry(inp, textvariable=self.w_sec, width=12).grid(row=1, column=5, padx=4, sticky="w")
        act = ttk.Frame(inp)
        act.grid(row=2, column=0, columnspan=6, pady=(10, 0), sticky="e")
        ttk.Button(act, text="احسب", style="Accent.TButton", command=self._calc_wall).pack(side="right", padx=3)
        ttk.Button(act, text="أضف إلى الفاتورة", command=self._add_wall).pack(side="right", padx=3)

        self.wall_metrics = ttk.LabelFrame(parent, text="النتائج", padding=10)
        self.wall_metrics.grid(row=2, column=0, sticky="ew")
        self.wall_metrics_labels = {}
        names = [("surface", "مساحة الجدار (م²)"), ("nb_montants", "عدد الأعمدة"), ("rail", "Rail 48"),
                 ("montant", "Montant 48"), ("plaques", "ألواح BA13"), ("chevilles", "Cheville à frapper")]
        for i, (key, lab) in enumerate(names):
            f = ttk.Frame(self.wall_metrics)
            f.grid(row=0, column=i, padx=8, pady=2)
            ttk.Label(f, text=lab, foreground="#6e7681").pack()
            v = ttk.Label(f, text="-", style="Metric.TLabel")
            v.pack()
            self.wall_metrics_labels[key] = v

        cols = [("nom", "المادة", "w"), ("qte", "الكمية", "center"), ("unite", "الوحدة", "center")]
        self.wall_tree = self._tree(parent, cols, [520, 130, 130], height=9)
        self.wall_tree.grid(row=3, column=0, sticky="nsew", pady=(8, 0))

    def _calc_wall(self):
        l, h = pf(self.w_l.get()), pf(self.w_h.get())
        if l <= 0 or h <= 0:
            messagebox.showwarning("تنبيه", "أدخل طول الجدار وارتفاعه (أكبر من صفر).", parent=self)
            return None
        res = calculer_cloison(l, h, self.w_double.get(), self.standards, pf(self.w_sec.get()))
        self._wall_result = res
        m = self.wall_metrics_labels
        m["surface"].config(text=f"{res['surface']:.2f}")
        m["nb_montants"].config(text=str(res["nb_montants"]))
        m["rail"].config(text=str(res["rail"]))
        m["montant"].config(text=str(res["montant"]))
        m["plaques"].config(text=str(res["plaques"]))
        m["chevilles"].config(text=str(res["chevilles_frapper"]))
        self._show_lines(self.wall_tree, res)
        self.status.config(text=f"تم حساب الجدار: {res['surface']:.2f} م²")
        return res

    def _add_wall(self):
        res = self._calc_wall()
        if res is None:
            return
        self.items.append({
            "type": "cloison", "nom": self.w_nom.get().strip() or f"جدار {len(self.items) + 1}",
            "longueur": pf(self.w_l.get()), "hauteur": pf(self.w_h.get()),
            "double": self.w_double.get(), "securite": pf(self.w_sec.get()),
        })
        self._refresh_elements()
        self.status.config(text="أُضيف الجدار إلى الفاتورة.")

    def _show_lines(self, tree, res):
        _, infos = self._mat_maps()
        rows = []
        for code, qte in aplatir(res).items():
            info = infos.get(code, {})
            rows.append([info.get("nom", code), qte, info.get("unite", "")])
        self._fill(tree, rows)

    # -------------------------------------------------- الفاتورة
    def _build_invoice(self, parent):
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(1, weight=1)
        parent.rowconfigure(5, weight=1)

        top = ttk.Frame(parent)
        top.grid(row=0, column=0, sticky="ew")
        ttk.Label(top, text="عناصر الفاتورة", style="Title.TLabel").pack(side="right")
        ttk.Button(top, text="مسح الكل", command=self._clear_items).pack(side="left", padx=3)
        ttk.Button(top, text="حذف العنصر المحدد", command=self._remove_item).pack(side="left", padx=3)

        cols = [("nom", "التسمية", "w"), ("type", "النوع", "center"), ("l", "الطول", "center"),
                ("w", "العرض", "center"), ("surf", "المساحة (م²)", "center")]
        self.el_tree = self._tree(parent, cols, [360, 130, 90, 90, 130], height=7)
        self.el_tree.grid(row=1, column=0, sticky="nsew", pady=(6, 8))

        meta = ttk.LabelFrame(parent, text="معلومات الفاتورة", padding=10)
        meta.grid(row=2, column=0, sticky="ew")
        self.f_numero = tk.StringVar(value=f"DEVIS-{date.today():%Y%m%d}")
        self.f_client = tk.StringVar()
        self.f_chantier = tk.StringVar()
        self.f_date = tk.StringVar(value=date.today().isoformat())
        self.f_marge = tk.StringVar(value="10")
        fields = [("رقم الفاتورة:", self.f_numero), ("الزبون:", self.f_client),
                  ("الورشة:", self.f_chantier), ("التاريخ:", self.f_date), ("نسبة الهيار %:", self.f_marge)]
        for i, (lab, var) in enumerate(fields):
            ttk.Label(meta, text=lab).grid(row=0, column=i * 2, padx=4, pady=4, sticky="e")
            ttk.Entry(meta, textvariable=var, width=16).grid(row=0, column=i * 2 + 1, padx=4, sticky="w")

        act = ttk.Frame(parent)
        act.grid(row=3, column=0, sticky="ew", pady=8)
        ttk.Button(act, text="حساب الفاتورة", style="Accent.TButton", command=self._compute).pack(side="right", padx=3)
        ttk.Button(act, text="حفظ الفاتورة", command=self._save_invoice).pack(side="right", padx=3)
        ttk.Button(act, text="تصدير PDF", command=self._export_pdf).pack(side="right", padx=3)
        ttk.Button(act, text="طباعة", command=self._print_pdf).pack(side="right", padx=3)
        ttk.Button(act, text="فاتورة جديدة", command=self._new_invoice).pack(side="right", padx=3)

        invhead = ttk.Frame(parent)
        invhead.grid(row=4, column=0, sticky="ew", pady=(6, 0))
        ttk.Label(invhead, text="بنود الفاتورة (قابلة للتعديل المباشر)", style="Title.TLabel").pack(side="right")
        ttk.Button(invhead, text="حذف السطر المحدد", command=self._delete_invoice_line).pack(side="left", padx=3)
        ttk.Label(invhead, text="انقر نقراً مزدوجاً على التسمية / الكمية / السعر لتعديله مباشرة",
                  foreground="#6e7681").pack(side="left", padx=10)

        cols2 = [("des", "التسمية", "w"), ("un", "الوحدة", "center"), ("q", "الكمية", "center"),
                 ("qm", "الكمية + هيار", "center"), ("pu", "سعر الوحدة", "center"), ("mt", "المبلغ", "center")]
        self.inv_tree = self._tree(parent, cols2, [360, 90, 90, 110, 120, 130], height=8)
        self.inv_tree.grid(row=5, column=0, sticky="nsew", pady=(4, 4))
        self.inv_tree.bind("<Double-1>", self._on_invoice_dbl)

        cust = ttk.LabelFrame(parent, text="إضافة مادة / مصروف مخصص (نقل، يد عاملة، سلعة إضافية...)", padding=8)
        cust.grid(row=6, column=0, sticky="ew")
        self.cu_nom = tk.StringVar()
        self.cu_unite = tk.StringVar(value="وحدة")
        self.cu_qte = tk.StringVar(value="1")
        self.cu_pu = tk.StringVar(value="0")
        ttk.Label(cust, text="التسمية:").grid(row=0, column=0, padx=4, sticky="e")
        ttk.Entry(cust, textvariable=self.cu_nom, width=24).grid(row=0, column=1, padx=4, sticky="w")
        ttk.Label(cust, text="الوحدة:").grid(row=0, column=2, padx=4, sticky="e")
        ttk.Entry(cust, textvariable=self.cu_unite, width=10).grid(row=0, column=3, padx=4, sticky="w")
        ttk.Label(cust, text="الكمية:").grid(row=0, column=4, padx=4, sticky="e")
        ttk.Entry(cust, textvariable=self.cu_qte, width=8).grid(row=0, column=5, padx=4, sticky="w")
        ttk.Label(cust, text="السعر:").grid(row=0, column=6, padx=4, sticky="e")
        ttk.Entry(cust, textvariable=self.cu_pu, width=12).grid(row=0, column=7, padx=4, sticky="w")
        ttk.Button(cust, text="إضافة سطر", style="Accent.TButton", command=self._add_custom_line).grid(
            row=0, column=8, padx=8, sticky="w")

        tot = ttk.Frame(parent)
        tot.grid(row=7, column=0, sticky="ew", pady=(6, 0))
        self.lbl_brut = ttk.Label(tot, text="المجموع قبل الهيار: 0.00", style="Metric.TLabel")
        self.lbl_brut.pack(side="right", padx=16)
        self.lbl_marge = ttk.Label(tot, text="قيمة الهيار: 0.00", style="Metric.TLabel")
        self.lbl_marge.pack(side="right", padx=16)
        self.lbl_total = ttk.Label(tot, text="المجموع العام: 0.00", style="Total.TLabel")
        self.lbl_total.pack(side="right", padx=16)
        self._refresh_elements()

    def _refresh_elements(self):
        rows = []
        for it in self.items:
            if it["type"] == "cloison":
                surf = it["longueur"] * it["hauteur"]
                rows.append([it["nom"], "جدار", f"{it['longueur']:.2f}", f"{it['hauteur']:.2f}", f"{surf:.2f}"])
            else:
                surf = it["longueur"] * it["largeur"]
                typ = "ممر" if it["type"] == "couloir" else "غرفة"
                rows.append([it["nom"], typ, f"{it['longueur']:.2f}", f"{it['largeur']:.2f}", f"{surf:.2f}"])
        self._fill(self.el_tree, rows)

    def _remove_item(self):
        sel = self.el_tree.selection()
        if not sel:
            return
        idx = self.el_tree.index(sel[0])
        del self.items[idx]
        self._refresh_elements()
        if self.aggregate is not None:
            self._compute()

    def _clear_items(self):
        if self.items or self.custom_lines or self.overrides:
            if not messagebox.askyesno("تأكيد", "مسح كل العناصر والأسعار المعدّلة؟", parent=self):
                return
        self.items = []
        self.custom_lines = []
        self.overrides = {}
        self.removed = set()
        self._custom_seq = 0
        self.aggregate = None
        self._refresh_elements()
        self._fill(self.inv_tree, [])
        self._update_totals()
        self.status.config(text="تم مسح الكل.")

    # -------------------------------------------------- تعديل الفاتورة المباشر
    def _to_float(self, value, default=0.0):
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

    def _line_row(self, line):
        return [
            line.get("designation", ""), line.get("unite", ""),
            int(line.get("qte", 0)), int(line.get("qte_marge", 0)),
            f"{float(line.get('pu', 0.0)):,.2f}", f"{float(line.get('montant', 0.0)):,.2f}",
        ]

    def _recalc_line(self, line):
        line["montant"] = round(float(line.get("qte_marge", 0)) * float(line.get("pu", 0.0)), 2)

    def _refresh_invoice_table(self):
        rows = [self._line_row(l) for l in self.aggregate["lignes"]] if self.aggregate else []
        self._fill(self.inv_tree, rows)

    def _refresh_invoice_row(self, row, line):
        self.inv_tree.item(row, values=self._line_row(line))

    def _update_totals(self):
        devise = self.standards.get("devise", "دج")
        lignes = self.aggregate["lignes"] if self.aggregate else []
        brut = sum(float(l.get("qte", 0)) * float(l.get("pu", 0.0)) for l in lignes)
        total = sum(float(l.get("montant", 0.0)) for l in lignes)
        self.lbl_brut.config(text=f"المجموع قبل الهيار: {brut:,.2f} {devise}")
        self.lbl_marge.config(text=f"قيمة الهيار: {total - brut:,.2f} {devise}")
        self.lbl_total.config(text=f"المجموع العام: {total:,.2f} {devise}")
        if self.aggregate:
            self.aggregate["total_brut"] = round(brut, 2)
            self.aggregate["total_marge"] = round(total, 2)

    def _set_override(self, code, key, value):
        if not code or str(code).startswith("CUSTOM"):
            return
        self.overrides.setdefault(code, {})[key] = value

    def _on_invoice_dbl(self, event):
        self._begin_cell_edit(self.inv_tree, event, ("des", "q", "qm", "pu"), self._commit_invoice_cell)

    def _begin_cell_edit(self, tree, event, editable, committer):
        if tree.identify("region", event.x, event.y) != "cell":
            return
        col = tree.identify_column(event.x)
        row = tree.identify_row(event.y)
        if not col or not row:
            return
        cols = tree["columns"]
        idx = int(col[1:]) - 1
        if idx < 0 or idx >= len(cols):
            return
        col_id = cols[idx]
        if col_id not in editable:
            return
        bbox = tree.bbox(row, col)
        if not bbox:
            return
        x, y, w, h = bbox
        var = tk.StringVar(value=tree.set(row, col_id))
        entry = ttk.Entry(tree, textvariable=var, justify="center")
        entry.place(x=x, y=y, width=w, height=h)
        entry.focus_set()
        entry.select_range(0, tk.END)
        state = {"done": False}

        def commit(_event=None):
            if state["done"]:
                return
            state["done"] = True
            text = var.get()
            entry.destroy()
            committer(row, col_id, text)

        def cancel(_event=None):
            state["done"] = True
            entry.destroy()

        entry.bind("<Return>", commit)
        entry.bind("<KP_Enter>", commit)
        entry.bind("<FocusOut>", commit)
        entry.bind("<Escape>", cancel)

    def _commit_invoice_cell(self, row, col_id, value):
        if not self.aggregate:
            return
        try:
            idx = self.inv_tree.index(row)
        except tk.TclError:
            return
        lignes = self.aggregate["lignes"]
        if not (0 <= idx < len(lignes)):
            return
        line = lignes[idx]
        code = line.get("code")
        value = (value or "").strip()
        if col_id == "des":
            if value:
                line["designation"] = value
                self._set_override(code, "designation", value)
        elif col_id == "q":
            line["qte"] = int(round(self._to_float(value, line.get("qte", 0))))
            if not line.get("qm_manual"):
                marge = float(self.aggregate.get("marge_pct", 0))
                line["qte_marge"] = int(math.ceil(line["qte"] * (1.0 + marge / 100.0)))
            self._set_override(code, "qte", line["qte"])
        elif col_id == "qm":
            line["qte_marge"] = int(round(self._to_float(value, line.get("qte_marge", 0))))
            line["qm_manual"] = True
            self._set_override(code, "qte_marge", line["qte_marge"])
        elif col_id == "pu":
            line["pu"] = self._to_float(value, line.get("pu", 0.0))
            self._set_override(code, "pu", line["pu"])
        self._recalc_line(line)
        self._refresh_invoice_row(row, line)
        self._update_totals()
        self.status.config(text="تم تحديث البند وتحديث المجموع تلقائياً.")

    def _add_custom_line(self):
        nom = self.cu_nom.get().strip()
        if not nom:
            messagebox.showwarning("تنبيه", "أدخل تسمية المادة أو المصروف.", parent=self)
            return
        self._custom_seq += 1
        qte = self._to_float(self.cu_qte.get(), 1) or 1
        line = {
            "code": f"CUSTOM{self._custom_seq}", "custom": True,
            "designation": nom, "unite": self.cu_unite.get().strip() or "وحدة",
            "qte": int(round(qte)), "qte_marge": int(round(qte)), "qm_manual": True,
            "pu": self._to_float(self.cu_pu.get(), 0.0), "montant": 0.0,
        }
        self.custom_lines.append(line)
        self.cu_nom.set("")
        self.cu_unite.set("وحدة")
        self.cu_qte.set("1")
        self.cu_pu.set("0")
        self._compute()
        self.status.config(text=f"أُضيف سطر مخصص: {nom}")

    def _delete_invoice_line(self):
        sel = self.inv_tree.selection()
        if not sel or not self.aggregate:
            messagebox.showinfo("معلومة", "اختر سطراً من جدول الفاتورة.", parent=self)
            return
        idx = self.inv_tree.index(sel[0])
        lignes = self.aggregate["lignes"]
        if not (0 <= idx < len(lignes)):
            return
        line = lignes[idx]
        code = line.get("code")
        if line.get("custom"):
            self.custom_lines = [c for c in self.custom_lines if c.get("code") != code]
        elif code:
            self.removed.add(code)
            self.overrides.pop(code, None)
        del lignes[idx]
        self._refresh_invoice_table()
        self._update_totals()
        self.status.config(text="تم حذف السطر.")

    def _compute(self):
        if not self.items and not self.custom_lines:
            messagebox.showinfo("معلومة", "أضف غرفاً أو ممرات أو جدراناً أولاً.", parent=self)
            return None
        prix, infos = self._mat_maps()
        marge = pf(self.f_marge.get(), 10.0)
        agg = agreger(self.items, self.standards, prix, infos, marge)
        lignes = []
        for line in agg["lignes"]:
            if line["code"] in self.removed:
                continue
            ov = self.overrides.get(line["code"])
            if ov:
                line.update(ov)
                if "qte_marge" in ov:
                    line["qm_manual"] = True
            self._recalc_line(line)
            lignes.append(line)
        for cl in self.custom_lines:
            line = dict(cl)
            self._recalc_line(line)
            lignes.append(line)
        agg["lignes"] = lignes
        agg["total_brut"] = round(sum(float(l.get("qte", 0)) * float(l.get("pu", 0.0)) for l in lignes), 2)
        agg["total_marge"] = round(sum(float(l.get("montant", 0.0)) for l in lignes), 2)
        self.aggregate = agg
        self._refresh_invoice_table()
        self._update_totals()
        self.status.config(text=f"تم حساب الفاتورة - {agg['surface_totale']:.2f} م²")
        return agg

    def _meta(self):
        return {
            "numero": self.f_numero.get().strip() or "DEVIS",
            "client": self.f_client.get().strip(),
            "chantier": self.f_chantier.get().strip(),
            "date": self.f_date.get().strip() or date.today().isoformat(),
            "marge_pct": pf(self.f_marge.get(), 10.0),
            "type": "عرض أسعار / DEVIS",
            "entreprise": self.standards.get("entreprise", ""),
            "telephone": self.standards.get("telephone", ""),
            "total": 0.0,
        }

    def _save_invoice(self):
        agg = self.aggregate or self._compute()
        if not agg:
            return
        meta = self._meta()
        meta["total"] = agg["total_marge"]
        self.db.save_invoice(meta, agg["lignes"])
        self._refresh_saved()
        self.status.config(text=f"تم حفظ الفاتورة: {meta['numero']}")
        messagebox.showinfo("تم", f"تم حفظ الفاتورة {meta['numero']} في قاعدة البيانات.", parent=self)

    def _export_pdf(self):
        agg = self.aggregate or self._compute()
        if not agg:
            return
        meta = self._meta()
        path = filedialog.asksaveasfilename(
            parent=self, title="حفظ الفاتورة PDF", defaultextension=".pdf",
            initialfile=f"{meta['numero']}.pdf", filetypes=[("PDF", "*.pdf")])
        if not path:
            return
        self._write_pdf(path, meta, agg)
        self.status.config(text=f"تم تصدير: {Path(path).name}")
        if messagebox.askyesno("تم", "تم إنشاء ملف PDF. هل تريد فتحه؟", parent=self):
            try:
                os.startfile(path)
            except OSError:
                pass

    def _print_pdf(self):
        agg = self.aggregate or self._compute()
        if not agg:
            return
        meta = self._meta()
        path = Path(tempfile.gettempdir()) / f"{meta['numero']}.pdf"
        self._write_pdf(str(path), meta, agg)
        try:
            os.startfile(str(path), "print")
            self.status.config(text="أُرسل إلى الطابعة.")
        except OSError:
            webbrowser.open(path.as_uri())

    def _write_pdf(self, path, meta, agg):
        devise = self.standards.get("devise", "دج")
        gen_pdf(path, meta, agg["lignes"], agg["total_brut"], agg["marge_pct"], agg["total_marge"], devise)

    def _new_invoice(self):
        self.items = []
        self.aggregate = None
        self.overrides = {}
        self.custom_lines = []
        self.removed = set()
        self._custom_seq = 0
        self.f_numero.set(f"DEVIS-{date.today():%Y%m%d}")
        self.f_client.set("")
        self.f_chantier.set("")
        self.f_date.set(date.today().isoformat())
        self.f_marge.set("10")
        self._refresh_elements()
        self._fill(self.inv_tree, [])
        self._update_totals()
        self.status.config(text="فاتورة جديدة.")

    # -------------------------------------------------- saved invoices
    def _build_saved(self, parent):
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(1, weight=1)
        top = ttk.Frame(parent)
        top.grid(row=0, column=0, sticky="ew")
        ttk.Label(top, text="الفواتير المحفوظة", style="Title.TLabel").pack(side="right")
        ttk.Button(top, text="حذف", command=self._delete_saved).pack(side="left", padx=3)
        ttk.Button(top, text="تصدير PDF", command=self._export_saved).pack(side="left", padx=3)
        ttk.Button(top, text="عرض التفاصيل", style="Accent.TButton", command=self._view_saved).pack(side="left", padx=3)
        ttk.Button(top, text="تحديث", command=self._refresh_saved).pack(side="left", padx=3)
        cols = [("id", "الرقم", "center"), ("num", "رقم الفاتورة", "w"), ("client", "الزبون", "w"),
                ("chantier", "الورشة", "w"), ("date", "التاريخ", "center"), ("total", "المجموع", "e")]
        self.saved_tree = self._tree(parent, cols, [80, 200, 200, 200, 120, 160], height=16)
        self.saved_tree.grid(row=1, column=0, sticky="nsew", pady=(6, 0))
        self._refresh_saved()

    def _refresh_saved(self):
        devise = self.standards.get("devise", "دج")
        rows = [[inv["id"], inv["numero"], inv["client"], inv["chantier"], inv["date"],
                 f"{inv['total']:,.2f} {devise}"] for inv in self.db.list_invoices()]
        self._fill(self.saved_tree, rows)

    def _selected_invoice_id(self):
        sel = self.saved_tree.selection()
        if not sel:
            messagebox.showinfo("معلومة", "اختر فاتورة من الجدول.", parent=self)
            return None
        return int(self.saved_tree.item(sel[0], "values")[0])

    def _view_saved(self):
        inv_id = self._selected_invoice_id()
        if inv_id is None:
            return
        inv = next((i for i in self.db.list_invoices() if i["id"] == inv_id), None)
        lignes = self.db.invoice_items(inv_id)
        win = tk.Toplevel(self)
        win.title(f"تفاصيل الفاتورة {inv['numero']}")
        win.geometry("760x560")
        win.transient(self)
        info = ttk.Label(win, padding=10, justify="right", font=("Segoe UI", 10, "bold"),
                         text=f"رقم: {inv['numero']}    |    الزبون: {inv['client']}\n"
                              f"الورشة: {inv['chantier']}    |    التاريخ: {inv['date']}")
        info.pack(fill="x")
        cols = [("des", "التسمية", "w"), ("un", "الوحدة", "center"), ("q", "الكمية", "center"),
                ("qm", "الكمية + هيار", "center"), ("pu", "سعر الوحدة", "center"), ("mt", "المبلغ", "center")]
        tree = self._tree(win, cols, [300, 90, 80, 110, 110, 120], height=16)
        tree.pack(fill="both", expand=True, padx=10, pady=6)
        self._fill(tree, [[l["designation"], l["unite"], l["qte"], l["qte_marge"],
                           f"{l['pu']:,.2f}", f"{l['montant']:,.2f}"] for l in lignes])
        devise = self.standards.get("devise", "دج")
        ttk.Label(win, text=f"المجموع العام: {inv['total']:,.2f} {devise}", style="Total.TLabel",
                  padding=10).pack(anchor="e")

    def _export_saved(self):
        inv_id = self._selected_invoice_id()
        if inv_id is None:
            return
        inv = next((i for i in self.db.list_invoices() if i["id"] == inv_id), None)
        lignes = self.db.invoice_items(inv_id)
        path = filedialog.asksaveasfilename(parent=self, title="حفظ الفاتورة PDF", defaultextension=".pdf",
                                            initialfile=f"{inv['numero']}.pdf", filetypes=[("PDF", "*.pdf")])
        if not path:
            return
        meta = {"numero": inv["numero"], "client": inv["client"], "chantier": inv["chantier"],
                "date": inv["date"], "type": "عرض أسعار / DEVIS",
                "entreprise": self.standards.get("entreprise", ""), "telephone": self.standards.get("telephone", "")}
        devise = self.standards.get("devise", "دج")
        gen_pdf(path, meta, lignes, inv["total"] / (1 + inv["marge_pct"] / 100) if inv["marge_pct"] else inv["total"],
                inv["marge_pct"], inv["total"], devise)
        self.status.config(text=f"تم تصدير: {Path(path).name}")

    def _delete_saved(self):
        inv_id = self._selected_invoice_id()
        if inv_id is None:
            return
        if messagebox.askyesno("تأكيد", "حذف هذه الفاتورة نهائياً؟", parent=self):
            self.db.delete_invoice(inv_id)
            self._refresh_saved()
            self.status.config(text="تم حذف الفاتورة.")

    # -------------------------------------------------- settings
    def _build_settings(self, parent):
        parent.columnconfigure(0, weight=1)
        ttk.Label(parent, text="المعايير الهندسية ومعلومات المؤسسة", style="Title.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 8))
        box = ttk.LabelFrame(parent, text="القيم المستخدمة تلقائياً في الحساب", padding=12)
        box.grid(row=1, column=0, sticky="ew")
        for i in range(4):
            box.columnconfigure(i, weight=1 if i % 2 else 0)
        self.setting_vars = {}
        for idx, (key, lab, kind) in enumerate(SETTING_LABELS):
            row, col = divmod(idx, 2)
            ttk.Label(box, text=lab + ":").grid(row=row, column=col * 2, padx=6, pady=5, sticky="e")
            var = tk.StringVar(value=str(self.standards.get(key, "")))
            self.setting_vars[key] = (var, kind)
            ttk.Entry(box, textvariable=var, width=22).grid(row=row, column=col * 2 + 1, padx=6, sticky="w")
        ttk.Button(parent, text="حفظ الإعدادات", style="Accent.TButton", command=self._save_settings).grid(
            row=2, column=0, sticky="e", pady=12)

    def _save_settings(self):
        std = dict(self.standards)
        for key, (var, kind) in self.setting_vars.items():
            raw = var.get().strip()
            if kind == "int":
                try:
                    std[key] = int(float(raw))
                except ValueError:
                    std[key] = std.get(key, 0)
            elif kind == "float":
                std[key] = pf(raw, std.get(key, 0.0))
            else:
                std[key] = raw
        self.standards = std
        self.db.save_settings(std)
        self.status.config(text="تم حفظ الإعدادات.")
        messagebox.showinfo("تم", "تم حفظ المعايير الهندسية.", parent=self)


def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
