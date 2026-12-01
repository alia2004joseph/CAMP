"""Validation helpers for registration and manually submitted payment details."""

import re
from collections.abc import Mapping

EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$")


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

    email = str(data.get("Email", "")).strip()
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
    if not str(data.get("reference", "")).strip():
        errors.append("Payment transaction/reference ID is required.")
    try:
        if float(data.get("amount", 0)) <= 0:
            errors.append("Amount paid must be greater than zero.")
    except (TypeError, ValueError):
        errors.append("Enter a valid amount paid.")
    return errors
