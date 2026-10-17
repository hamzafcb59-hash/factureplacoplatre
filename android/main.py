# -*- coding: utf-8 -*-
"""Placoplatre BA13 - تطبيق أندرويد/سطح المكتب بواجهة Kivy.
يعتمد على placo_core.py للمحرّك الحسابي وقاعدة البيانات وملف PDF،
ويوفّر تعديلاً مباشراً على جدول الفاتورة مع تحديث فوري للمجموع.
"""

import math
import os
from pathlib import Path

from kivy.app import App
from kivy.clock import Clock
from kivy.core.text import LabelBase
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.properties import StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.checkbox import CheckBox
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.tabbedpanel import TabbedPanel, TabbedPanelItem
from kivy.uix.textinput import TextInput

import placo_core as core

Window.softinput_mode = "below_target"

BASE = Path(__file__).resolve().parent


def _font_paths():
    for base in (BASE, BASE / "assets"):
        reg = base / core.FONT_REG
        bold = base / core.FONT_BOLD
        if reg.exists():
            return reg, (bold if bold.exists() else reg)
    return None, None


_FREG, _FBOLD = _font_paths()
if _FREG:
    LabelBase.register(name="Roboto", fn_regular=str(_FREG), fn_bold=str(_FBOLD or _FREG))


def ar(text):
    return core.sh(text)


def L(text, **kw):
    kw.setdefault("font_size", dp(15))
    lbl = Label(text=ar(text), **kw)
    lbl.bind(size=lambda w, s: setattr(w, "text_size", (s[0], None)))
    return lbl


def B(text, cb=None, **kw):
    kw.setdefault("font_size", dp(15))
    b = Button(text=ar(text), size_hint_y=None, height=dp(46), **kw)
    if cb:
        b.bind(on_release=lambda *_: cb())
    return b


class ArabicInput(FloatLayout):
    """حقل إدخال يعرض النص العربي مشكّلاً ومتّصلاً داخل TextInput شفّاف.

    يبقى النص الحقيقي في ``self.text`` (غير مشكّل، صالح للتخزين)، بينما
    تعرض طبقة Label خلفية النص بعد تشكيله عبر arabic_reshaper + bidi.
    """

    text = StringProperty("")

    def __init__(self, value="", **kw):
        halign = kw.pop("halign", "right")
        kw.pop("multiline", None)
        font_size = kw.pop("font_size", dp(15))
        inp_filter = kw.pop("input_filter", None)
        kw.pop("size_hint_y", None)
        kw.pop("height", None)
        super().__init__(size_hint_y=None, height=dp(44), **kw)
        with self.canvas.before:
            Color(0.98, 0.98, 0.99, 1)
            self._bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._redraw, size=self._redraw)
        self.lbl = Label(text=ar(value), halign=halign, valign="middle",
                         color=(0.13, 0.15, 0.19, 1), font_size=font_size)
        self.lbl.bind(size=lambda w, s: setattr(w, "text_size", (s[0] - dp(10), None)))
        self.ti = TextInput(text=str(value), multiline=False, font_size=font_size,
                            foreground_color=(0, 0, 0, 0), cursor_color=(0.13, 0.35, 0.75, 1),
                            background_color=(0, 0, 0, 0), halign=halign)
        if inp_filter:
            self.ti.input_filter = inp_filter
        for w in (self.lbl, self.ti):
            w.size_hint = (1, 1)
            w.pos_hint = {"x": 0, "y": 0}
            self.add_widget(w)
        self.ti.bind(text=self._on_ti)
        self.bind(text=self._on_self)
        self.text = str(value)

    def _redraw(self, *_):
        self._bg.pos = self.pos
        self._bg.size = self.size

    def _on_ti(self, _inst, value):
        if self.text != value:
            self.text = value

    def _on_self(self, _inst, value):
        if self.ti.text != value:
            self.ti.text = value
        self.lbl.text = ar(value)


def TI(value="", **kw):
    return ArabicInput(value, **kw)


