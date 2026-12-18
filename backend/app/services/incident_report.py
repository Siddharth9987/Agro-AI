from fpdf import FPDF
from app.schemas.incidents import IncidentCaseDetail


def _safe(val: object) -> str:
    text = str(val or "-")
    for k, v in {"\u2014": "-", "\u2013": "-", "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u00b7": "|"}.items():
        text = text.replace(k, v)
    return text.encode("latin-1", "replace").decode("latin-1")


class _IncidentPdf(FPDF):
    def __init__(self, case_number: str, severity: str, status: str) -> None:
        super().__init__()
        self.case_number = case_number
        self.severity = severity.upper()
        self.status = status.upper()

    def header(self) -> None:
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(15, 45, 30)
        self.cell(0, 6, _safe(f"AgroAI Stewardship Case Report | {self.case_number}"), align="L")
        self.cell(0, 6, _safe(f"{self.severity} | {self.status}"), align="R", new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(220, 224, 220)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(3)

    def footer(self) -> None:
        self.set_y(-14)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(120, 120, 120)
        self.cell(0, 8, f"Page {self.page_no()} | {self.case_number} | Confidential Stewardship Record", align="C")


def generate_incident_pdf_bytes(case: IncidentCaseDetail) -> bytes:
    pdf = _IncidentPdf(case.case_number, case.severity, case.status)
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(15, 45, 30)
    pdf.multi_cell(190, 7, _safe(f"Case {case.case_number}: {case.summary}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)

    if case.urgent_review_required:
        pdf.set_fill_color(254, 226, 226)
        pdf.set_text_color(153, 27, 27)
        pdf.set_font("Helvetica", "B", 9)
        flags = ", ".join(case.safety_flags) if case.safety_flags else "Safety Escalation"
        pdf.multi_cell(190, 6, _safe(f"URGENT HUMAN REVIEW REQUIRED - Safety Flags: {flags}"), fill=True, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

    if case.is_demo_data:
        pdf.set_fill_color(236, 252, 203)
        pdf.set_text_color(15, 45, 30)
        pdf.set_font("Helvetica", "I", 8)
        pdf.multi_cell(190, 5, "SYNTHETIC DEMONSTRATION RECORD - Not a real customer complaint.", fill=True, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

    # 1. Case Metadata
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 45, 30)
    pdf.cell(0, 7, "1. Complaint & Product Details", new_x="LMARGIN", new_y="NEXT")
    rows = [
        ("Customer", f"{case.customer_name or '-'} ({case.customer_contact or 'No contact'})"),
        ("Product / Batch", f"{case.product_name or '-'} | Lot: {case.batch_lot_number or 'Not provided'}"),
        ("Crop / Region", f"{case.crop or '-'} | {case.region or '-'}"),
        ("Incident Date", case.incident_date or "-"),
        ("Category / Severity", f"{case.category} | {case.severity}"),
        ("Assigned To", case.assigned_to or "Unassigned"),
    ]
    for k, v in rows:
        pdf.set_x(10)
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(42, 6, _safe(f"{k}:"))
        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(148, 6, _safe(v), new_x="LMARGIN", new_y="NEXT")

    # 2. Description & AI Reasoning
    pdf.ln(2)
    pdf.set_x(10)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 45, 30)
    pdf.cell(0, 7, "2. Complaint Description & Triage Reasoning", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(40, 40, 40)
    pdf.multi_cell(190, 5, _safe(case.description or case.summary), new_x="LMARGIN", new_y="NEXT")
    if case.ai_reasoning:
        pdf.ln(1)
        pdf.set_x(10)
        pdf.set_font("Helvetica", "I", 8)
        pdf.multi_cell(190, 5, _safe(f"Triage Reasoning: {case.ai_reasoning}"), new_x="LMARGIN", new_y="NEXT")

    # 3. Root Cause, CAPA & Resolution
    pdf.ln(2)
    pdf.set_x(10)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 45, 30)
    pdf.cell(0, 7, "3. Investigation & Resolution", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(40, 40, 40)
    for label, val in [
        ("Root Cause", case.root_cause or "Pending investigation"),
        ("CAPA Actions", case.capa_actions or "None recorded"),
        ("Resolution", case.resolution_details or "Pending resolution"),
        ("Customer Comm.", case.customer_communication or "None recorded"),
    ]:
        pdf.set_x(10)
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(35, 5.5, _safe(f"{label}:"))
        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(155, 5.5, _safe(val), new_x="LMARGIN", new_y="NEXT")

    # 4. Audit & Investigation Timeline
    pdf.ln(2)
    pdf.set_x(10)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(15, 45, 30)
    pdf.cell(0, 7, "4. Investigation Timeline", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(40, 40, 40)
    for ev in case.events[:20]:
        pdf.set_x(10)
        pdf.multi_cell(
            190,
            4.5,
            _safe(f"[{ev.created_at[:19]} | {ev.event_type} | {ev.actor_email or 'system'}] {ev.note}"),
            new_x="LMARGIN",
            new_y="NEXT",
        )

    return bytes(pdf.output())
