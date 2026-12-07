"""Gmail SMTP notification service for payment verification decisions."""

from __future__ import annotations

import re
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr
from html import escape

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

from utils.constants import (
    CONTACT_NUMBER,
    EVENT_TAGLINE,
    GUIDANCE_CONTACT_NAME,
    GUIDANCE_WHATSAPP_NUMBER,
    PAYMENT_CODE,
    PAYMENT_NETWORK,
    PAYMENT_RECIPIENT,
    PAYMENT_TRANSACTION_ID_LENGTH,
    PAYMENT_USSD,
    REGISTRATION_FEE_UGX,
    SECONDARY_CONTACT_NUMBER,
)
from utils.reports import (
    PdfGenerationError,
    build_participant_receipt_pdf,
    current_eat_timestamp,
    format_eat_timestamp,
)


class EmailConfigError(Exception):
    """Raised when Gmail SMTP settings are not configured in Streamlit secrets."""


class EmailDeliveryError(Exception):
    """Raised when sending the verification email over Gmail SMTP fails."""


def _safe_header(value: object) -> str:
    return re.sub(r"[\r\n]+", " ", str(value or "")).strip()


def _format_ug_phone(raw: str) -> str:
    digits = raw.strip()
    if len(digits) == 10 and digits.startswith("0"):
        return f"+256 {digits[1:4]} {digits[4:7]} {digits[7:]}"
    return digits


def _email_settings() -> tuple[str, str, str]:
    try:
        email_cfg = st.secrets.get("email", {})
    except StreamlitSecretNotFoundError as exc:
        raise EmailConfigError(
            "Gmail verification emails are not configured yet. Add [email] sender_email and app_password in Streamlit Secrets."
        ) from exc

    if not isinstance(email_cfg, dict) and not hasattr(email_cfg, "get"):
        raise EmailConfigError("Invalid [email] section in Streamlit Secrets.")

    sender_email = _safe_header(email_cfg.get("sender_email", ""))
    raw_password = str(email_cfg.get("app_password", "") or "")
    app_password = re.sub(r"\s+", "", raw_password)
    sender_name = _safe_header(email_cfg.get("sender_name", "")) or "STEM Academy Bootcamp 2027"

    if not sender_email or not app_password:
        raise EmailConfigError(
            "Gmail verification emails are not configured yet. Set sender_email and app_password under [email] in Streamlit Secrets."
        )
    return sender_email, app_password, sender_name


def is_email_configured() -> bool:
    try:
        _email_settings()
        return True
    except EmailConfigError:
        return False


