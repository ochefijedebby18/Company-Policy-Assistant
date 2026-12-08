import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

POLICY_DIR = Path(
    os.getenv(
        "POLICY_DIR",
        str(BASE_DIR / "documents" / "policies"),
    )
)

APP_HOST = os.getenv("APP_HOST", "0.0.0.0")
APP_PORT = int(os.getenv("PORT", "8000"))

MIN_RETRIEVAL_SCORE = float(
    os.getenv("MIN_RETRIEVAL_SCORE", "0.05")
)

TOP_K = int(os.getenv("TOP_K", "5"))

REFUSAL_MESSAGE = (
    "The policy documents do not contain sufficient information "
    "to answer this question."
)
