"""Patient helper utilities: RegID generation, JSON save/load."""
import os
import json
import pytz
from datetime import datetime

BASE_DIR        = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECORDS_DIR     = os.path.join(BASE_DIR, "patient_records")
INDIA_TZ        = pytz.timezone("Asia/Kolkata")


def now_india():
    """Return current datetime in IST."""
    return datetime.now(INDIA_TZ)


def generate_reg_id() -> str:
    """Generate unique PAT + YYYYMMDD + HHMMSS ID (India time)."""
    dt = now_india()
    return f"PAT{dt.strftime('%Y%m%d%H%M%S')}"


def save_patient_json(data: dict) -> str:
    """Save patient dict to patient_records/<reg_id>.json. Returns path."""
    os.makedirs(RECORDS_DIR, exist_ok=True)
    path = os.path.join(RECORDS_DIR, f"{data['reg_id']}.json")
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    return path


def load_patient_json(reg_id: str) -> dict | None:
    """Load patient JSON by reg_id. Returns None if not found."""
    path = os.path.join(RECORDS_DIR, f"{reg_id}.json")
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


def list_all_patients() -> list[dict]:
    """Return list of all patient dicts sorted by date desc."""
    if not os.path.exists(RECORDS_DIR):
        return []
    patients = []
    for fname in os.listdir(RECORDS_DIR):
        if fname.endswith(".json"):
            path = os.path.join(RECORDS_DIR, fname)
            try:
                with open(path) as f:
                    patients.append(json.load(f))
            except Exception:
                continue
    patients.sort(key=lambda p: p.get("timestamp", ""), reverse=True)
    return patients


def get_settings() -> dict:
    """Load settings.json or return defaults."""
    from config import DEFAULT_CONSULTATION_FEE, DEFAULT_MEDICINE_COST, SETTINGS_FILE
    settings_path = os.path.join(BASE_DIR, SETTINGS_FILE)
    if os.path.exists(settings_path):
        with open(settings_path) as f:
            return json.load(f)
    return {
        "consultation_fee": DEFAULT_CONSULTATION_FEE,
        "medicine_cost":    DEFAULT_MEDICINE_COST,
        "theme":            "light",
    }


def save_settings(data: dict):
    """Persist settings dict to settings.json."""
    from config import SETTINGS_FILE
    settings_path = os.path.join(BASE_DIR, SETTINGS_FILE)
    with open(settings_path, "w") as f:
        json.dump(data, f, indent=2)


def calculate_billing(settings: dict) -> dict:
    """Return billing breakdown dict."""
    consult = float(settings.get("consultation_fee", 500))
    med     = float(settings.get("medicine_cost", 250))
    total   = consult + med
    return {
        "consultation_fee": consult,
        "medicine_cost":    med,
        "total":            total,
    }
