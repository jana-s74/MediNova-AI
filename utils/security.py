"""
MediNova AI — Security Utilities
Handles hashing (irreversible) and encryption (reversible) for sensitive data.

SECURITY PRINCIPLES:
  - Mobile numbers: SHA-256 hashed before storage (irreversible, safe for dedup)
  - UPI IDs: Fernet-encrypted; decrypted only at QR generation time (server-side only)
  - Encryption key stored in config.py — never sent to frontend or logged
  - Raw mobile/UPI never written to disk or logged
"""

import hashlib
import hmac
import secrets
import uuid
from cryptography.fernet import Fernet


# ─── Key Management ───────────────────────────────────────────────────────────

def generate_fernet_key() -> str:
    """Generate a new Fernet key (URL-safe base64, 32-byte). Run ONCE, store result."""
    return Fernet.generate_key().decode("utf-8")


def _get_cipher(key: str) -> Fernet:
    """Return a ready Fernet cipher from the stored key string."""
    return Fernet(key.encode("utf-8") if isinstance(key, str) else key)


# ─── Mobile Number Security (SHA-256, Irreversible) ──────────────────────────

def hash_mobile_number(number: str, salt: str = "MediNova_2026") -> str:
    """
    Hash a mobile number using SHA-256 with a fixed application salt.
    Result is irreversible — used for storage only.
    Format returned: SHA256:<hex_digest> (first 16 chars shown for display)
    """
    number = str(number).strip()
    salted = (salt + number + salt).encode("utf-8")
    digest = hashlib.sha256(salted).hexdigest()
    return f"SHA256:{digest}"


def get_masked_phone(number: str) -> str:
    """
    Return a safely masked version for display (e.g. 98765*****43).
    This is for UI display ONLY — never stored.
    """
    number = str(number).strip()
    if len(number) >= 6:
        return number[:3] + "*" * (len(number) - 5) + number[-2:]
    return "***"


# ─── UPI ID Security (Fernet, Reversible) ─────────────────────────────────────

def encrypt_upi(upi_id: str, key: str) -> str:
    """
    Encrypt a UPI ID using Fernet symmetric encryption.
    Returns a URL-safe base64 token string.
    Store this token — never store the raw UPI ID.
    """
    cipher = _get_cipher(key)
    token  = cipher.encrypt(upi_id.strip().encode("utf-8"))
    return token.decode("utf-8")


def decrypt_upi(encrypted_token: str, key: str) -> str:
    """
    Decrypt a Fernet-encrypted UPI token.
    Only call this server-side during QR generation — never expose result to frontend.
    """
    try:
        cipher = _get_cipher(key)
        return cipher.decrypt(encrypted_token.encode("utf-8")).decode("utf-8")
    except Exception:
        raise ValueError("UPI decryption failed — invalid token or key.")


# ─── Transaction ID ───────────────────────────────────────────────────────────

def generate_transaction_id() -> str:
    """
    Generate a unique transaction reference for QR payments.
    Format: TXN-<8 random uppercase hex chars>
    """
    return "TXN-" + secrets.token_hex(4).upper()


# ─── Convenience Check ────────────────────────────────────────────────────────

def is_encrypted_upi(value: str) -> bool:
    """Check if a stored value looks like a Fernet-encrypted token."""
    return value.startswith("gAAA") if value else False
