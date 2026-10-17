import json

import pandas as pd

from core.paths import data_dir

DATA_DIR = data_dir()
MATERIALS_FILE = DATA_DIR / "materials.json"

DEFAULT_MATERIALS = [
    {"code": "PLAQUE", "nom": "Plaque de plâtre BA13 (1.20×3.00)", "unite": "pièce", "prix": 450.0},
    {"code": "FOURRURE53", "nom": "Fourrure 5.3 m", "unite": "pièce", "prix": 350.0},
    {"code": "FOURRURE40", "nom": "Fourrure 4 m", "unite": "pièce", "prix": 280.0},
    {"code": "FOURRURE30", "nom": "Fourrure 3 m", "unite": "pièce", "prix": 210.0},
    {"code": "CORNIERE", "nom": "Cornière 30×30 (3 m)", "unite": "pièce", "prix": 120.0},
    {"code": "RAY48", "nom": "Ray 48 (3 m)", "unite": "pièce", "prix": 300.0},
    {"code": "MONTANT48", "nom": "Montant 48 (3 m)", "unite": "pièce", "prix": 280.0},
    {"code": "TIGE_M6", "nom": "Tige filetée M6 (1 m)", "unite": "pièce", "prix": 45.0},
    {"code": "CAVALIER", "nom": "Cavalier pivot", "unite": "pièce", "prix": 40.0},
    {"code": "PAPILLON", "nom": "Cheville Papillon", "unite": "pièce", "prix": 35.0},
    {"code": "FRAPPER", "nom": "Cheville à frapper", "unite": "pièce", "prix": 12.0},
    {"code": "VIS25", "nom": "Vis Placo 25 (boîte)", "unite": "boîte", "prix": 350.0},
    {"code": "BANDE", "nom": "Bande à joint (rouleau 90 m)", "unite": "rouleau", "prix": 130.0},
    {"code": "ENDUIT25", "nom": "Enduit de jointage 25 kg", "unite": "sac", "prix": 900.0},
    {"code": "PERFIX", "nom": "Perfix", "unite": "pièce", "prix": 55.0},
    {"code": "CROUX", "nom": "Croux (écrou M6)", "unite": "pièce", "prix": 5.0},
    {"code": "RENDILLE", "nom": "Rendille (rondelle M6)", "unite": "pièce", "prix": 5.0},
]

COLUMNS = ["code", "nom", "unite", "prix"]


def default_dataframe() -> pd.DataFrame:
    return pd.DataFrame(DEFAULT_MATERIALS, columns=COLUMNS)


def load_materials() -> pd.DataFrame:
    if MATERIALS_FILE.exists():
        try:
            records = json.loads(MATERIALS_FILE.read_text(encoding="utf-8"))
            df = pd.DataFrame(records, columns=COLUMNS)
            df["prix"] = pd.to_numeric(df["prix"], errors="coerce").fillna(0.0)
            return df
        except (json.JSONDecodeError, ValueError, KeyError):
            pass
    return default_dataframe()


def save_materials(df: pd.DataFrame) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    records = []
    for _, row in df.iterrows():
        records.append(
            {
                "code": str(row.get("code", "")).strip(),
                "nom": str(row.get("nom", "")).strip(),
                "unite": str(row.get("unite", "")).strip(),
                "prix": float(row.get("prix", 0.0) or 0.0),
            }
        )
    MATERIALS_FILE.write_text(
        json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def prix_map(df: pd.DataFrame) -> dict:
    mapping = {}
    for _, row in df.iterrows():
        code = str(row.get("code", "")).strip()
        if code:
            mapping[code] = float(row.get("prix", 0.0) or 0.0)
    return mapping


def infos_map(df: pd.DataFrame) -> dict:
    mapping = {}
    for _, row in df.iterrows():
        code = str(row.get("code", "")).strip()
        if code:
            mapping[code] = {
                "nom": str(row.get("nom", code)),
                "unite": str(row.get("unite", "")),
            }
    return mapping
