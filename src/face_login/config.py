from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
DATABASE_PATH = DATA_DIR / "face_login.db"
SAMPLES_DIR = DATA_DIR / "faces"
MODEL_DIR = DATA_DIR / "models"
MODEL_PATH = MODEL_DIR / "lbph_model.yml"
LABELS_PATH = MODEL_DIR / "labels.json"

FACE_SIZE = (200, 200)
DEFAULT_SAMPLE_COUNT = 30
DEFAULT_CONFIDENCE_THRESHOLD = 65.0


def ensure_data_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