def _build_confirmed_bodies(record: dict[str, str]) -> tuple[str, str, str]:
    reg_id = str(record.get("Registration ID", "")).strip() or "—"
    full_name = str(record.get("Full Name", "")).strip() or "Participant"
    phone_number = str(record.get("Phone Number", "")).strip()
    venue = str(record.get("Camp Venue", "")).strip() or "STEM Bootcamp 2027 Venue"
    dates = str(record.get("Camp Dates", "")).strip() or "January 2027"
    ref = str(record.get("Payment Reference", "")).strip() or "—"
    method = str(record.get("Payment Method", "")).strip() or "Mobile Money"
    amount_raw = str(record.get("Payment Amount", "")).strip()
    try:
        amount_fmt = f"UGX {int(float(amount_raw)):,}" if amount_raw else f"UGX {REGISTRATION_FEE_UGX:,}"
    except ValueError:
        amount_fmt = f"UGX {amount_raw}"

    verified_eat = format_eat_timestamp(record.get("Verification Timestamp", ""))
    if verified_eat == "—":
        verified_eat = current_eat_timestamp()
    notes = str(record.get("Verification Notes", "")).strip()

    primary_phone = _format_ug_phone(CONTACT_NUMBER)
    secondary_phone = _format_ug_phone(SECONDARY_CONTACT_NUMBER)
    guidance_phone = _format_ug_phone(GUIDANCE_WHATSAPP_NUMBER)
    subject = _safe_header(f"STEM Bootcamp 2027 · Payment Confirmed ({reg_id})")

    text_lines = [
        f"Hello {full_name},",
        "",
        "Your payment for STEM Academy – STEM Bootcamp 2027 has been CONFIRMED.",
        "Your Official Registration & Payment Receipt PDF (including your check-in QR code) is attached to this email.",
        "",
        f"Registration ID: {reg_id}",
        *( [f"Phone Number: {phone_number}"] if phone_number else [] ),
        f"Camp Venue: {venue}",
        f"Camp Dates: {dates}",
        f"Amount Paid: {amount_fmt} ({method})",
        f"Payment Reference: {ref}",
        f"Verified At: {verified_eat} (EAT)",
    ]
    if notes:
        text_lines.append(f"Admin Notes: {notes}")
    text_lines.extend(
        [
            "",
            "Please bring your Registration ID or the attached QR-coded PDF receipt for check-in on arrival day.",
            f"Need registration or status guidance? WhatsApp {GUIDANCE_CONTACT_NAME} on {guidance_phone}.",
            f"Organizer support: {primary_phone} or {secondary_phone}.",
            "",
            f"STEM Academy – {EVENT_TAGLINE}",
        ]
    )

    notes_row_html = (
        f'<tr><td style="padding:8px 0;color:#64748b;font-size:13px;">Notes</td>'
        f'<td style="padding:8px 0;color:#0f172a;font-size:14px;font-weight:600;text-align:right;">{escape(notes)}</td></tr>'
        if notes
        else ""
    )

    phone_row_html = (
        f'<tr><td style="padding:8px 0;border-top:1px solid #e2e8f0;color:#64748b;font-size:13px;">Phone Number</td>'
        f'<td style="padding:8px 0;border-top:1px solid #e2e8f0;color:#0f172a;font-size:14px;font-weight:600;text-align:right;font-family:monospace;">{escape(phone_number)}</td></tr>'
        if phone_number
        else ""
    )

    html_body = f"""<!doctype html>
<html>
  <body style="margin:0;padding:24px 12px;background:#f8fafc;font-family:Segoe UI,Roboto,Arial,sans-serif;color:#0f172a;">
    <div style="max-width:600px;margin:0 auto;background:#ffffff;border:1px solid #e2e8f0;border-radius:16px;overflow:hidden;">
      <div style="background:#0b152b;padding:22px 24px;border-bottom:3px solid #ffc928;">
        <div style="color:#ffc928;font-size:11px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;">STEM ACADEMY · JANUARY 2027</div>
        <h1 style="margin:6px 0 0;color:#ffffff;font-size:21px;line-height:1.25;">Payment Confirmed</h1>
      </div>
      <div style="padding:22px 24px;">
        <p style="margin:0 0 12px;font-size:15px;line-height:1.6;">Hello <strong>{escape(full_name)}</strong>,</p>
        <p style="margin:0 0 16px;font-size:15px;line-height:1.6;color:#334155;">
          Thank you for registering for <strong>STEM Bootcamp 2027</strong>. Your payment has been verified and your spot is confirmed. Your official PDF receipt with an offline check-in QR code is attached to this email.
        </p>
        <div style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:12px;padding:14px 16px;margin-bottom:18px;">
          <table style="width:100%;border-collapse:collapse;">
            <tr><td style="padding:8px 0;color:#64748b;font-size:13px;">Registration ID</td><td style="padding:8px 0;color:#0b152b;font-size:14px;font-weight:700;text-align:right;font-family:monospace;">{escape(reg_id)}</td></tr>
            {phone_row_html}
            <tr><td style="padding:8px 0;border-top:1px solid #e2e8f0;color:#64748b;font-size:13px;">Camp Venue</td><td style="padding:8px 0;border-top:1px solid #e2e8f0;color:#0f172a;font-size:14px;font-weight:600;text-align:right;">{escape(venue)}</td></tr>
            <tr><td style="padding:8px 0;border-top:1px solid #e2e8f0;color:#64748b;font-size:13px;">Camp Dates</td><td style="padding:8px 0;border-top:1px solid #e2e8f0;color:#0f172a;font-size:14px;font-weight:600;text-align:right;">{escape(dates)}</td></tr>
            <tr><td style="padding:8px 0;border-top:1px solid #e2e8f0;color:#64748b;font-size:13px;">Amount Paid</td><td style="padding:8px 0;border-top:1px solid #e2e8f0;color:#166534;font-size:14px;font-weight:700;text-align:right;">{escape(amount_fmt)} ({escape(method)})</td></tr>
            <tr><td style="padding:8px 0;border-top:1px solid #e2e8f0;color:#64748b;font-size:13px;">Reference</td><td style="padding:8px 0;border-top:1px solid #e2e8f0;color:#0f172a;font-size:14px;font-weight:600;text-align:right;font-family:monospace;">{escape(ref)}</td></tr>
            <tr><td style="padding:8px 0;border-top:1px solid #e2e8f0;color:#64748b;font-size:13px;">Verified (EAT)</td><td style="padding:8px 0;border-top:1px solid #e2e8f0;color:#0f172a;font-size:14px;font-weight:600;text-align:right;">{escape(verified_eat)}</td></tr>
            {notes_row_html}
          </table>
        </div>
        <p style="margin:0 0 10px;font-size:14px;line-height:1.6;color:#334155;">
          Please present your Registration ID (<strong>{escape(reg_id)}</strong>) or the attached QR receipt PDF on arrival day.
        </p>
        <p style="margin:0;font-size:13px;color:#64748b;line-height:1.5;">
          WhatsApp guidance: <strong>{escape(GUIDANCE_CONTACT_NAME)} ({escape(guidance_phone)})</strong> · Organizers: <strong>{escape(primary_phone)}</strong> · <strong>{escape(secondary_phone)}</strong>
        </p>
      </div>
    </div>
  </body>
</html>"""
    return subject, "\n".join(text_lines), html_body


