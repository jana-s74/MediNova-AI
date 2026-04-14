"""PDF report generator using ReportLab."""
import os
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, Image
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT

# ─── Colour palette ───────────────────────────────────────────────────────────
PRIMARY   = colors.HexColor("#1A73E8")
SECONDARY = colors.HexColor("#34A853")
DANGER    = colors.HexColor("#EA4335")
WARNING   = colors.HexColor("#FBBC05")
LIGHT_BG  = colors.HexColor("#F0F4FF")
WHITE     = colors.white
DARK      = colors.HexColor("#202124")
GREY      = colors.HexColor("#5F6368")

RISK_COLORS = {
    "Low":      SECONDARY,
    "Moderate": WARNING,
    "High":     DANGER,
}


def _styles():
    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle(
            "title", parent=base["Title"],
            fontSize=22, textColor=PRIMARY, spaceAfter=4, alignment=TA_CENTER,
        ),
        "subtitle": ParagraphStyle(
            "subtitle", parent=base["Normal"],
            fontSize=10, textColor=GREY, alignment=TA_CENTER, spaceAfter=12,
        ),
        "section": ParagraphStyle(
            "section", parent=base["Heading2"],
            fontSize=13, textColor=PRIMARY, spaceBefore=14, spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "body", parent=base["Normal"],
            fontSize=10, textColor=DARK, spaceAfter=4,
        ),
        "day_title": ParagraphStyle(
            "day_title", parent=base["Normal"],
            fontSize=10, textColor=WHITE, spaceAfter=2,
        ),
        "disclaimer": ParagraphStyle(
            "disclaimer", parent=base["Normal"],
            fontSize=8, textColor=GREY, alignment=TA_CENTER, spaceBefore=16,
        ),
    }
    return styles


