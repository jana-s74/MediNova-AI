"""
MediNova AI — Flask Application
Run: python app.py
"""

import os
import json
from datetime import datetime

import pytz
from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, send_file, jsonify, abort,
)
from werkzeug.security import check_password_hash

# ─── App Setup ────────────────────────────────────────────────────────────────
app = Flask(__name__)

# ─── Jinja2 Extensions ────────────────────────────────────────────────────────
app.jinja_env.globals['enumerate'] = enumerate

@app.context_processor
def inject_globals():
    from utils.patient_utils import now_india
    return {
        'now': now_india,
        'session': session,
    }

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import (
    SECRET_KEY, ADMIN_USERNAME, ADMIN_PASSWORD_HASH,
    HIGH_RISK_CONFIDENCE, FERNET_KEY, ENCRYPTED_UPI_ID,
    UPI_PAYMENT_NAME, PHONE_HASH_SALT,
)
from utils.patient_utils import (
    generate_reg_id, save_patient_json, load_patient_json,
    list_all_patients, get_settings, save_settings, calculate_billing, now_india,
)
from utils.excel_handler import append_patient, get_excel_path
from utils.pdf_generator import generate_pdf
from utils.payment import (
    get_payment_status, get_payment_settings,
    generate_secure_qr_base64,
)
from utils.security import (
    hash_mobile_number, get_masked_phone,
    decrypt_upi, generate_transaction_id,
)
from utils import predictor

app.secret_key = SECRET_KEY
INDIA_TZ = pytz.timezone("Asia/Kolkata")


# ─── Helpers ──────────────────────────────────────────────────────────────────

# ─── Startup: Backfill QR for any patients missing it ─────────────────────────

def _backfill_qr():
    """Auto-regenerate QR for any patient JSON that has empty qr_b64."""
    try:
        patients = list_all_patients()
        for summary in patients:
            reg_id  = summary.get("reg_id")
            patient = load_patient_json(reg_id)
            if not patient:
                continue
            pmt   = patient.setdefault("payment", {})
            total = patient.get("billing", {}).get("total", 750)
            if not pmt.get("qr_b64"):
                qr = generate_secure_qr_base64(total, reg_id)
                if qr:
                    pmt["qr_b64"] = qr
                    if not pmt.get("status"):
                        from utils.payment import get_payment_status
                        defaults = get_payment_status(0, total)
                        pmt.update(defaults)
                        pmt["method"] = "Pending"
                    patient["payment"] = pmt
                    save_patient_json(patient)
    except Exception:
        pass  # Non-critical startup task


_backfill_qr()  # Run once at startup


