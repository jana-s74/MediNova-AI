from werkzeug.security import generate_password_hash

# Flask secret key
SECRET_KEY = "medinova-secret-2026-xK9mPqR3"

# Admin credentials (password hashed with Werkzeug)
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD_HASH = generate_password_hash("admin123")

# Billing defaults (can be updated via Settings page)
DEFAULT_CONSULTATION_FEE = 500.0   # INR
DEFAULT_MEDICINE_COST = 250.0      # INR

# Settings file path
SETTINGS_FILE = "settings.json"

# ─── Security: Fernet Encryption ─────────────────────────────────────────────
# Key generated once via: from utils.security import generate_fernet_key; print(generate_fernet_key())
# NEVER expose this key in logs, templates, or API responses.
FERNET_KEY = "X8ktxiOOzayYDJQESvjxlWnN480Lvu4_R9sBKaRRrUU="

# Pre-encrypted UPI ID (encrypted with FERNET_KEY above).
# To update: from utils.security import encrypt_upi; print(encrypt_upi("your@upi", FERNET_KEY))
ENCRYPTED_UPI_ID = "gAAAAABp3fhlbfk2v3UfcdNVWDLr9OKFRTjOSKej_Eb7eXtDiJqgDTuILDUTaRYoGIX3oZiDShHH-BAxw9wGTTtnj5xr-t9GLA=="

# Human-readable name shown in UPI apps when scanning QR
UPI_PAYMENT_NAME = "MediNova Clinic"

# Mobile number hashing salt — change before production
PHONE_HASH_SALT = "MediNova_2026_Secure"


# Risk thresholds
HIGH_RISK_CONFIDENCE = 80.0   # % — show alert if confidence > this

# Disease list (must match model labels)
DISEASE_LIST = [
    "Common Cold",
    "COVID-19",
    "Dengue",
    "Flu",
    "Malaria",
    "Migraine",
    "Typhoid",
]

# Risk map per disease
DISEASE_RISK = {
    "Common Cold": "Low",
    "Flu": "Low",
    "Migraine": "Low",
    "COVID-19": "Moderate",
    "Dengue": "High",
    "Malaria": "High",
    "Typhoid": "Moderate",
}

# Status map per risk
RISK_STATUS = {
    "Low": "Stable",
    "Moderate": "Moderate",
    "High": "Critical",
}
