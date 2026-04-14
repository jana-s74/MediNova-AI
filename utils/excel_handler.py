"""Excel handler — create / append rows to patients.xlsx using openpyxl."""
import os
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

BASE_DIR    = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXCEL_PATH  = os.path.join(BASE_DIR, "patients.xlsx")

HEADERS = [
    "RegID", "Name", "Age", "Gender",
    "Fever", "Cough", "Headache", "Fatigue", "Duration(days)",
    "Disease", "Confidence(%)", "Risk", "Status",
    "Consultation Fee", "Medicine Cost", "Total Charges",
    "Payment Method", "Amount Paid", "Change/Remaining", "Payment Status",
    "Date", "Time",
]

HEADER_FILL  = PatternFill("solid", fgColor="1A73E8")
HEADER_FONT  = Font(bold=True, color="FFFFFF", size=10)
EVEN_FILL    = PatternFill("solid", fgColor="F0F4FF")
COMPLETED_FILL = PatternFill("solid", fgColor="E8F5E9")
PARTIAL_FILL   = PatternFill("solid", fgColor="FFF8E1")
PENDING_FILL   = PatternFill("solid", fgColor="FFEBEE")
BORDER       = Border(
    left=Side(style="thin"),  right=Side(style="thin"),
    top=Side(style="thin"),   bottom=Side(style="thin"),
)


def _ensure_workbook():
    """Create workbook with headers if it doesn't exist."""
    if not os.path.exists(EXCEL_PATH):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Patients"
        for col_idx, header in enumerate(HEADERS, 1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            cell.font      = HEADER_FONT
            cell.fill      = HEADER_FILL
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border    = BORDER
        ws.row_dimensions[1].height = 20
        wb.save(EXCEL_PATH)


def append_patient(patient: dict):
    """Append a patient row to patients.xlsx."""
    _ensure_workbook()
    wb = openpyxl.load_workbook(EXCEL_PATH)
    ws = wb.active
    row_idx = ws.max_row + 1

    billing = patient.get("billing", {})
    payment = patient.get("payment", {})
    pmt_status = payment.get("status", "Pending")
    amount_paid = payment.get("amount_paid", 0)
    change      = payment.get("change", 0)
    remaining   = payment.get("remaining", 0)
    balance_str = f"+{change:.2f} (change)" if change > 0 else f"-{remaining:.2f} (due)"

    row = [
        patient.get("reg_id", ""),
        patient.get("name", ""),
        patient.get("age", ""),
        patient.get("gender", ""),
        "Yes" if patient.get("fever")    else "No",
        "Yes" if patient.get("cough")    else "No",
        "Yes" if patient.get("headache") else "No",
        "Yes" if patient.get("fatigue")  else "No",
        patient.get("duration", ""),
        patient.get("disease", ""),
        patient.get("confidence", ""),
        patient.get("risk", ""),
        patient.get("status", ""),
        billing.get("consultation_fee", ""),
        billing.get("medicine_cost", ""),
        billing.get("total", ""),
        payment.get("method", "Pending"),
        amount_paid,
        balance_str if payment else "",
        pmt_status,
        patient.get("visit_date", ""),
        patient.get("visit_time", ""),
    ]

    # Row fill color based on payment status
    if pmt_status == "Completed":
        fill = COMPLETED_FILL
    elif pmt_status == "Partial":
        fill = PARTIAL_FILL
    elif pmt_status == "Pending":
        fill = PENDING_FILL
    else:
        fill = EVEN_FILL if row_idx % 2 == 0 else PatternFill()

    for col_idx, value in enumerate(row, 1):
        cell = ws.cell(row=row_idx, column=col_idx, value=value)
        cell.fill      = fill
        cell.alignment = Alignment(horizontal="center")
        cell.border    = BORDER

    # Auto-width
    for col in ws.columns:
        max_len = max((len(str(c.value)) if c.value else 0) for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 30)

    wb.save(EXCEL_PATH)


def get_excel_path() -> str:
    _ensure_workbook()
    return EXCEL_PATH