def _build_rejected_bodies(record: dict[str, str]) -> tuple[str, str, str]:
    reg_id = str(record.get("Registration ID", "")).strip() or "—"
    full_name = str(record.get("Full Name", "")).strip() or "Participant"
    venue = str(record.get("Camp Venue", "")).strip() or "STEM Bootcamp 2027"
    ref = str(record.get("Payment Reference", "")).strip() or "—"
    notes = str(record.get("Verification Notes", "")).strip()
    primary_phone = _format_ug_phone(CONTACT_NUMBER)
    secondary_phone = _format_ug_phone(SECONDARY_CONTACT_NUMBER)
    guidance_phone = _format_ug_phone(GUIDANCE_WHATSAPP_NUMBER)
    subject = _safe_header(f"STEM Bootcamp 2027 · Payment Verification Update ({reg_id})")

    reason_text = notes or "The submitted transaction reference could not be matched to a completed payment."
    text_lines = [
        f"Hello {full_name},",
        "",
        f"We reviewed your payment submission for STEM Bootcamp 2027 ({venue}), but could not confirm it at this time.",
        "",
        f"Registration ID: {reg_id}",
        f"Submitted Reference: {ref}",
        f"Reason / Notes: {reason_text}",
        "",
        f"Please verify your {PAYMENT_TRANSACTION_ID_LENGTH}-digit Airtel Money transaction ID to Merchant ID {PAYMENT_CODE} "
        f"({PAYMENT_NETWORK} only · Dial {PAYMENT_USSD} · {PAYMENT_RECIPIENT} · UGX {REGISTRATION_FEE_UGX:,}).",
        f"For quick guidance via WhatsApp, contact {GUIDANCE_CONTACT_NAME} on {guidance_phone}, "
        f"or call {primary_phone} / {secondary_phone}.",
        "",
        f"STEM Academy – {EVENT_TAGLINE}",
    ]

    html_body = f"""<!doctype html>
<html>
  <body style="margin:0;padding:24px 12px;background:#f8fafc;font-family:Segoe UI,Roboto,Arial,sans-serif;color:#0f172a;">
    <div style="max-width:600px;margin:0 auto;background:#ffffff;border:1px solid #e2e8f0;border-radius:16px;overflow:hidden;">
      <div style="background:#0b152b;padding:22px 24px;border-bottom:3px solid #ea580c;">
        <div style="color:#ffc928;font-size:11px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;">STEM ACADEMY · PAYMENT UPDATE</div>
        <h1 style="margin:6px 0 0;color:#ffffff;font-size:21px;line-height:1.25;">Payment Could Not Be Verified</h1>
      </div>
      <div style="padding:22px 24px;">
        <p style="margin:0 0 12px;font-size:15px;line-height:1.6;">Hello <strong>{escape(full_name)}</strong>,</p>
        <p style="margin:0 0 14px;font-size:15px;line-height:1.6;color:#334155;">
          We reviewed the payment details for your registration (<strong>{escape(reg_id)}</strong> · {escape(venue)}), but could not match the submitted reference yet.
        </p>
        <div style="background:#fef2f2;border:1px solid #fecaca;border-radius:12px;padding:14px 16px;margin-bottom:16px;color:#991b1b;font-size:14px;line-height:1.55;">
          <div><strong>Submitted Reference:</strong> {escape(ref)}</div>
          <div style="margin-top:6px;"><strong>Organizer Note:</strong> {escape(reason_text)}</div>
        </div>
        <p style="margin:0 0 10px;font-size:14px;line-height:1.6;color:#334155;">
          Please verify your <strong>{PAYMENT_TRANSACTION_ID_LENGTH}-digit transaction ID</strong> for <strong>{escape(PAYMENT_NETWORK)} Only</strong>
          (Dial <strong>{escape(PAYMENT_USSD)}</strong> · Merchant ID <strong>{escape(PAYMENT_CODE)}</strong> · <strong>{escape(PAYMENT_RECIPIENT)}</strong> · UGX {REGISTRATION_FEE_UGX:,}).
        </p>
        <p style="margin:0;font-size:13px;color:#64748b;line-height:1.5;">
          WhatsApp guidance: <strong>{escape(GUIDANCE_CONTACT_NAME)} ({escape(guidance_phone)})</strong> · Organizers: <strong>{escape(primary_phone)}</strong> · <strong>{escape(secondary_phone)}</strong>
        </p>
      </div>
    </div>
  </body>
</html>"""
    return subject, "\n".join(text_lines), html_body