def generate_pdf(patient: dict) -> bytes:
    """Generate full patient PDF report. Returns bytes."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        topMargin=1.5*cm, bottomMargin=1.5*cm,
        leftMargin=2*cm, rightMargin=2*cm,
    )
    s = _styles()
    story = []

    # ── Header ────────────────────────────────────────────────────────────────
    story.append(Paragraph("🏥 MediNova AI", s["title"]))
    story.append(Paragraph("AI-Powered Healthcare Management System", s["subtitle"]))
    story.append(HRFlowable(width="100%", thickness=1, color=PRIMARY, spaceAfter=10))

    # ── Patient Information ───────────────────────────────────────────────────
    story.append(Paragraph("Patient Information", s["section"]))
    info_data = [
        ["Register ID", patient.get("reg_id", "—"),
         "Visit Date", patient.get("visit_date", "—")],
        ["Name", patient.get("name", "—"),
         "Visit Time", patient.get("visit_time", "—")],
        ["Age", str(patient.get("age", "—")),
         "Gender", patient.get("gender", "—")],
        ["Phone", patient.get("phone", "—"), "", ""],
    ]
    info_table = Table(info_data, colWidths=[3.5*cm, 5.5*cm, 3.5*cm, 5.5*cm])
    info_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), LIGHT_BG),
        ("BACKGROUND", (2, 0), (2, -1), LIGHT_BG),
        ("FONTNAME",   (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE",   (0, 0), (-1, -1), 9),
        ("FONTNAME",   (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME",   (2, 0), (2, -1), "Helvetica-Bold"),
        ("GRID",       (0, 0), (-1, -1), 0.5, colors.HexColor("#DADCE0")),
        ("ROWBACKGROUND", (0, 0), (-1, -1), [WHITE, LIGHT_BG]),
        ("PADDING",    (0, 0), (-1, -1), 6),
    ]))
    story.append(info_table)

    # ── Symptoms ──────────────────────────────────────────────────────────────
    story.append(Paragraph("Reported Symptoms", s["section"]))
    symptom_labels = [
        ("Fever",    patient.get("fever", 0)),
        ("Cough",    patient.get("cough", 0)),
        ("Headache", patient.get("headache", 0)),
        ("Fatigue",  patient.get("fatigue", 0)),
    ]
    sym_row = [[f"{'✔' if v else '✘'}  {lbl}" for lbl, v in symptom_labels] +
               [f"Duration: {patient.get('duration', '—')} day(s)"]]
    sym_table = Table(sym_row, colWidths=[3.5*cm]*4 + [5.5*cm])
    sym_table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ALIGN",    (0, 0), (-1, -1), "CENTER"),
        ("PADDING",  (0, 0), (-1, -1), 8),
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DADCE0")),
    ]))
    story.append(sym_table)

    # ── Diagnosis ─────────────────────────────────────────────────────────────
    story.append(Paragraph("AI Diagnosis", s["section"]))
    risk = patient.get("risk", "Low")
    risk_color = RISK_COLORS.get(risk, SECONDARY)
    diag_data = [
        ["Predicted Disease", patient.get("disease", "—"),
         "Confidence", f"{patient.get('confidence', 0)}%"],
        ["Risk Level", risk,
         "Patient Status", patient.get("status", "—")],
    ]
    diag_table = Table(diag_data, colWidths=[3.5*cm, 5.5*cm, 3.5*cm, 5.5*cm])
    diag_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), LIGHT_BG),
        ("BACKGROUND", (2, 0), (2, -1), LIGHT_BG),
        ("FONTNAME",   (0, 0), (-1, -1), "Helvetica"),
        ("FONTNAME",   (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME",   (2, 0), (2, -1), "Helvetica-Bold"),
        ("FONTSIZE",   (0, 0), (-1, -1), 9),
        ("GRID",       (0, 0), (-1, -1), 0.5, colors.HexColor("#DADCE0")),
        ("PADDING",    (0, 0), (-1, -1), 6),
        ("TEXTCOLOR",  (1, 1), (1, 1), risk_color),
    ]))
    story.append(diag_table)
    story.append(Spacer(1, 6))
    explanation = patient.get("explanation", "")
    story.append(Paragraph(f"<i>Clinical Note: {explanation}</i>", s["body"]))

    # ── Treatment Plan ────────────────────────────────────────────────────────
    story.append(Paragraph("7-Day Treatment Plan", s["section"]))
    treatment = patient.get("treatment", [])
    day_colors_list = [
        colors.HexColor("#1A73E8"), colors.HexColor("#34A853"),
        colors.HexColor("#FBBC05"), colors.HexColor("#EA4335"),
        colors.HexColor("#9C27B0"), colors.HexColor("#00BCD4"),
        colors.HexColor("#FF5722"),
    ]
    treat_data = []
    for i, day_text in enumerate(treatment[:7]):
        day_label = f"Day {i+1}"
        treat_data.append([day_label, day_text])

    treat_table = Table(treat_data, colWidths=[2*cm, 15.8*cm])
    treat_style = TableStyle([
        ("FONTSIZE",  (0, 0), (-1, -1), 9),
        ("FONTNAME",  (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME",  (1, 0), (1, -1), "Helvetica"),
        ("VALIGN",    (0, 0), (-1, -1), "MIDDLE"),
        ("PADDING",   (0, 0), (-1, -1), 7),
        ("GRID",      (0, 0), (-1, -1), 0.5, colors.HexColor("#DADCE0")),
        ("TEXTCOLOR", (1, 0), (1, -1), DARK),
    ])
    for i, c in enumerate(day_colors_list[:len(treat_data)]):
        treat_style.add("BACKGROUND", (0, i), (0, i), c)
        treat_style.add("TEXTCOLOR",  (0, i), (0, i), WHITE)
        treat_style.add("BACKGROUND", (1, i), (1, i), LIGHT_BG if i % 2 == 0 else WHITE)
    treat_table.setStyle(treat_style)
    story.append(treat_table)

    # ── Billing ───────────────────────────────────────────────────────────────
    story.append(Paragraph("Billing Summary", s["section"]))
    billing = patient.get("billing", {})
    bill_data = [
        ["Description", "Amount (INR)"],
        ["Consultation Fee", f"₹ {billing.get('consultation_fee', 0):.2f}"],
        ["Medicine Cost",    f"₹ {billing.get('medicine_cost', 0):.2f}"],
        ["Total Charges",   f"₹ {billing.get('total', 0):.2f}"],
    ]
    bill_table = Table(bill_data, colWidths=[12*cm, 5.8*cm])
    bill_table.setStyle(TableStyle([
        ("BACKGROUND",  (0, 0), (-1, 0), PRIMARY),
        ("TEXTCOLOR",   (0, 0), (-1, 0), WHITE),
        ("FONTNAME",    (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME",    (0, 1), (-1, -2), "Helvetica"),
        ("FONTNAME",    (0, -1), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE",    (0, 0), (-1, -1), 10),
        ("BACKGROUND",  (0, -1), (-1, -1), LIGHT_BG),
        ("GRID",        (0, 0), (-1, -1), 0.5, colors.HexColor("#DADCE0")),
        ("ALIGN",       (1, 0), (1, -1), "RIGHT"),
        ("PADDING",     (0, 0), (-1, -1), 8),
        ("ROWBACKGROUND", (0, 1), (-1, -2), [WHITE, LIGHT_BG]),
    ]))
    story.append(bill_table)

    # ── Payment Info + QR Code ────────────────────────────────────────────
    payment = patient.get("payment", {})
    if payment:
        story.append(Paragraph("Payment Information", s["section"]))

        pmt_status = payment.get("status", "Pending")
        status_color = {
            "Completed": SECONDARY,
            "Partial":   WARNING,
            "Pending":   DANGER,
        }.get(pmt_status, DANGER)

        amount_paid = payment.get("amount_paid", 0)
        change      = payment.get("change", 0)
        remaining   = payment.get("remaining", 0)
        method      = payment.get("method", "Pending")

        pmt_data = [
            ["Payment Status", pmt_status,     "Method",        method],
            ["Total Bill",     f"INR {patient['billing'].get('total', 0):.2f}",
             "Amount Paid",    f"INR {amount_paid:.2f}"],
        ]
        if payment.get("transaction_id"):
            pmt_data.append(["Transaction ID", payment.get("transaction_id"), "", ""])
        if pmt_status == "Completed" and change > 0:
            pmt_data.append(["Change Returned", f"INR {change:.2f}", "", ""])
        elif pmt_status in ("Pending", "Partial") and remaining > 0:
            pmt_data.append(["Balance Due", f"INR {remaining:.2f}", "", ""])

        pmt_table = Table(pmt_data, colWidths=[3.5*cm, 5.5*cm, 3.5*cm, 5.5*cm])
        pmt_style = TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), LIGHT_BG),
            ("BACKGROUND", (2, 0), (2, -1), LIGHT_BG),
            ("FONTNAME",   (0, 0), (-1, -1), "Helvetica"),
            ("FONTNAME",   (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTNAME",   (2, 0), (2, -1), "Helvetica-Bold"),
            ("FONTSIZE",   (0, 0), (-1, -1), 9),
            ("GRID",       (0, 0), (-1, -1), 0.5, colors.HexColor("#DADCE0")),
            ("PADDING",    (0, 0), (-1, -1), 6),
            ("TEXTCOLOR",  (1, 0), (1, 0), status_color),
        ])
        pmt_table.setStyle(pmt_style)
        story.append(pmt_table)

        # QR Code
        upi_string = payment.get("upi_string", "")
        # SECURITY: Use secure QR generation (UPI decrypted server-side only)
        try:
            from utils.payment import generate_secure_qr_bytes
            qr_buf = generate_secure_qr_bytes(
                patient.get("billing", {}).get("total", 0),
                patient.get("reg_id", "")
            )
            if qr_buf and qr_buf.getbuffer().nbytes > 0:
                story.append(Spacer(1, 8))
                qr_img = Image(qr_buf, width=3.5*cm, height=3.5*cm)
                qr_table = Table(
                    [[qr_img, Paragraph(
                        f"<b>Scan to Pay via UPI</b><br/>"
                        f"Amount: INR {patient['billing'].get('total', 0):.2f}<br/>"
                        f"Ref: {patient.get('reg_id', '')}<br/>"
                        f"<font color='#5F6368' size='8'>Powered by MediNova AI</font>",
                        s["body"]
                    )]],
                    colWidths=[4*cm, 13.8*cm]
                )
                qr_table.setStyle(TableStyle([
                    ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
                    ("PADDING",    (0, 0), (-1, -1), 8),
                    ("BOX",        (0, 0), (-1, -1), 0.5, colors.HexColor("#DADCE0")),
                    ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
                ]))
                story.append(qr_table)
        except Exception:
            pass  # Skip QR if generation fails

    # ── Footer ────────────────────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=0.5, color=GREY, spaceBefore=20))
    story.append(Paragraph(
        "⚠ Disclaimer: This report is AI-generated for educational/demo purposes only. "
        "Please consult a licensed physician for medical advice.",
        s["disclaimer"]
    ))

    doc.build(story)
    return buffer.getvalue()