class Field(BoxLayout):
    def __init__(self, label, value="", label_w=0.55, **kw):
        super().__init__(orientation="horizontal", size_hint_y=None, height=dp(48),
                         spacing=dp(6), **kw)
        lab = L(label, halign="right", valign="middle", size_hint_x=label_w)
        lab.bind(size=lambda w, s: setattr(w, "text_size", (s[0] - dp(6), None)))
        self.ti = TI(value, size_hint_x=1 - label_w, halign="center")
        self.add_widget(lab)
        self.add_widget(self.ti)

    def get(self):
        return self.ti.text

    def set(self, v):
        self.ti.text = str(v)


def vscroll(content_height_pad=dp(10)):
    sv = ScrollView(do_scroll_x=False, bar_width=dp(3))
    box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(8), padding=dp(10))
    box.bind(minimum_height=box.setter("height"))
    sv.add_widget(box)
    return sv, box


class PlacoApp(App):
    title = "Placoblatre BA13"

    # ---------------------------------------------------------------- lifecycle
    def build(self):
        core.set_data_dir(self.user_data_dir)
        self.db = core.DB()
        self.standards = self.db.get_settings()
        self.items = []
        self.lines = []
        self._custom_seq = 0
        self.marge = 10.0
        self.agg = None
        self.row_entries = []

        panel = TabbedPanel(do_default_tab=True, tab_width=dp(100), tab_height=dp(44))
        self._tab(panel, "المواد", self.tab_materials)
        self._tab(panel, "سقف غرفة", self.tab_room)
        self._tab(panel, "سقف ممر", self.tab_corridor)
        self._tab(panel, "جدار فاصل", self.tab_wall)
        self._tab(panel, "الفاتورة", self.tab_invoice)
        self._tab(panel, "المحفوظة", self.tab_saved)
        self._tab(panel, "الإعدادات", self.tab_settings)
        return panel

    def _tab(self, panel, title, builder):
        item = TabbedPanelItem(text=ar(title))
        item.add_widget(builder())
        panel.add_widget(item)

    def _infos_prix(self):
        mats = self.db.materials()
        prix = {m["code"]: float(m["prix"]) for m in mats}
        infos = {m["code"]: {"nom": m["nom"], "unite": m["unite"]} for m in mats}
        return prix, infos

    # ---------------------------------------------------------------- materials
    def tab_materials(self):
        sv, box = vscroll()
        box.add_widget(L("المواد والأسعار (يمكن التعديل مباشرة)", size_hint_y=None, height=dp(34)))
        self.mat_box = box
        self._render_materials()
        return sv

    def _render_materials(self):
        self.mat_box.clear_widgets()
        self.mat_box.add_widget(L("المواد والأسعار (يمكن التعديل مباشرة)",
                                  size_hint_y=None, height=dp(34)))
        for m in self.db.materials():
            row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(48), spacing=dp(4))
            nom = TI(m["nom"], size_hint_x=0.42)
            unite = TI(m["unite"], size_hint_x=0.18, halign="center")
            prix = TI(f"{float(m['prix']):.2f}", size_hint_x=0.2, halign="center")
            save = B("حفظ", size_hint_x=0.1)
            dele = B("حذف", size_hint_x=0.1)
            code = m["code"]

            def on_save(_=None, c=code, n=nom, u=unite, p=prix):
                self.db.save_material(c, n.text, u.text, core.to_float(p.text, 0))
                self._toast(f"حُفظت المادة {c}")

            def on_del(_=None, c=code):
                self.db.delete_material(c)
                self._render_materials()

            save.bind(on_release=on_save)
            dele.bind(on_release=on_del)
            for w in (nom, unite, prix, save, dele):
                row.add_widget(w)
            self.mat_box.add_widget(row)

        add = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(48), spacing=dp(4))
        self.nm_code = TI("", size_hint_x=0.2, halign="center")
        self.nm_nom = TI("", size_hint_x=0.4)
        self.nm_unite = TI(" marcher ", size_hint_x=0.2, halign="center")
        self.nm_prix = TI("0", size_hint_x=0.2, halign="center")
        addbtn = B("+ إضافة مادة")
        addbtn.size_hint_y = None
        addbtn.bind(on_release=lambda *_: self._add_material())
        for w in (self.nm_code, self.nm_nom, self.nm_unite, self.nm_prix):
            add.add_widget(w)
        self.mat_box.add_widget(add)
        self.mat_box.add_widget(addbtn)

    def _add_material(self):
        code = self.nm_code.text.strip()
        if not code:
            self._toast("أدخل رمز المادة")
            return
        self.db.save_material(code, self.nm_nom.text.strip() or code,
                              self.nm_unite.text.strip() or "pièce",
                              core.to_float(self.nm_prix.text, 0))
        self._render_materials()
        self._toast(f"أُضيفت المادة {code}")

    # ---------------------------------------------------------------- room
    def tab_room(self):
        sv, box = vscroll()
        box.add_widget(L("حساب سقف الغرفة (Faux plafond)", size_hint_y=None, height=dp(34)))
        self.r_nom = Field("التسمية", "")
        self.r_l = Field("الطول (م)", "")
        self.r_w = Field("العرض (م)", "")
        box.add_widget(self.r_nom)
        box.add_widget(self.r_l)
        box.add_widget(self.r_w)
        sensrow = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(48), spacing=dp(6))
        lab = L("اتجاه Fourrure", halign="right", size_hint_x=0.55)
        lab.bind(size=lambda w, s: setattr(w, "text_size", (s[0] - dp(6), None)))
        self.r_sens = Spinner(text=ar("على الطول"), values=[ar("على الطول"), ar("على العرض")],
                              size_hint_x=0.45)
        sensrow.add_widget(lab)
        sensrow.add_widget(self.r_sens)
        box.add_widget(sensrow)
        self.r_sec = Field("نسبة أمان الألواح %", "0")
        box.add_widget(self.r_sec)
        row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(48), spacing=dp(6))
        row.add_widget(B("احسب", self.calc_room))
        row.add_widget(B("أضف إلى الفاتورة", self.add_room))
        box.add_widget(row)
        self.room_out = L("", size_hint_y=None, height=dp(220), halign="right", valign="top")
        self.room_out.bind(size=lambda w, s: setattr(w, "text_size", (s[0] - dp(6), None)))
        box.add_widget(self.room_out)
        return sv

    def calc_room(self):
        l, w = core.to_float(self.r_l.get()), core.to_float(self.r_w.get())
        if l <= 0 or w <= 0:
            self._toast("أدخل الطول والعرض")
            return None
        sens = "longueur" if self.r_sens.text == ar("على الطول") else "largeur"
        res = core.calculer_piece(l, w, sens, self.standards, core.to_float(self.r_sec.get()))
        self.room_out.text = self._summary("سقف غرفة", res)
        return res

    def add_room(self):
        res = self.calc_room()
        if not res:
            return
        self.items.append({
            "type": "piece", "nom": self.r_nom.get().strip() or f"غرفة {len(self.items) + 1}",
            "longueur": core.to_float(self.r_l.get()), "largeur": core.to_float(self.r_w.get()),
            "sens": "longueur" if self.r_sens.text == ar("على الطول") else "largeur",
            "securite": core.to_float(self.r_sec.get()),
        })
        self._toast("أُضيفت الغرفة إلى الفاتورة")

    # ---------------------------------------------------------------- corridor
    def tab_corridor(self):
        sv, box = vscroll()
        box.add_widget(L("حساب سقف الممر (Ray 48 + Montant 48)", size_hint_y=None, height=dp(34)))
        self.c_nom = Field("التسمية", "")
        self.c_l = Field("الطول (م)", "")
        self.c_w = Field("العرض (م)", "")
        self.c_sec = Field("نسبة أمان الألواح %", "0")
        for f in (self.c_nom, self.c_l, self.c_w, self.c_sec):
            box.add_widget(f)
        row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(48), spacing=dp(6))
        row.add_widget(B("احسب", self.calc_corridor))
        row.add_widget(B("أضف إلى الفاتورة", self.add_corridor))
        box.add_widget(row)
        self.cor_out = L("", size_hint_y=None, height=dp(220), halign="right", valign="top")
        self.cor_out.bind(size=lambda w, s: setattr(w, "text_size", (s[0] - dp(6), None)))
        box.add_widget(self.cor_out)
        return sv

    def calc_corridor(self):
        l, w = core.to_float(self.c_l.get()), core.to_float(self.c_w.get())
        if l <= 0 or w <= 0:
            self._toast("أدخل الطول والعرض")
            return None
        res = core.calculer_couloir(l, w, self.standards, core.to_float(self.c_sec.get()))
        self.cor_out.text = self._summary("سقف ممر", res)
        return res

    def add_corridor(self):
        res = self.calc_corridor()
        if not res:
            return
        self.items.append({
            "type": "couloir", "nom": self.c_nom.get().strip() or f"ممر {len(self.items) + 1}",
            "longueur": core.to_float(self.c_l.get()), "largeur": core.to_float(self.c_w.get()),
            "securite": core.to_float(self.c_sec.get()),
        })
        self._toast("أُضيف الممر إلى الفاتورة")

    # ---------------------------------------------------------------- wall
    def tab_wall(self):
        sv, box = vscroll()
        box.add_widget(L("حساب الجدار الفاصل (Cloison)", size_hint_y=None, height=dp(34)))
        self.w_nom = Field("التسمية", "")
        self.w_l = Field("طول الجدار (م)", "")
        self.w_h = Field("ارتفاع الجدار (م)", "2.60")
        self.w_sec = Field("نسبة أمان الألواح %", "0")
        for f in (self.w_nom, self.w_l, self.w_h, self.w_sec):
            box.add_widget(f)
        drow = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(48), spacing=dp(6))
        drow.add_widget(L("تغليف من جهتين (Double parement)", halign="right", size_hint_x=0.7))
        self.w_double = CheckBox(active=True, size_hint_x=0.3)
        drow.add_widget(self.w_double)
        box.add_widget(drow)
        row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(48), spacing=dp(6))
        row.add_widget(B("احسب", self.calc_wall))
        row.add_widget(B("أضف إلى الفاتورة", self.add_wall))
        box.add_widget(row)
        self.wall_out = L("", size_hint_y=None, height=dp(220), halign="right", valign="top")
        self.wall_out.bind(size=lambda w, s: setattr(w, "text_size", (s[0] - dp(6), None)))
        box.add_widget(self.wall_out)
        return sv

    def calc_wall(self):
        l, h = core.to_float(self.w_l.get()), core.to_float(self.w_h.get())
        if l <= 0 or h <= 0:
            self._toast("أدخل طول وارتفاع الجدار")
            return None
        res = core.calculer_cloison(l, h, self.w_double.active, self.standards, core.to_float(self.w_sec.get()))
        self.wall_out.text = self._summary("جدار فاصل", res)
        return res

    def add_wall(self):
        res = self.calc_wall()
        if not res:
            return
        self.items.append({
            "type": "cloison", "nom": self.w_nom.get().strip() or f"جدار {len(self.items) + 1}",
            "longueur": core.to_float(self.w_l.get()), "hauteur": core.to_float(self.w_h.get()),
            "double": self.w_double.active, "securite": core.to_float(self.w_sec.get()),
        })
        self._toast("أُضيف الجدار إلى الفاتورة")

    def _summary(self, title, res):
        if res["type"] == "piece":
            body = (f"المساحة: {res['surface']:.2f} م²   |   المحيط: {res['perimetre']:.2f} م\n"
                    f"ألواح BA13: {res['plaques']}   |   Cornière: {res['cornieres']}\n"
                    f"صفوف Fourrure: {res['lignes_fourrure']}   |   نقاط التعليق: {res['points_suspension']}\n"
                    f"Cheville à frapper: {res['chevilles_frapper']}")
        elif res["type"] == "couloir":
            body = (f"المساحة: {res['surface']:.2f} م²   |   المحيط: {res['perimetre']:.2f} م\n"
                    f"ألواح BA13: {res['plaques']}   |   Cornière: {res['cornieres']}\n"
                    f"Ray 48: {res['ray']}   |   Montant 48: {res['montant']}\n"
                    f"Cheville à frapper: {res['chevilles_frapper']}")
        else:
            body = (f"مساحة الجدار: {res['surface']:.2f} م²   |   عدد الأعمدة: {res['nb_montants']}\n"
                    f"Rail 48: {res['rail']}   |   Montant 48: {res['montant']}\n"
                    f"ألواح BA13: {res['plaques']}   |   Cheville à frapper: {res['chevilles_frapper']}")
        return ar(title + "\n") + ar(body)

    # ---------------------------------------------------------------- invoice
    def tab_invoice(self):
        sv, box = vscroll()
        box.add_widget(L("الفاتورة - تعديل مباشر", size_hint_y=None, height=dp(34)))
        self.f_numero = Field("رقم الفاتورة", f"DEVIS-{core.date.today():%Y%m%d}", 0.5)
        self.f_client = Field("الزبون", "")
        self.f_chantier = Field("الورشة", "")
        self.f_date = Field("التاريخ", core.date.today().isoformat())
        self.f_marge = Field("نسبة الهيار %", "10")
        for f in (self.f_numero, self.f_client, self.f_chantier, self.f_date, self.f_marge):
            box.add_widget(f)
        box.add_widget(B("حساب / تحديث الفاتورة", self.compute_invoice))

        head = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(30), spacing=dp(4))
        for txt, sx in (("التسمية", 0.34), ("الوحدة", 0.12), ("الكمية", 0.13),
                        ("كمية+هيار", 0.13), ("السعر", 0.16), ("المبلغ", 0.12)):
            head.add_widget(L(txt + ":", size_hint_x=sx, font_size=dp(12), halign="center"))
        box.add_widget(head)

        self.lines_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4))
        self.lines_box.bind(minimum_height=self.lines_box.setter("height"))
        box.add_widget(self.lines_box)

        self.lbl_brut = L("المجموع قبل الهيار: 0.00", size_hint_y=None, height=dp(26), halign="right")
        self.lbl_marge = L("قيمة الهيار: 0.00", size_hint_y=None, height=dp(26), halign="right")
        self.lbl_total = L("المجموع العام: 0.00", size_hint_y=None, height=dp(30), halign="right",
                           font_size=dp(18), bold=True)
        for w in (self.lbl_brut, self.lbl_marge, self.lbl_total):
            box.add_widget(w)

        box.add_widget(L("إضافة مادة / مصروف مخصص", size_hint_y=None, height=dp(30)))
        cu = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(48), spacing=dp(4))
        self.cu_nom = TI("", size_hint_x=0.34)
        self.cu_unite = TI("وحدة", size_hint_x=0.16, halign="center")
        self.cu_qte = TI("1", size_hint_x=0.16, halign="center")
        self.cu_pu = TI("0", size_hint_x=0.18, halign="center")
        for w in (self.cu_nom, self.cu_unite, self.cu_qte, self.cu_pu):
            cu.add_widget(w)
        addc = B("إضافة", size_hint_x=0.16)
        addc.bind(on_release=lambda *_: self.add_custom())
        cu.add_widget(addc)
        box.add_widget(cu)

        row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(48), spacing=dp(6))
        row.add_widget(B("حفظ الفاتورة", self.save_invoice))
        row.add_widget(B("تصدير PDF", self.export_pdf))
        row.add_widget(B("فاتورة جديدة", self.new_invoice))
        box.add_widget(row)
        return sv

    def compute_invoice(self):
        if not self.items and not [l for l in self.lines if l.get("custom")]:
            self._toast("أضف غرفة/ممر/جداراً أولاً")
            return
        prix, infos = self._infos_prix()
        self.marge = core.to_float(self.f_marge.get(), 10.0)
        agg = core.agreger(self.items, self.standards, prix, infos, self.marge)
        lines = list(agg["lignes"])
        lines += [dict(l) for l in self.lines if l.get("custom")]
        for ln in lines:
            ln["montant"] = round(float(ln.get("qte_marge", 0)) * float(ln.get("pu", 0.0)), 2)
        self.agg = agg
        self.agg["lignes"] = lines
        self.lines = lines
        self._render_lines()
        self._update_totals()
        self._toast(f"تم الحساب - {agg['surface_totale']:.2f} م²")

    def _render_lines(self):
        self.lines_box.clear_widgets()
        self.row_entries = []
        for ln in self.lines:
            self.lines_box.add_widget(self._line_row(ln))

    def _line_row(self, ln):
        row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(48), spacing=dp(4))
        des = TI(ln.get("designation", ""), size_hint_x=0.34, halign="right")
        un = L(ln.get("unite", ""), size_hint_x=0.12, font_size=dp(12), halign="center")
        q = TI(str(int(ln.get("qte", 0))), size_hint_x=0.13, halign="center")
        qm = TI(str(int(ln.get("qte_marge", 0))), size_hint_x=0.13, halign="center")
        pu = TI(f"{float(ln.get('pu', 0.0)):.2f}", size_hint_x=0.16, halign="center")
        mt = L(f"{float(ln.get('montant', 0.0)):,.2f}", size_hint_x=0.12, font_size=dp(12), halign="right")
        dele = Button(text="✕", size_hint_x=0.08, font_size=dp(14))
        entry = {"line": ln, "des": des, "q": q, "qm": qm, "pu": pu, "mt": mt}

        def changed(*_):
            self._pull(entry)

        for w in (des, q, qm, pu):
            w.bind(text=changed)
        dele.bind(on_release=lambda *_: self._delete_line(ln))
        for w in (des, un, q, qm, pu, mt, dele):
            row.add_widget(w)
        self.row_entries.append(entry)
        return row

    def _pull(self, entry):
        ln = entry["line"]
        ln["designation"] = entry["des"].text
        q = int(round(core.to_float(entry["q"].text, ln.get("qte", 0))))
        qm = int(round(core.to_float(entry["qm"].text, ln.get("qte_marge", q))))
        pu = core.to_float(entry["pu"].text, ln.get("pu", 0.0))
        if q != ln.get("qte") and q >= 0:
            ln["qte"] = q
            if not ln.get("custom"):
                ln["qte_marge"] = int(math.ceil(q * (1.0 + self.marge / 100.0)))
                qm = ln["qte_marge"]
                entry["qm"].text = str(qm)
        if qm != ln.get("qte_marge"):
            ln["qte_marge"] = qm
        ln["pu"] = pu
        ln["montant"] = round(ln.get("qte_marge", 0) * pu, 2)
        entry["mt"].text = ar(f"{ln['montant']:,.2f}")
        self._update_totals()

    def _delete_line(self, ln):
        self.lines = [l for l in self.lines if l is not ln]
        if self.agg:
            self.agg["lignes"] = self.lines
        self._render_lines()
        self._update_totals()

    def _update_totals(self):
        devise = self.standards.get("devise", "دج")
        brut = sum(float(l.get("qte", 0)) * float(l.get("pu", 0.0)) for l in self.lines)
        total = sum(float(l.get("montant", 0.0)) for l in self.lines)
        self.lbl_brut.text = ar(f"المجموع قبل الهيار: {brut:,.2f} {devise}")
        self.lbl_marge.text = ar(f"قيمة الهيار: {total - brut:,.2f} {devise}")
        self.lbl_total.text = ar(f"المجموع العام: {total:,.2f} {devise}")
        if self.agg:
            self.agg["total_brut"] = round(brut, 2)
            self.agg["total_marge"] = round(total, 2)

    def add_custom(self):
        nom = self.cu_nom.text.strip()
        if not nom:
            self._toast("أدخل تسمية السطر المخصص")
            return
        self._custom_seq += 1
        q = int(round(core.to_float(self.cu_qte.text, 1))) or 1
        ln = {"code": f"CUSTOM{self._custom_seq}", "custom": True, "designation": nom,
              "unite": self.cu_unite.text.strip() or "وحدة", "qte": q, "qte_marge": q,
              "pu": core.to_float(self.cu_pu.text, 0.0), "montant": 0.0}
        ln["montant"] = round(q * ln["pu"], 2)
        self.lines.append(ln)
        if self.agg is None:
            self.agg = {"lignes": [], "surface_totale": 0.0, "marge_pct": self.marge,
                        "total_brut": 0.0, "total_marge": 0.0}
        self.agg["lignes"] = self.lines
        self._render_lines()
        self._update_totals()
        self.cu_nom.text = ""
        self.cu_qte.text = "1"
        self.cu_pu.text = "0"
        self._toast(f"أُضيف السطر المخصص: {nom}")

    def new_invoice(self):
        self.items = []
        self.lines = []
        self._custom_seq = 0
        self.agg = None
        self.f_numero.set(f"DEVIS-{core.date.today():%Y%m%d}")
        self.f_client.set("")
        self.f_chantier.set("")
        self.f_date.set(core.date.today().isoformat())
        self.f_marge.set("10")
        self._render_lines()
        self._update_totals()
        self._toast("فاتورة جديدة")

    def _meta(self):
        return {
            "numero": self.f_numero.get().strip() or "DEVIS",
            "client": self.f_client.get().strip(),
            "chantier": self.f_chantier.get().strip(),
            "date": self.f_date.get().strip() or core.date.today().isoformat(),
            "marge_pct": core.to_float(self.f_marge.get(), 10.0),
            "type": "عرض أسعار / DEVIS",
            "entreprise": self.standards.get("entreprise", ""),
            "telephone": self.standards.get("telephone", ""),
            "total": self.agg["total_marge"] if self.agg else 0.0,
        }

    def save_invoice(self):
        if not self.lines:
            self._toast("لا توجد بنود للحفظ")
            return
        meta = self._meta()
        self.db.save_invoice(meta, self.lines)
        self._render_saved()
        self._toast(f"حُفظت الفاتورة {meta['numero']}")

    def export_pdf(self):
        if not self.lines:
            self._toast("لا توجد بنود للتصدير")
            return
        meta = self._meta()
        path = self._pdf_target(meta["numero"])
        try:
            core.gen_pdf(str(path), meta, self.lines, self.agg["total_brut"],
                         meta["marge_pct"], self.agg["total_marge"], self.standards.get("devise", "دج"))
            self._popup("تم إنشاء PDF", f"تم حفظ الملف في:\n{path}")
        except Exception as e:  # noqa: BLE001
            self._popup("خطأ", str(e))

    def _pdf_target(self, numero):
        import re
        safe = re.sub(r"[^0-9A-Za-z\u0600-\u06FF_.-]+", "_", numero).strip("_") or "facture"
        name = f"{safe}.pdf"
        candidates = []
        try:
            parts = Path(self.user_data_dir).parts
            pkg = parts[-2] if len(parts) >= 2 else None
            if pkg and re.match(r"^[a-z][A-Za-z0-9_.]+$", pkg):
                candidates.append(Path("/storage/emulated/0/Android/data") / pkg / "files")
        except (OSError, IndexError):
            pass
        candidates.append(Path("/storage/emulated/0/Download"))
        candidates.append(Path(self.user_data_dir))
        for d in candidates:
            try:
                d.mkdir(parents=True, exist_ok=True)
                if os.access(str(d), os.W_OK):
                    return d / name
            except OSError:
                continue
        return Path(self.user_data_dir) / name

    # ---------------------------------------------------------------- saved
    def tab_saved(self):
        sv, box = vscroll()
        box.add_widget(L("الفواتير المحفوظة", size_hint_y=None, height=dp(34)))
        box.add_widget(B("تحديث", self._render_saved))
        self.saved_rows = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
        self.saved_rows.bind(minimum_height=self.saved_rows.setter("height"))
        box.add_widget(self.saved_rows)
        self._render_saved()
        return sv

    def _render_saved(self):
        if not hasattr(self, "saved_rows"):
            return
        self.saved_rows.clear_widgets()
        devise = self.standards.get("devise", "دج")
        for inv in self.db.list_invoices():
            row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(48), spacing=dp(4))
            txt = f"{inv['numero']} | {inv['client']} | {inv['total']:,.2f} {devise}"
            row.add_widget(L(txt, size_hint_x=0.5, halign="right"))
            pdfb = B("PDF", size_hint_x=0.16)
            delb = B("حذف", size_hint_x=0.16)
            iid = inv["id"]

            def on_pdf(_=None, i=iid):
                self._pdf_saved(i)

            def on_del(_=None, i=iid):
                self.db.delete_invoice(i)
                self._render_saved()

            pdfb.bind(on_release=on_pdf)
            delb.bind(on_release=on_del)
            row.add_widget(pdfb)
            row.add_widget(delb)
            self.saved_rows.add_widget(row)

    def _pdf_saved(self, inv_id):
        inv = next((i for i in self.db.list_invoices() if i["id"] == inv_id), None)
        if not inv:
            return
        lignes = self.db.invoice_items(inv_id)
        meta = {"numero": inv["numero"], "client": inv["client"], "chantier": inv["chantier"],
                "date": inv["date"], "type": "عرض أسعار / DEVIS",
                "entreprise": self.standards.get("entreprise", ""),
                "telephone": self.standards.get("telephone", "")}
        path = self._pdf_target(inv["numero"])
        brut = inv["total"] / (1 + inv["marge_pct"] / 100) if inv["marge_pct"] else inv["total"]
        try:
            core.gen_pdf(str(path), meta, lignes, brut, inv["marge_pct"], inv["total"],
                         self.standards.get("devise", "دج"))
            self._popup("تم إنشاء PDF", f"تم حفظ الملف في:\n{path}")
        except Exception as e:  # noqa: BLE001
            self._popup("خطأ", str(e))

    # ---------------------------------------------------------------- settings
    def tab_settings(self):
        sv, box = vscroll()
        box.add_widget(L("المعايير الهندسية ومعلومات المؤسسة", size_hint_y=None, height=dp(34)))
        self.set_fields = {}
        for key, lab, kind in core.SETTING_LABELS:
            f = Field(lab, self.standards.get(key, ""))
            self.set_fields[key] = (f, kind)
            box.add_widget(f)
        box.add_widget(B("حفظ الإعدادات", self.save_settings))
        return sv

    def save_settings(self):
        std = dict(self.standards)
        for key, (field, kind) in self.set_fields.items():
            raw = field.get().strip()
            if kind == "int":
                try:
                    std[key] = int(float(raw))
                except ValueError:
                    std[key] = std.get(key, 0)
            elif kind == "float":
                std[key] = core.to_float(raw, std.get(key, 0.0))
            else:
                std[key] = raw
        self.standards = std
        self.db.save_settings(std)
        self._update_totals()
        self._toast("حُفظت الإعدادات")

    # ---------------------------------------------------------------- helpers
    def _toast(self, msg):
        content = BoxLayout(padding=dp(8))
        lbl = Label(text=ar(msg), font_size=dp(15), halign="center", valign="middle")
        lbl.bind(size=lambda w, s: setattr(w, "text_size", (s[0] - dp(10), None)))
        content.add_widget(lbl)
        pop = Popup(title="", title_size=0, separator_height=0,
                    content=content, size_hint=(0.85, 0.2), auto_dismiss=True)
        pop.open()
        Clock.schedule_once(lambda *_: pop.dismiss(), 1.4)

    def _popup(self, title, msg, small=False):
        content = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        content.add_widget(L(msg, halign="center", valign="middle"))
        ok = B("حسناً")
        content.add_widget(ok)
        pop = Popup(title=ar(title), content=content, size_hint=(0.8, 0.35 if small else 0.45))
        ok.bind(on_release=lambda *_: pop.dismiss())
        pop.open()


if __name__ == "__main__":
    PlacoApp().run()
