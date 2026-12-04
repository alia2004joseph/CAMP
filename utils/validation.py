"""Normalization and validation helpers for registration and payment details."""

import re
from collections.abc import Mapping

from utils.constants import PAYMENT_TRANSACTION_ID_LENGTH

EMAIL_PATTERN = re.compile(
    r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$"
)
TRANSACTION_ID_PATTERN = re.compile(rf"^\d{{{PAYMENT_TRANSACTION_ID_LENGTH}}}$")


def normalize_uppercase_text(value: object) -> str:
    """Collapse extra whitespace and convert text entries to uniform UPPERCASE."""
    return " ".join(str(value or "").split()).upper()


def normalize_email(value: object) -> str:
    """Trim whitespace and normalize email addresses to lowercase."""
    return str(value or "").strip().lower()


def normalize_transaction_id(value: object) -> str:
    """Strip spaces/hyphens from a Mobile Money transaction reference."""
    return re.sub(r"[\s-]+", "", str(value or "").strip()).upper()


def is_valid_email(email: str) -> bool:
    return bool(email and EMAIL_PATTERN.fullmatch(email.strip()))


def validate_registration(data: Mapping[str, object]) -> list[str]:
    errors: list[str] = []
    for field, label in (
        ("Full Name", "Full name"),
        ("School", "School"),
        ("Class", "Class"),
        ("Camp Venue", "Camp venue"),
        ("Camp Dates", "Camp dates"),
    ):
        if not str(data.get(field, "")).strip():
            errors.append(f"{label} is required.")

    email = normalize_email(data.get("Email", ""))
    if not email:
        errors.append("Email address is required.")
    elif not is_valid_email(email):
        errors.append("Enter a valid email address.")

    if data.get("Volunteer Interest") == "Yes" and not str(data.get("Volunteer Roles", "")).strip():
        errors.append("Choose at least one preferred volunteer role.")
    if data.get("Project Showcase") == "Yes":
        try:
            if int(str(data.get("Project Team Size", ""))) < 1:
                errors.append("Project team size must be at least one.")
        except (TypeError, ValueError):
            errors.append("Project team size is required when bringing a project.")
    return errors


def validate_payment(data: Mapping[str, object]) -> list[str]:
    errors: list[str] = []
    reference = normalize_transaction_id(data.get("reference", ""))
    if not reference:
        errors.append("Payment transaction/reference ID is required.")
    elif not TRANSACTION_ID_PATTERN.fullmatch(reference):
        errors.append(
            f"Airtel Money transaction ID must be exactly {PAYMENT_TRANSACTION_ID_LENGTH} digits "
            "(check your Airtel Money confirmation SMS)."
        )
    try:
        if float(data.get("amount", 0)) <= 0:
            errors.append("Amount paid must be greater than zero.")
    except (TypeError, ValueError):
        errors.append("Enter a valid amount paid.")
    return errors
