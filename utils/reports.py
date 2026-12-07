"""Timestamp formatting (EAT) and branded A4 PDF report generation for the Admin Dashboard."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from io import BytesIO
from typing import Mapping

import pandas as pd

try:
    from fpdf import FPDF

    _FPDF_IMPORT_ERROR: Exception | None = None
except ModuleNotFoundError as exc:
    FPDF = None  # type: ignore[assignment,misc]
    _FPDF_IMPORT_ERROR = exc

try:
    import qrcode

    _QRCODE_IMPORT_ERROR: Exception | None = None
except ModuleNotFoundError as exc:
    qrcode = None  # type: ignore[assignment]
    _QRCODE_IMPORT_ERROR = exc

from utils.constants import (
    CONTACT_NUMBER,
    EVENT_NAME,
    EVENT_TAGLINE,
    GUIDANCE_CONTACT_NAME,
    GUIDANCE_WHATSAPP_NUMBER,
    PAYMENT_CODE,
    PAYMENT_NETWORK,
    PAYMENT_RECIPIENT,
    PAYMENT_USSD,
    REGISTRATION_FEE_UGX,
    SECONDARY_CONTACT_NUMBER,
)

EAT_TZ = timezone(timedelta(hours=3))


class PdfGenerationError(Exception):
    """Raised when PDF generation dependencies are unavailable."""


def format_eat_timestamp(raw: object) -> str:
    """Format stored ISO timestamps into readable East Africa Time (e.g. 04 Dec 2026, 10:30 AM)."""
    text = "" if raw is None else str(raw).strip()
    if not text or text.lower() == "nan":
        return "—"
    normalized = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return text
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    eat_dt = parsed.astimezone(EAT_TZ)
    return eat_dt.strftime("%d %b %Y, %I:%M %p")


def current_eat_timestamp() -> str:
    return datetime.now(EAT_TZ).strftime("%d %b %Y, %I:%M %p EAT")


def _pdf_safe(value: object, fallback: str = "-") -> str:
    text = "" if value is None else str(value).strip()
    if not text or text.lower() == "nan":
        return fallback
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u00b7": "|",
        "\u2022": "-",
        "\u00d7": "x",
        "\u2713": "Yes",
        "\u2726": "*",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text.encode("latin-1", "replace").decode("latin-1")


def _row_logistics_summary(row: pd.Series | Mapping[str, object]) -> str:
    parts: list[str] = []
    if str(row.get("Transport from Makerere", "")).strip() == "Yes":
        parts.append("Makerere Bus")
    if str(row.get("Project Showcase", "")).strip() == "Yes":
        project_name = str(row.get("Project Name", "")).strip()
        parts.append(f"Project: {project_name}" if project_name else "Project Showcase")
    if str(row.get("Volunteer Interest", "")).strip() == "Yes":
        roles = str(row.get("Volunteer Roles", "")).strip()
        parts.append(f"Volunteer ({roles})" if roles else "Volunteer")
    return " | ".join(parts) if parts else "Standard attendee"


def _row_payment_summary(row: pd.Series) -> str:
    status = str(row.get("Payment Status", "")).strip() or "Not Paid"
    ref = str(row.get("Payment Reference", "")).strip()
    amount = str(row.get("Payment Amount", "")).strip()
    method = str(row.get("Payment Method", "")).strip()
    lines = [status]
    if amount:
        try:
            amount_display = f"UGX {int(float(amount)):,}"
        except ValueError:
            amount_display = f"UGX {amount}"
        lines.append(f"{amount_display}" + (f" ({method})" if method else ""))
    if ref:
        lines.append(f"Ref: {ref}")
    return "\n".join(lines)


def _format_ug_phone_pdf(raw: str) -> str:
    digits = raw.strip()
    if len(digits) == 10 and digits.startswith("0"):
        return f"+256 {digits[1:4]} {digits[4:7]} {digits[7:]}"
    return digits


def is_pdf_available() -> bool:
    return _FPDF_IMPORT_ERROR is None and FPDF is not None


def is_qr_available() -> bool:
    return _QRCODE_IMPORT_ERROR is None and qrcode is not None


def build_receipt_qr_payload(record: Mapping[str, object]) -> str:
    """Build compact offline check-in payload encoded into the receipt QR code."""
    reg_id = str(record.get("Registration ID", "")).strip() or "-"
    full_name = str(record.get("Full Name", "")).strip() or "-"
    phone_number = str(record.get("Phone Number", "")).strip() or "-"
    school = str(record.get("School", "")).strip()
    student_class = str(record.get("Class", "")).strip()
    school_line = f"{school} ({student_class})" if school and student_class else (school or student_class or "-")
    venue = str(record.get("Camp Venue", "")).strip() or "-"
    dates = str(record.get("Camp Dates", "")).strip() or "-"
    status = str(record.get("Payment Status", "Confirmed")).strip() or "Confirmed"
    ref = str(record.get("Payment Reference", "")).strip() or "-"
    return "\n".join(
        [
            "STEM ACADEMY BOOTCAMP 2027",
            f"ID: {reg_id}",
            f"Name: {full_name}",
            f"Phone: {phone_number}",
            f"School: {school_line}",
            f"Venue: {venue}",
            f"Dates: {dates}",
            f"Status: {status}",
            f"Ref: {ref}",
        ]
    )


def _build_qr_png_bytes(payload: str) -> bytes | None:
    if _QRCODE_IMPORT_ERROR is not None or qrcode is None:
        return None
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0b152b", back_color="white")
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()


def build_registrations_pdf(
    df: pd.DataFrame,
    report_title: str,
    subtitle_context: str = "",
    venue_dates: str = "",
) -> bytes:
    """Generate a formatted landscape A4 PDF roster from a registrations DataFrame."""
    if _FPDF_IMPORT_ERROR is not None or FPDF is None:
        raise PdfGenerationError(
            "PDF generation requires fpdf2. Ensure requirements.txt includes fpdf2 and reboot the app on Streamlit Cloud."
        )

    class CampReportPDF(FPDF):
        def header(self) -> None:
            self.set_fill_color(11, 21, 43)
            self.rect(0, 0, 297, 25, style="F")
            self.set_fill_color(255, 201, 40)
            self.rect(0, 25, 297, 1.4, style="F")

            self.set_xy(12, 4.5)
            self.set_font("Helvetica", "B", 8)
            self.set_text_color(255, 201, 40)
            self.cell(0, 4, _pdf_safe(EVENT_NAME), new_x="LMARGIN", new_y="NEXT")

            self.set_x(12)
            self.set_font("Helvetica", "B", 14)
            self.set_text_color(255, 255, 255)
            self.cell(0, 7, _pdf_safe(report_title), new_x="LMARGIN", new_y="NEXT")

            meta_parts = [f"Generated: {current_eat_timestamp()}"]
            if venue_dates:
                meta_parts.append(f"Camp Dates: {venue_dates}")
            if subtitle_context:
                meta_parts.append(subtitle_context)
            self.set_x(12)
            self.set_font("Helvetica", "", 8)
            self.set_text_color(203, 213, 225)
            self.cell(0, 4.5, _pdf_safe("  |  ".join(meta_parts)))
            self.set_y(30)

        def footer(self) -> None:
            self.set_y(-11)
            self.set_draw_color(226, 232, 240)
            self.line(12, self.get_y() - 1.5, 285, self.get_y() - 1.5)
            self.set_font("Helvetica", "", 8)
            self.set_text_color(100, 116, 139)
            left_note = (
                f"STEM Academy Bootcamp 2027 | Airtel Pay Code {PAYMENT_CODE} "
                f"({PAYMENT_NETWORK} Only - {PAYMENT_RECIPIENT}) | "
                f"{_format_ug_phone_pdf(CONTACT_NUMBER)} / {_format_ug_phone_pdf(SECONDARY_CONTACT_NUMBER)}"
            )
            self.cell(220, 5, _pdf_safe(left_note))
            self.cell(0, 5, f"Page {self.page_no()} of {{nb}}", align="R")

    pdf = CampReportPDF(orientation="L", unit="mm", format="A4")
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_margins(12, 30, 12)
    pdf.add_page()

    total_count = len(df)
    confirmed_count = int(df["Payment Status"].eq("Confirmed").sum()) if not df.empty else 0
    pending_count = int(df["Payment Status"].eq("Pending Verification").sum()) if not df.empty else 0
    other_count = max(total_count - confirmed_count - pending_count, 0)

    # Summary band
    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(226, 232, 240)
    pdf.rect(12, pdf.get_y(), 273, 12, style="FD")
    summary_y = pdf.get_y() + 3
    summary_items = [
        ("Total Listed", str(total_count)),
        ("Confirmed Payments", str(confirmed_count)),
        ("Pending Verification", str(pending_count)),
        ("Not Paid / Other", str(other_count)),
        ("Standard Fee", f"UGX {REGISTRATION_FEE_UGX:,}"),
    ]
    col_span = 273 / len(summary_items)
    for idx, (label, val) in enumerate(summary_items):
        x = 15 + idx * col_span
        pdf.set_xy(x, summary_y - 0.5)
        pdf.set_font("Helvetica", "B", 7.5)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(col_span - 4, 3.5, _pdf_safe(label.upper()))
        pdf.set_xy(x, summary_y + 3.2)
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(11, 21, 43)
        pdf.cell(col_span - 4, 4.5, _pdf_safe(val))

    pdf.set_y(summary_y + 12)

    if df.empty:
        pdf.set_font("Helvetica", "I", 10)
        pdf.set_text_color(71, 85, 105)
        pdf.cell(0, 12, _pdf_safe("No registration records match this report filter."), align="C")
        return bytes(pdf.output())

    columns: list[tuple[str, float]] = [
        ("#", 9.0),
        ("Registered (EAT)", 34.0),
        ("Student & Contact", 58.0),
        ("School & Class", 46.0),
        ("Venue & Dates", 46.0),
        ("Logistics", 36.0),
        ("Payment Status", 44.0),
    ]

    def draw_table_header() -> None:
        pdf.set_fill_color(19, 35, 71)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 8)
        for header_text, width in columns:
            pdf.cell(width, 8, _pdf_safe(header_text), border=0, fill=True, align="L")
        pdf.ln(8)

    def count_lines(text: str, width: float) -> int:
        usable_w = max(width - 3.2, 6.0)
        lines = 0
        for paragraph in text.split("\n"):
            if not paragraph:
                lines += 1
                continue
            words = paragraph.split(" ")
            current = ""
            para_lines = 1
            for word in words:
                if pdf.get_string_width(word) > usable_w:
                    if current:
                        para_lines += 1
                        current = ""
                    chunk = ""
                    for ch in word:
                        if pdf.get_string_width(chunk + ch) <= usable_w:
                            chunk += ch
                        else:
                            if chunk:
                                para_lines += 1
                            chunk = ch
                    current = chunk
                else:
                    candidate = f"{current} {word}".strip()
                    if pdf.get_string_width(candidate) <= usable_w:
                        current = candidate
                    else:
                        if current:
                            para_lines += 1
                        current = word
            lines += max(para_lines, 1)
        return max(lines, 1)

    draw_table_header()
    line_height = 4.2

    for row_idx, (_, row) in enumerate(df.iterrows(), start=1):
        reg_time = format_eat_timestamp(row.get("Timestamp", ""))
        reg_id = str(row.get("Registration ID", "")).strip()
        full_name = str(row.get("Full Name", "")).strip()
        phone = str(row.get("Phone Number", "")).strip()
        email = str(row.get("Email", "")).strip()
        school = str(row.get("School", "")).strip()
        student_class = str(row.get("Class", "")).strip()
        venue = str(row.get("Camp Venue", "")).strip()
        dates = str(row.get("Camp Dates", "")).strip()

        contact_lines = [full_name]
        if phone:
            contact_lines.append(phone)
        contact_lines.extend([email, f"ID: {reg_id}"])

        cells = [
            str(row_idx),
            _pdf_safe(reg_time),
            _pdf_safe("\n".join(contact_lines)),
            _pdf_safe(f"{school}\nClass: {student_class}" if student_class else school),
            _pdf_safe(f"{venue}\n{dates}" if dates else venue),
            _pdf_safe(_row_logistics_summary(row)),
            _pdf_safe(_row_payment_summary(row)),
        ]

        pdf.set_font("Helvetica", "B", 7.8)
        max_lines = max(
            count_lines(cell_text, width)
            for cell_text, (_, width) in zip(cells, columns)
        )
        row_height = max(max_lines * line_height + 3.4, 10.5)

        if pdf.get_y() + row_height > pdf.page_break_trigger:
            pdf.add_page()
            draw_table_header()

        start_x = 12.0
        start_y = pdf.get_y()
        fill_rgb = (255, 255, 255) if row_idx % 2 == 1 else (248, 250, 252)
        pdf.set_fill_color(*fill_rgb)
        pdf.set_draw_color(226, 232, 240)
        pdf.rect(start_x, start_y, 273.0, row_height, style="FD")

        cur_x = start_x
        for col_idx, (cell_text, (_, width)) in enumerate(zip(cells, columns)):
            if col_idx > 0:
                pdf.line(cur_x, start_y, cur_x, start_y + row_height)
            pdf.set_xy(cur_x + 1.5, start_y + 1.6)
            if col_idx == 2:
                pdf.set_font("Helvetica", "B", 7.8)
                pdf.set_text_color(11, 21, 43)
            elif col_idx == 6:
                status_val = str(row.get("Payment Status", "")).strip()
                if status_val == "Confirmed":
                    pdf.set_text_color(21, 128, 61)
                elif status_val == "Pending Verification":
                    pdf.set_text_color(180, 83, 9)
                elif status_val == "Rejected":
                    pdf.set_text_color(185, 28, 28)
                else:
                    pdf.set_text_color(71, 85, 105)
                pdf.set_font("Helvetica", "B", 7.8)
            else:
                pdf.set_font("Helvetica", "", 7.8)
                pdf.set_text_color(30, 41, 59)
            pdf.multi_cell(width - 3.0, line_height, cell_text, border=0, align="L")
            cur_x += width

        pdf.set_xy(start_x, start_y + row_height)

    # Tagline note at bottom of table when space remains on current page
    if pdf.get_y() + 10 <= pdf.page_break_trigger:
        pdf.ln(3)
        pdf.set_font("Helvetica", "I", 8)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(0, 5, _pdf_safe(f"STEM Academy Bootcamp 2027 - {EVENT_TAGLINE}"))

    return bytes(pdf.output())


def build_participant_receipt_pdf(record: dict[str, str]) -> bytes:
    """Generate an A4 portrait Official Payment & Registration Receipt PDF for a student."""
    if _FPDF_IMPORT_ERROR is not None or FPDF is None:
        raise PdfGenerationError(
            "PDF receipt generation requires fpdf2. Ensure requirements.txt includes fpdf2 and reboot the app on Streamlit Cloud."
        )

    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.set_margins(16, 18, 16)
    pdf.add_page()

    # Navy & gold header banner
    pdf.set_fill_color(11, 21, 43)
    pdf.rect(0, 0, 210, 36, style="F")
    pdf.set_fill_color(255, 201, 40)
    pdf.rect(0, 36, 210, 2, style="F")

    pdf.set_xy(16, 8)
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_text_color(255, 201, 40)
    pdf.cell(0, 5, _pdf_safe(EVENT_NAME), new_x="LMARGIN", new_y="NEXT")

    pdf.set_x(16)
    pdf.set_font("Helvetica", "B", 17)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 9, _pdf_safe("Official Registration & Payment Receipt"), new_x="LMARGIN", new_y="NEXT")

    pdf.set_x(16)
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(203, 213, 225)
    pdf.cell(0, 5, _pdf_safe(f"Issued: {current_eat_timestamp()}  |  {EVENT_TAGLINE}"))

    # Confirmation status banner
    reg_id = str(record.get("Registration ID", "")).strip() or "-"
    verified_at = format_eat_timestamp(record.get("Verification Timestamp", ""))
    if verified_at == "—":
        verified_at = current_eat_timestamp()

    pdf.set_y(43)
    pdf.set_fill_color(220, 252, 231)
    pdf.set_draw_color(134, 239, 172)
    pdf.rect(16, 43, 178, 16, style="FD")

    pdf.set_xy(21, 46)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(22, 101, 52)
    pdf.cell(95, 5.5, _pdf_safe("PAYMENT CONFIRMED"))

    pdf.set_xy(116, 46)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(11, 21, 43)
    pdf.cell(73, 5.5, _pdf_safe(f"ID: {reg_id}"), align="R")

    pdf.set_xy(21, 52)
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(22, 101, 52)
    pdf.cell(168, 4.5, _pdf_safe(f"Verified on {verified_at} (East Africa Time)"))

    def draw_section(title: str, rows: list[tuple[str, str]], start_y: float) -> float:
        pdf.set_xy(16, start_y)
        pdf.set_font("Helvetica", "B", 10.5)
        pdf.set_text_color(11, 21, 43)
        pdf.cell(0, 6.5, _pdf_safe(title), new_x="LMARGIN", new_y="NEXT")

        y = pdf.get_y() + 1.0
        for idx, (label, value) in enumerate(rows):
            fill_rgb = (248, 250, 252) if idx % 2 == 0 else (255, 255, 255)
            pdf.set_fill_color(*fill_rgb)
            pdf.set_draw_color(226, 232, 240)

            safe_val = _pdf_safe(value, "-")
            pdf.set_font("Helvetica", "B", 9.0)
            approx_lines = max(1, (len(safe_val) // 58) + 1)
            row_h = max(8.4, approx_lines * 4.6 + 3.2)

            pdf.rect(16, y, 178, row_h, style="FD")
            pdf.set_xy(20, y + 1.8)
            pdf.set_font("Helvetica", "B", 8.8)
            pdf.set_text_color(71, 85, 105)
            pdf.cell(52, 4.8, _pdf_safe(label))

            pdf.set_xy(74, y + 1.8)
            pdf.set_font("Helvetica", "", 9.0)
            pdf.set_text_color(15, 23, 42)
            pdf.multi_cell(116, 4.8, safe_val, border=0, align="L")
            y += row_h
        return y

    school = str(record.get("School", "")).strip()
    student_class = str(record.get("Class", "")).strip()
    school_display = f"{school} ({student_class})" if school and student_class else (school or student_class or "-")
    venue = str(record.get("Camp Venue", "")).strip() or "-"
    dates = str(record.get("Camp Dates", "")).strip() or "-"

    participant_rows = [
        ("Registration ID", reg_id),
        ("Full Name", str(record.get("Full Name", ""))),
        ("Phone Number", str(record.get("Phone Number", ""))),
        ("Registered Email", str(record.get("Email", ""))),
        ("School & Class", school_display),
        ("Camp Venue", venue),
        ("Camp Dates", dates),
        ("Registration Time", format_eat_timestamp(record.get("Timestamp", ""))),
        ("Makerere Transport", str(record.get("Transport from Makerere", "No")) or "No"),
        ("Logistics & Notes", _row_logistics_summary(record)),
    ]
    next_y = draw_section("Participant & Camp Details", participant_rows, 64.0)

    amount_raw = str(record.get("Payment Amount", "")).strip()
    try:
        amount_fmt = f"UGX {int(float(amount_raw)):,}" if amount_raw else f"UGX {REGISTRATION_FEE_UGX:,}"
    except ValueError:
        amount_fmt = f"UGX {amount_raw}"

    payment_rows = [
        ("Payment Status", str(record.get("Payment Status", "Confirmed")) or "Confirmed"),
        ("Amount Paid", amount_fmt),
        ("Payment Method", str(record.get("Payment Method", "")) or f"{PAYMENT_NETWORK} ({PAYMENT_USSD})"),
        ("Transaction Reference", str(record.get("Payment Reference", ""))),
        ("Official Pay Code", f"{PAYMENT_CODE} ({PAYMENT_NETWORK} Only - {PAYMENT_RECIPIENT})"),
        ("Verification Notes", str(record.get("Verification Notes", "")) or "Verified by STEM Academy Admin"),
    ]
    end_y = draw_section("Payment Details", payment_rows, next_y + 5.5)

    # Check-in instructions, contacts & QR verification strip
    qr_png = _build_qr_png_bytes(build_receipt_qr_payload(record))
    strip_height = 36.0
    box_y = max(end_y + 6.0, 236.0)
    if box_y + strip_height > 282.0:
        pdf.add_page()
        box_y = 20.0

    pdf.set_fill_color(255, 247, 237)
    pdf.set_draw_color(254, 215, 170)
    pdf.rect(16, box_y, 178, strip_height, style="FD")

    text_width = 132.0 if qr_png else 168.0
    pdf.set_xy(21, box_y + 3.2)
    pdf.set_font("Helvetica", "B", 9.0)
    pdf.set_text_color(124, 45, 18)
    pdf.cell(text_width, 5.0, _pdf_safe("Check-in & Support Information"), new_x="LMARGIN", new_y="NEXT")

    pdf.set_x(21)
    pdf.set_font("Helvetica", "", 8.2)
    pdf.multi_cell(
        text_width,
        4.3,
        _pdf_safe(
            f"Present Registration ID ({reg_id}) or scan this QR code for offline check-in at {venue}. "
            f"Official Airtel Pay ({PAYMENT_USSD}): Merchant ID {PAYMENT_CODE} ({PAYMENT_NETWORK} Only). "
            f"WhatsApp Guidance ({GUIDANCE_CONTACT_NAME}): {_format_ug_phone_pdf(GUIDANCE_WHATSAPP_NUMBER)}. "
            f"Organizers: {_format_ug_phone_pdf(CONTACT_NUMBER)} / {_format_ug_phone_pdf(SECONDARY_CONTACT_NUMBER)}."
        ),
    )

    if qr_png:
        card_x = 160.0
        card_y = box_y + 2.0
        pdf.set_fill_color(255, 255, 255)
        pdf.set_draw_color(203, 213, 225)
        pdf.rect(card_x, card_y, 30.0, 32.0, style="FD")
        pdf.image(BytesIO(qr_png), x=card_x + 2.0, y=card_y + 1.5, w=26.0, h=26.0)
        pdf.set_xy(card_x, card_y + 27.6)
        pdf.set_font("Helvetica", "B", 6.8)
        pdf.set_text_color(11, 21, 43)
        pdf.cell(30.0, 3.6, _pdf_safe("SCAN AT CHECK-IN"), align="C")

    return bytes(pdf.output())