def send_verification_email(record: dict[str, str], decision: str) -> str:
    """Send a payment verification email via Gmail SMTP; returns the recipient email."""
    recipient = _safe_header(record.get("Email", ""))
    if not recipient or "@" not in recipient:
        raise EmailDeliveryError("Participant record does not contain a valid email address.")

    sender_email, app_password, sender_name = _email_settings()
    reg_id = _safe_header(record.get("Registration ID", "")) or "registration"

    if decision == "Confirmed":
        subject, text_body, html_body = _build_confirmed_bodies(record)
    else:
        subject, text_body, html_body = _build_rejected_bodies(record)

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = formataddr((sender_name, sender_email))
    message["To"] = recipient
    message.set_content(text_body)
    message.add_alternative(html_body, subtype="html")

    if decision == "Confirmed":
        try:
            receipt_pdf = build_participant_receipt_pdf(record)
        except PdfGenerationError:
            receipt_pdf = b""
        if receipt_pdf:
            safe_id = re.sub(r"[^A-Za-z0-9_-]+", "_", reg_id)
            message.add_attachment(
                receipt_pdf,
                maintype="application",
                subtype="pdf",
                filename=f"STEM_Bootcamp_2027_Receipt_{safe_id}.pdf",
            )

    context = ssl.create_default_context()
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context, timeout=15) as smtp:
            smtp.login(sender_email, app_password)
            smtp.send_message(message)
    except smtplib.SMTPAuthenticationError as exc:
        raise EmailDeliveryError(
            "Gmail rejected the login. Check that sender_email and a valid 16-character Google App Password are set under [email] in Streamlit Secrets."
        ) from exc
    except (smtplib.SMTPException, OSError) as exc:
        raise EmailDeliveryError(f"Could not deliver verification email via Gmail SMTP: {exc}") from exc

    return recipient
