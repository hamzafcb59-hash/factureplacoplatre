import json

from core.paths import data_dir

DATA_DIR = data_dir()
PARAMS_FILE = DATA_DIR / "params.json"

LONGUEURS_FOURRURE = [5.3, 4.0, 3.0]

CODES_FOURRURE = {5.3: "FOURRURE53", 4.0: "FOURRURE40", 3.0: "FOURRURE30"}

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


def load_standards() -> dict:
    std = dict(DEFAULT_STANDARDS)
    if PARAMS_FILE.exists():
        try:
            data = json.loads(PARAMS_FILE.read_text(encoding="utf-8"))
            for key, default in DEFAULT_STANDARDS.items():
                if key in data:
                    if isinstance(default, (int, float)):
                        try:
                            std[key] = float(data[key])
                        except (TypeError, ValueError):
                            std[key] = default
                    else:
                        std[key] = str(data[key])
        except (json.JSONDecodeError, ValueError):
            pass
    return std


def save_standards(std: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PARAMS_FILE.write_text(
        json.dumps(std, ensure_ascii=False, indent=2), encoding="utf-8"
    )
