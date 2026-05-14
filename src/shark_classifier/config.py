from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "sharks"
PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "processed_sharks"
MODEL_DIR = PROJECT_ROOT / "models"
RESULTS_DIR = PROJECT_ROOT / "results"
ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"

DEFAULT_MODEL_PATH = MODEL_DIR / "best_shark_mobilenetv2.keras"
DEFAULT_METADATA_PATH = MODEL_DIR / "shark_model_metadata.json"

IMAGE_SIZE = (224, 224)
BATCH_SIZE = 16
SEED = 42

SUPPORTED_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".bmp",
    ".gif",
    ".webp",
    ".ashx",
}

CLASS_LABELS_RU = {
    "angel": "Ангельская акула",
    "basking": "Гигантская акула",
    "blacktip_reef": "Черноперая рифовая акула",
    "blue": "Синяя акула",
    "bronze": "Бронзовая акула",
    "bull": "Бычья акула",
    "carpet": "Ковровая акула",
    "cat": "Кошачья акула",
    "goblin": "Акула-гоблин",
    "hammerhead": "Акула-молот",
    "lemon": "Лимонная акула",
    "mako": "Акула-мако",
    "nurse": "Акула-нянька",
    "sand_tiger": "Песчаная тигровая акула",
    "silky": "Шелковая акула",
    "spiny": "Колючая акула",
    "thresher": "Лисья акула",
    "tiger": "Тигровая акула",
    "whale": "Китовая акула",
    "white": "Белая акула",
    "whitetip_ocean": "Длиннокрылая акула",
    "whitetip_reef": "Белоперая рифовая акула",
    "zebra": "Зебровая акула",
}
