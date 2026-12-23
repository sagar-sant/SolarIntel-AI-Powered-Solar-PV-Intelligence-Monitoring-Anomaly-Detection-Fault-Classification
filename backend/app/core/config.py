from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]

UPLOAD_DIR = PROJECT_ROOT / "storage" / "uploads"
METADATA_DIR = PROJECT_ROOT / "storage" / "metadata"
PROCESSED_DIR = PROJECT_ROOT / "storage" / "processed"

MAX_UPLOAD_SIZE_BYTES = 200 * 1024 * 1024

API_PREFIX = "/api/v1"

APP_NAME = "Solar PV AI Intelligence Platform"
APP_VERSION = "0.1.0"

ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

