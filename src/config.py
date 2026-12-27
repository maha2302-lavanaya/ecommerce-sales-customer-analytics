"""Central configuration. Credentials are read from environment variables (.env), never hardcoded."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

DATA_PATH = ROOT / "data" / "Ecommerce.csv"
SQL_DIR = ROOT / "sql"
ASSETS_DIR = ROOT / "assets"

DB_NAME = "ecommerce_db"  # fixed: the SQL files reference this name
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
}

SEGMENT_ORDER = ["No purchase", "One-time buyer", "Repeat buyer", "Loyal buyer"]


def require_credentials() -> None:
    if not DB_CONFIG["user"] or DB_CONFIG["password"] is None:
        raise RuntimeError(
            "Missing MySQL credentials. Copy .env.example to .env and set DB_USER and DB_PASSWORD."
        )


def label(prefix: str, code) -> str:
    """Neutral label for a numeric code (the dataset has no data dictionary)."""
    return f"{prefix} {int(code)}"
