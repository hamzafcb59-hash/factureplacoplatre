import math
from itertools import product

from core.params import CODES_FOURRURE, LONGUEURS_FOURRURE


def optimiser_barres(longueur: float, longueurs=None) -> dict:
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


def calculer_piece(longueur: float, largeur: float, sens: str, std: dict, securite: float = 0.0) -> dict:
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

    par_ligne = optimiser_barres(long_ligne, LONGUEURS_FOURRURE)
    fourrures = {}
    for L, n in par_ligne.items():
        code = CODES_FOURRURE.get(round(L, 1), f"FOURRURE{int(round(L * 10))}")
        fourrures[code] = fourrures.get(code, 0) + n * lignes

    points_par_ligne = int(math.floor(long_ligne / std["suspension_espacement"])) + 1
    points = lignes * points_par_ligne

    return {
        "type": "piece",
        "surface": round(surface, 4),
        "perimetre": round(perimetre, 4),
        "plaques": plaques,
        "cornieres": cornieres,
        "chevilles_frapper": chevilles,
        "lignes_fourrure": lignes,
        "longueur_par_ligne": round(long_ligne, 4),
        "fourrures": fourrures,
        "points_suspension": points,
        "points_par_ligne": points_par_ligne,
        "tige": points,
        "cavalier": points,
        "papillon": points,
        "croux": points * int(std["croux_par_point"]),
        "rendille": points * int(std["rendille_par_point"]),
    }


def calculer_couloir(longueur: float, largeur: float, std: dict, securite: float = 0.0) -> dict:
    perimetre = 2.0 * (longueur + largeur)
    surface = longueur * largeur
    plaques = math.ceil((surface / std["plaque_surface"]) * (1.0 + max(securite, 0.0) / 100.0))
    cornieres = math.ceil(perimetre / std["corniere_barre"])
    chevilles = math.ceil(perimetre / std["cheville_frapper_espacement"])

    ray = math.ceil(perimetre / std["ray_barre"])
    lignes_montant = int(math.floor(longueur / std["montant_espacement"])) + 1
    ml_montant = lignes_montant * largeur
    montants = math.ceil(ml_montant / std["montant_barre"])

    return {
        "type": "couloir",
        "surface": round(surface, 4),
        "perimetre": round(perimetre, 4),
        "plaques": plaques,
        "cornieres": cornieres,
        "chevilles_frapper": chevilles,
        "ray": ray,
        "lignes_montant": lignes_montant,
        "montant": montants,
    }


def aplatir(resultat: dict) -> dict:
    d = {}

    def add(code, qte):
        if code and qte:
            d[code] = d.get(code, 0) + int(qte)

    add("PLAQUE", resultat.get("plaques"))
    add("CORNIERE", resultat.get("cornieres"))
    add("FRAPPER", resultat.get("chevilles_frapper"))
    if resultat.get("type") == "piece":
        for code, n in (resultat.get("fourrures") or {}).items():
            add(code, n)
        add("TIGE_M6", resultat.get("tige"))
        add("CAVALIER", resultat.get("cavalier"))
        add("PAPILLON", resultat.get("papillon"))
        add("CROUX", resultat.get("croux"))
        add("RENDILLE", resultat.get("rendille"))
    else:
        add("RAY48", resultat.get("ray"))
        add("MONTANT48", resultat.get("montant"))
    return d


def finition_globale(surface_totale: float, std: dict) -> dict:
    fin = {}
    if std["vis_par_m2"] > 0 and std["vis_par_boite"] > 0:
        fin["VIS25"] = math.ceil(surface_totale * std["vis_par_m2"] / std["vis_par_boite"])
    if std["bande_par_m2"] > 0 and std["bande_rouleau_ml"] > 0:
        fin["BANDE"] = math.ceil(surface_totale * std["bande_par_m2"] / std["bande_rouleau_ml"])
    if std["enduit_couverture_m2"] > 0:
        fin["ENDUIT25"] = math.ceil(surface_totale / std["enduit_couverture_m2"])
    return fin


def agreger_devis(items: list, std: dict, prix: dict, infos: dict, marge_pct: float) -> dict:
    totaux = {}
    surface_totale = 0.0
    surface_pieces = 0.0
    surface_couloirs = 0.0

    for it in items:
        if it["type"] == "couloir":
            res = calculer_couloir(it["longueur"], it["largeur"], std, it.get("securite", 0.0))
            surface_couloirs += res["surface"]
        else:
            res = calculer_piece(
                it["longueur"], it["largeur"], it.get("sens", "longueur"), std, it.get("securite", 0.0)
            )
            surface_pieces += res["surface"]
        surface_totale += res["surface"]
        for code, qte in aplatir(res).items():
            totaux[code] = totaux.get(code, 0) + qte

    for code, qte in finition_globale(surface_totale, std).items():
        totaux[code] = totaux.get(code, 0) + qte

    ordre = list(infos.keys())
    codes = sorted(totaux.keys(), key=lambda c: ordre.index(c) if c in ordre else len(ordre))

    lignes = []
    brut = 0.0
    total_marge = 0.0
    marge_pct = max(marge_pct, 0.0)
    for code in codes:
        qte = totaux[code]
        qte_marge = math.ceil(qte * (1.0 + marge_pct / 100.0))
        pu = float(prix.get(code, 0.0))
        info = infos.get(code, {})
        montant = qte_marge * pu
        brut += qte * pu
        total_marge += montant
        lignes.append(
            {
                "code": code,
                "designation": info.get("nom", code),
                "unite": info.get("unite", ""),
                "qte": qte,
                "qte_marge": qte_marge,
                "pu": pu,
                "montant": montant,
            }
        )

    return {
        "lignes": lignes,
        "surface_totale": round(surface_totale, 2),
        "surface_pieces": round(surface_pieces, 2),
        "surface_couloirs": round(surface_couloirs, 2),
        "total_brut": round(brut, 2),
        "total_marge": round(total_marge, 2),
        "marge_pct": marge_pct,
    }
