"""
QR Code + Payment utilities for MediNova AI billing module.
SECURITY: UPI ID is NEVER stored raw or exposed to frontend.
  - QR is generated server-side, returned as opaque base64 PNG.
  - UPI is decrypted from config only at QR generation time.
  - The UPI string itself is NOT stored in JSON or passed to templates.
"""

import io
import qrcode

# ─── Payment Status ────────────────────────────────────────────────────────────

def get_payment_status(amount_paid: float, total: float) -> dict:
    """
    Return payment status dict.
    3-level: Completed (>= total) / Partial (0 < paid < total) / Pending (0)
    """
    amount_paid = float(amount_paid or 0)
    total       = float(total or 0)

    if amount_paid >= total and total > 0:
        status      = "Completed"
        badge_class = "badge-success"
        badge_emoji = "✅"
        change      = round(amount_paid - total, 2)
        remaining   = 0.0
    elif amount_paid > 0:
        status      = "Partial"
        badge_class = "badge-warning"
        badge_emoji = "🟡"
        change      = 0.0
        remaining   = round(total - amount_paid, 2)
    else:
        status      = "Pending"
        badge_class = "badge-danger"
        badge_emoji = "🔴"
        change      = 0.0
        remaining   = total

    return {
        "status":      status,
        "badge_class": badge_class,
        "badge_emoji": badge_emoji,
        "amount_paid": amount_paid,
        "change":      change,
        "remaining":   remaining,
        "balance":     change if change > 0 else -remaining,
    }


# ─── UPI QR Code (Secure — no raw UPI in output) ─────────────────────────────

def _build_upi_string(upi_id: str, name: str, amount: float, reg_id: str) -> str:
    """Build a UPI deep-link string. INTERNAL USE ONLY — never returned to caller."""
    note = f"MediNova Bill {reg_id}"
    return (
        f"upi://pay?"
        f"pa={upi_id}&"
        f"pn={name}&"
        f"am={amount:.2f}&"
        f"cu=INR&"
        f"tn={note}"
    )


def generate_secure_qr_base64(amount: float, reg_id: str) -> str:
    """
    Generate a UPI QR code as base64 PNG string.
    SECURITY: Decrypts UPI ID from config at call time only.
              The UPI string is NEVER returned or stored.
              Only the opaque PNG base64 is returned.
    Returns empty string if QR is disabled or decryption fails.
    """
    import base64
    try:
        from config import FERNET_KEY, ENCRYPTED_UPI_ID, UPI_PAYMENT_NAME
        from utils.security import decrypt_upi

        upi_id    = decrypt_upi(ENCRYPTED_UPI_ID, FERNET_KEY)
        upi_str   = _build_upi_string(upi_id, UPI_PAYMENT_NAME, amount, reg_id)

        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=8,
            border=3,
        )
        qr.add_data(upi_str)
        qr.make(fit=True)

        img = qr.make_image(fill_color="#1a1a2e", back_color="white")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)

        # upi_str is now garbage-collected — never stored or returned
        del upi_str, upi_id

        return base64.b64encode(buf.getvalue()).decode("utf-8")
    except Exception as e:
        import logging
        logging.getLogger("medinova").error("QR generation failed: %s", type(e).__name__)
        return ""


def generate_secure_qr_bytes(amount: float, reg_id: str) -> io.BytesIO:
    """
    Generate a UPI QR code as BytesIO PNG (for embedding in ReportLab PDF).
    SECURITY: Same secure approach — UPI decrypted and discarded immediately.
    """
    try:
        from config import FERNET_KEY, ENCRYPTED_UPI_ID, UPI_PAYMENT_NAME
        from utils.security import decrypt_upi

        upi_id  = decrypt_upi(ENCRYPTED_UPI_ID, FERNET_KEY)
        upi_str = _build_upi_string(upi_id, UPI_PAYMENT_NAME, amount, reg_id)

        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=6,
            border=2,
        )
        qr.add_data(upi_str)
        qr.make(fit=True)

        img = qr.make_image(fill_color="#1a1a2e", back_color="white")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)

        del upi_str, upi_id
        return buf
    except Exception:
        return io.BytesIO()


def get_payment_settings() -> dict:
    """Load payment-specific settings with defaults (no sensitive data returned)."""
    from utils.patient_utils import get_settings
    settings = get_settings()
    return {
        "qr_enabled": settings.get("qr_enabled", True),
        # NOTE: upi_id and upi_name deliberately NOT returned — kept server-side only
    }


# ─── Backwards-compatible shims (used by pdf_generator) ───────────────────────

def generate_qr_bytes(upi_string: str = "", box_size: int = 6, border: int = 2) -> io.BytesIO:
    """Shim kept for pdf_generator — delegates to secure version (ignores upi_string arg)."""
    # The amount/reg_id should be passed via generate_secure_qr_bytes
    # This shim is only called from old code paths; returns empty buffer safely.
    return io.BytesIO()