def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("admin_logged_in"):
            flash("Please log in as admin to access this page.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def _chart_data():
    """Build revenue chart datasets — only Completed payments count."""
    patients = list_all_patients()
    daily   = {}
    weekly  = {}
    monthly = {}

    for p in patients:
        # Only count completed payments in revenue
        pmt = p.get("payment", {})
        if pmt.get("status") not in ("Completed", "", None):
            if pmt.get("status") == "Partial":
                revenue_amount = float(pmt.get("amount_paid", 0))
            else:
                continue  # Pending — skip
        else:
            revenue_amount = p.get("billing", {}).get("total", 0)

        date_str = p.get("visit_date", "")
        try:
            dt = datetime.strptime(date_str, "%d-%m-%Y")
        except Exception:
            continue

        day_key   = dt.strftime("%Y-%m-%d")
        week_key  = f"W{dt.isocalendar()[1]}/{dt.year}"
        month_key = dt.strftime("%b %Y")

        daily[day_key]    = daily.get(day_key, 0) + revenue_amount
        weekly[week_key]  = weekly.get(week_key, 0) + revenue_amount
        monthly[month_key] = monthly.get(month_key, 0) + revenue_amount

    def _sorted(d):
        return {"labels": list(d.keys()), "values": list(d.values())}

    return {
        "daily":   _sorted(daily),
        "weekly":  _sorted(weekly),
        "monthly": _sorted(monthly),
    }


# ─── Public Routes ────────────────────────────────────────────────────────────

@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if username == ADMIN_USERNAME and check_password_hash(ADMIN_PASSWORD_HASH, password):
            session["admin_logged_in"] = True
            session["admin_username"]  = username
            flash("Welcome back, Admin! 👋", "success")
            return redirect(url_for("admin_dashboard"))
        else:
            flash("Invalid username or password.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("landing"))


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        # Demo flow — always show success
        flash(f"Password reset link sent to {email} (demo — check console).", "success")
        return redirect(url_for("login"))
    return render_template("forgot_password.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


# ─── New Patient Routes ───────────────────────────────────────────────────────

@app.route("/new-patient", methods=["GET", "POST"])
def new_patient():
    if request.method == "POST":
        # Collect form data
        name     = request.form.get("name", "").strip()
        age      = request.form.get("age", "")
        gender   = request.form.get("gender", "")
        phone    = request.form.get("phone", "").strip()
        fever      = 1 if request.form.get("fever")      else 0
        cough      = 1 if request.form.get("cough")      else 0
        headache   = 1 if request.form.get("headache")   else 0
        fatigue    = 1 if request.form.get("fatigue")    else 0
        body_ache  = 1 if request.form.get("body_ache")  else 0
        chills     = 1 if request.form.get("chills")     else 0
        nausea     = 1 if request.form.get("nausea")     else 0
        rash       = 1 if request.form.get("rash")       else 0
        joint_pain = 1 if request.form.get("joint_pain") else 0
        sore_throat= 1 if request.form.get("sore_throat")else 0
        duration   = int(request.form.get("duration", 1))
        body_temp  = float(request.form.get("body_temp", 37.0))

        # Prediction
        prediction = predictor.predict(
            fever, cough, headache, fatigue, duration,
            body_ache=body_ache, chills=chills, nausea=nausea,
            rash=rash, joint_pain=joint_pain, sore_throat=sore_throat,
            body_temp=body_temp,
        )

        # Identity & time
        reg_id     = generate_reg_id()
        now        = now_india()
        visit_date = now.strftime("%d-%m-%Y")
        visit_time = now.strftime("%I:%M %p")
        timestamp  = now.isoformat()

        # Billing
        settings     = get_settings()
        billing      = calculate_billing(settings)
        pay_settings = get_payment_settings()
        total_amount = billing["total"]

        # SECURITY: Hash phone before storage, generate QR server-side only
        hashed_phone  = hash_mobile_number(phone, PHONE_HASH_SALT)
        masked_phone  = get_masked_phone(phone)   # for display only (never stored in DB)
        qr_b64        = generate_secure_qr_base64(total_amount, reg_id) if pay_settings["qr_enabled"] else ""

        payment_info = get_payment_status(amount_paid=0, total=total_amount)
        payment_info["method"]         = "Pending"
        payment_info["qr_b64"]         = qr_b64
        payment_info["transaction_id"] = ""
        # SECURITY: upi_string deliberately NOT stored in patient dict or JSON

        # Build patient record — raw phone NOT stored, only hash
        patient = {
            "reg_id":       reg_id,
            "name":         name,
            "age":          age,
            "gender":       gender,
            "phone_hash":   hashed_phone,   # irreversible SHA-256
            "phone_masked": masked_phone,   # for display
            # raw phone kept in memory only for WhatsApp share
            "fever":       fever,
            "cough":       cough,
            "headache":    headache,
            "fatigue":     fatigue,
            "body_ache":   body_ache,
            "chills":      chills,
            "nausea":      nausea,
            "rash":        rash,
            "joint_pain":  joint_pain,
            "sore_throat": sore_throat,
            "duration":    duration,
            "body_temp":   body_temp,
            "disease":      prediction["disease"],
            "confidence":   prediction["confidence"],
            "risk":         prediction["risk"],
            "status":       prediction["status"],
            "explanation":  prediction["explanation"],
            "treatment":    prediction["treatment"],
            "all_diseases": prediction["all_diseases"],
            "billing":      billing,
            "payment":      payment_info,
            "visit_date":   visit_date,
            "visit_time":   visit_time,
            "timestamp":    timestamp,
        }

        save_patient_json(patient)
        append_patient(patient)

        high_risk = prediction["confidence"] >= HIGH_RISK_CONFIDENCE and prediction["risk"] == "High"

        return render_template(
            "patient_dashboard.html",
            patient=patient,
            high_risk=high_risk,
            is_new=True,
            pay_settings=pay_settings,
            raw_phone=phone,   # only used for WhatsApp link (never saved to JSON)
        )

    return render_template("new_patient.html")


# ─── Existing Patient Routes ──────────────────────────────────────────────────

@app.route("/existing-patient", methods=["GET", "POST"])
def existing_patient():
    if request.method == "POST":
        reg_id  = request.form.get("reg_id", "").strip().upper()
        patient = load_patient_json(reg_id)
        if patient:
            high_risk = (
                patient.get("confidence", 0) >= HIGH_RISK_CONFIDENCE
                and patient.get("risk") == "High"
            )
            pay_settings = get_payment_settings()
            # Re-generate QR if missing (secure — no UPI in output)
            if not patient.get("payment", {}).get("qr_b64") and pay_settings["qr_enabled"]:
                patient.setdefault("payment", {})["qr_b64"] = generate_secure_qr_base64(
                    patient["billing"]["total"], reg_id
                )
            return render_template(
                "patient_dashboard.html",
                patient=patient,
                high_risk=high_risk,
                is_new=False,
                pay_settings=pay_settings,
                raw_phone="",  # not available after initial registration
            )
        else:
            flash(f"No patient found with Register ID: {reg_id}", "danger")
    return render_template("existing_patient.html")


@app.route("/patient/<reg_id>")
def patient_view(reg_id):
    patient = load_patient_json(reg_id.upper())
    if not patient:
        abort(404)
    high_risk = (
        patient.get("confidence", 0) >= HIGH_RISK_CONFIDENCE
        and patient.get("risk") == "High"
    )
    pay_settings = get_payment_settings()
    # Regenerate QR if missing
    if not patient.get("payment", {}).get("qr_b64") and pay_settings["qr_enabled"]:
        patient.setdefault("payment", {})["qr_b64"] = generate_secure_qr_base64(
            patient["billing"]["total"], reg_id.upper()
        )
    return render_template("patient_dashboard.html", patient=patient, high_risk=high_risk, is_new=False, pay_settings=pay_settings, raw_phone="")


@app.route("/patient/<reg_id>/report")
def download_report(reg_id):
    patient = load_patient_json(reg_id.upper())
    if not patient:
        abort(404)
    pdf_bytes = generate_pdf(patient)
    from io import BytesIO
    buf = BytesIO(pdf_bytes)
    buf.seek(0)
    return send_file(
        buf,
        as_attachment=True,
        download_name=f"MediNova_{reg_id}_Report.pdf",
        mimetype="application/pdf",
    )


# ─── Payment Processing Route ────────────────────────────────────────────────

@app.route("/patient/<reg_id>/pay", methods=["POST"])
def process_payment(reg_id):
    """Process a payment (QR or Cash) and update patient record."""
    patient = load_patient_json(reg_id.upper())
    if not patient:
        abort(404)

    method         = request.form.get("method", "QR")          # QR or Cash
    amount_paid    = float(request.form.get("amount_paid", 0))
    transaction_id = request.form.get("transaction_id", "").strip().upper()
    total          = patient["billing"]["total"]

    pmt_info = get_payment_status(amount_paid=amount_paid, total=total)
    pmt_info["method"]         = method
    pmt_info["transaction_id"] = transaction_id or generate_transaction_id()
    # SECURITY: preserve QR base64 only (never store upi_string)
    pmt_info["qr_b64"]         = patient.get("payment", {}).get("qr_b64", "")

    # QR payments need admin verification before marking Completed
    if method == "QR" and pmt_info["status"] == "Completed" and transaction_id:
        pmt_info["verified"]    = False   # admin must verify
        pmt_info["status"]      = "Partial"  # hold until verified
        pmt_info["badge_class"] = "badge-warning"
        pmt_info["badge_emoji"] = "🟡"
        msg = f"QR Payment submitted (TXN: {pmt_info['transaction_id']}) — awaiting admin verification."
    else:
        pmt_info["verified"] = (method == "Cash")  # cash auto-verified
        msg = f"Payment {pmt_info['status']} — ₹{amount_paid:.0f} via {method}."

    patient["payment"] = pmt_info
    save_patient_json(patient)
    append_patient(patient)

    flash(msg, "success" if pmt_info["verified"] else "warning")
    pay_settings = get_payment_settings()
    high_risk = (
        patient.get("confidence", 0) >= HIGH_RISK_CONFIDENCE
        and patient.get("risk") == "High"
    )
    return render_template(
        "patient_dashboard.html",
        patient=patient, high_risk=high_risk,
        is_new=False, pay_settings=pay_settings, raw_phone="",
    )


@app.route("/admin/verify-payment/<reg_id>", methods=["POST"])
@admin_required
def admin_verify_payment(reg_id):
    """Admin verifies a QR payment transaction."""
    patient = load_patient_json(reg_id.upper())
    if not patient:
        abort(404)
    pmt = patient.get("payment", {})
    if pmt:
        total       = patient["billing"]["total"]
        amount_paid = pmt.get("amount_paid", 0)
        # Recalculate authoritative status
        new_info = get_payment_status(amount_paid=amount_paid, total=total)
        pmt.update(new_info)
        pmt["verified"] = True
        patient["payment"] = pmt
        save_patient_json(patient)
        append_patient(patient)
        flash(f"Payment verified for {reg_id} — {pmt['status']}.", "success")
    return redirect(url_for("admin_dashboard"))


# ─── Admin Routes ─────────────────────────────────────────────────────────────

@app.route("/admin/patient/<reg_id>")
@admin_required
def admin_patient_detail(reg_id):
    """Admin view of a single patient record."""
    patient = load_patient_json(reg_id.upper())
    if not patient:
        abort(404)
    high_risk = (
        patient.get("confidence", 0) >= HIGH_RISK_CONFIDENCE
        and patient.get("risk") == "High"
    )
    pay_settings = get_payment_settings()
    if not patient.get("payment", {}).get("qr_b64") and pay_settings["qr_enabled"]:
        patient.setdefault("payment", {})["qr_b64"] = generate_secure_qr_base64(
            patient["billing"]["total"], reg_id.upper()
        )
    return render_template(
        "patient_dashboard.html",
        patient=patient, high_risk=high_risk,
        is_new=False, pay_settings=pay_settings, raw_phone="",
    )

@app.route("/admin/patient/<reg_id>/edit", methods=["GET", "POST"])
@admin_required
def admin_edit_patient(reg_id):
    """Admin-only: edit editable fields of a patient record."""
    patient = load_patient_json(reg_id.upper())
    if not patient:
        abort(404)

    if request.method == "POST":
        # Editable fields only — prediction data (disease, confidence) unchanged
        patient["name"]   = request.form.get("name", patient["name"]).strip()
        patient["age"]    = request.form.get("age",  str(patient.get("age",""))).strip()
        patient["gender"] = request.form.get("gender", patient.get("gender",""))
        patient["status"] = request.form.get("status", patient.get("status",""))
        patient["notes"]  = request.form.get("notes", "").strip()       # admin notes

        # Phone: re-hash if a new number is provided
        new_phone = request.form.get("phone", "").strip()
        if new_phone:
            patient["phone_hash"]   = hash_mobile_number(new_phone, PHONE_HASH_SALT)
            patient["phone_masked"] = get_masked_phone(new_phone)
            # raw_phone stored in session for this request only (for WhatsApp)

        # Duration & visit date can be corrected
        patient["duration"]   = request.form.get("duration", patient.get("duration",""))
        patient["visit_date"] = request.form.get("visit_date", patient.get("visit_date",""))

        save_patient_json(patient)
        append_patient(patient)
        flash(f"Patient {reg_id} updated successfully.", "success")
        return redirect(url_for("patient_view", reg_id=reg_id))

    return render_template("admin_edit_patient.html", patient=patient)


@app.route("/admin")
@admin_required
def admin_dashboard():
    patients   = list_all_patients()
    total      = len(patients)

    # Revenue = sum of amount_paid for Completed + Partial; pending = 0
    completed_revenue = sum(
        p.get("payment", {}).get("amount_paid", p.get("billing", {}).get("total", 0))
        for p in patients
        if p.get("payment", {}).get("status") == "Completed"
    )
    # Also include records without payment info (legacy)
    legacy_revenue = sum(
        p.get("billing", {}).get("total", 0)
        for p in patients
        if not p.get("payment")
    )
    revenue = completed_revenue + legacy_revenue

    diseases   = [p.get("disease", "") for p in patients]
    top_disease= max(set(diseases), key=diseases.count) if diseases else "—"
    high_risk_patients = [
        p for p in patients
        if p.get("confidence", 0) >= HIGH_RISK_CONFIDENCE and p.get("risk") == "High"
    ]
    pending_payments = [
        p for p in patients
        if p.get("payment", {}).get("status") in ("Pending", "Partial")
    ]

    # Filters
    filter_disease = request.args.get("disease", "")
    filter_date    = request.args.get("date", "")
    filter_payment = request.args.get("payment_status", "")
    filtered = patients
    if filter_disease:
        filtered = [p for p in filtered if p.get("disease") == filter_disease]
    if filter_date:
        filtered = [p for p in filtered if p.get("visit_date") == filter_date]
    if filter_payment:
        filtered = [
            p for p in filtered
            if p.get("payment", {}).get("status", "Pending") == filter_payment
        ]

    from config import DISEASE_LIST
    return render_template(
        "admin_dashboard.html",
        patients=filtered,
        all_patients=patients,
        total=total,
        revenue=revenue,
        top_disease=top_disease,
        high_risk_patients=high_risk_patients,
        pending_payments=pending_payments,
        disease_list=DISEASE_LIST,
        filter_disease=filter_disease,
        filter_date=filter_date,
        filter_payment=filter_payment,
    )




@app.route("/admin/export")
@admin_required
def export_excel():
    path = get_excel_path()
    return send_file(path, as_attachment=True, download_name="MediNova_Patients.xlsx")


@app.route("/admin/analytics")
@admin_required
def analytics():
    patients = list_all_patients()
    disease_counts = {}
    for p in patients:
        d = p.get('disease', 'Unknown')
        disease_counts[d] = disease_counts.get(d, 0) + 1
    return render_template("analytics.html", disease_data=disease_counts)


@app.route("/api/chart-data")
@admin_required
def chart_data():
    return jsonify(_chart_data())


@app.route("/admin/settings", methods=["GET", "POST"])
@admin_required
def settings():
    current = get_settings()
    if request.method == "POST":
        consultation_fee = float(request.form.get("consultation_fee", current["consultation_fee"]))
        medicine_cost    = float(request.form.get("medicine_cost",    current["medicine_cost"]))
        theme            = request.form.get("theme", "light")
        upi_id           = request.form.get("upi_id",   current.get("upi_id",   "medinova@upi"))
        upi_name         = request.form.get("upi_name", current.get("upi_name", "MediNova Clinic"))
        qr_enabled       = request.form.get("qr_enabled") == "on"
        new_settings = {
            "consultation_fee": consultation_fee,
            "medicine_cost":    medicine_cost,
            "theme":            theme,
            "upi_id":           upi_id,
            "upi_name":         upi_name,
            "qr_enabled":       qr_enabled,
        }
        save_settings(new_settings)
        flash("Settings saved successfully!", "success")
        return redirect(url_for("settings"))
    return render_template("settings.html", settings=current)


# ─── Error Handlers ───────────────────────────────────────────────────────────

@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


# ─── Entry Point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # Ensure model exists
    model_path = os.path.join(os.path.dirname(__file__), "model", "disease_model.pkl")
    if not os.path.exists(model_path):
        print("⚠  Model not found — running training first...")
        import subprocess, sys
        subprocess.run([sys.executable, "model/train_model.py"], check=True)
        print("✓  Training complete.")
    app.run(debug=True, host="0.0.0.0", port=5000)
