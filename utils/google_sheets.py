"""Google Sheets access for the CAMP project; never references CODE-BUDDY sheets."""

import threading
import time
import uuid
from datetime import datetime, timezone

import pandas as pd
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

try:
    import gspread
    from google.oauth2.service_account import Credentials

    _GSPREAD_IMPORT_ERROR: Exception | None = None
except ModuleNotFoundError as exc:
    gspread = None  # type: ignore[assignment]
    Credentials = None  # type: ignore[assignment]
    _GSPREAD_IMPORT_ERROR = exc

from utils.constants import LEGACY_SHEET_HEADERS, SHEET_HEADERS, WORKSHEET_NAME

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]
MAX_RETRIES = 3
_REGISTRATION_LOCK = threading.Lock()


class GoogleSheetsError(Exception):
    """Raised when the separate CAMP spreadsheet cannot be accessed safely."""


class DuplicateRegistrationError(GoogleSheetsError):
    """Raised when a registration already exists for the submitted email address."""

    def __init__(self, message: str, existing_id: str = "") -> None:
        super().__init__(message)
        self.existing_id = existing_id


def _ensure_gspread() -> None:
    if _GSPREAD_IMPORT_ERROR is not None or gspread is None or Credentials is None:
        raise GoogleSheetsError(
            "Missing Google Sheets dependencies (gspread / google-auth). "
            "Ensure requirements.txt is at the root of your GitHub repo and click 'Manage app -> Reboot app' on Streamlit Cloud."
        )


def _call_with_retry(func, *args, **kwargs):
    _ensure_gspread()
    for attempt in range(MAX_RETRIES):
        try:
            return func(*args, **kwargs)
        except gspread.exceptions.APIError as exc:
            response = getattr(exc, "response", None)
            status = getattr(response, "status_code", None)
            if status == 429 or (status is not None and 500 <= status < 600):
                if attempt < MAX_RETRIES - 1:
                    time.sleep(attempt + 1)
                    continue
            raise


def _credentials():
    _ensure_gspread()
    try:
        service_account = st.secrets.get("gcp_service_account")
    except StreamlitSecretNotFoundError as exc:
        raise GoogleSheetsError("CAMP Google service-account credentials are not configured.") from exc
    if not service_account:
        raise GoogleSheetsError("CAMP Google service-account credentials are not configured.")
    try:
        return Credentials.from_service_account_info(dict(service_account), scopes=SCOPES)
    except (TypeError, ValueError, KeyError) as exc:
        raise GoogleSheetsError("CAMP Google service-account configuration is invalid.") from exc


@st.cache_resource(show_spinner=False)
def _client():
    _ensure_gspread()
    try:
        return gspread.authorize(_credentials())
    except GoogleSheetsError:
        raise
    except Exception as exc:
        raise GoogleSheetsError("Could not authorize the CAMP Google Sheets client.") from exc


def _spreadsheet():
    _ensure_gspread()
    try:
        config = st.secrets.get("spreadsheet", {})
    except StreamlitSecretNotFoundError as exc:
        raise GoogleSheetsError("CAMP's separate spreadsheet is not configured in Streamlit secrets.") from exc
    sheet_id = config.get("sheet_id")
    if not sheet_id:
        raise GoogleSheetsError("Set CAMP's separate spreadsheet.sheet_id in Streamlit secrets.")
    try:
        return _call_with_retry(_client().open_by_key, sheet_id)
    except gspread.exceptions.SpreadsheetNotFound as exc:
        raise GoogleSheetsError("CAMP's configured spreadsheet was not found or is not shared with the service account.") from exc
    except GoogleSheetsError:
        raise
    except Exception as exc:
        raise GoogleSheetsError("Could not open CAMP's Google spreadsheet.") from exc


def _worksheet_with_rows():
    spreadsheet = _spreadsheet()
    try:
        worksheet = _call_with_retry(spreadsheet.worksheet, WORKSHEET_NAME)
    except gspread.exceptions.WorksheetNotFound:
        try:
            worksheet = _call_with_retry(
                spreadsheet.add_worksheet,
                title=WORKSHEET_NAME,
                rows=1000,
                cols=len(SHEET_HEADERS),
            )
        except Exception as exc:
            raise GoogleSheetsError("Could not create CAMP's registrations worksheet.") from exc
    try:
        rows = _call_with_retry(worksheet.get_all_values)
        if not rows or not rows[0] or not any(str(cell).strip() for cell in rows[0]):
            end_cell = gspread.utils.rowcol_to_a1(1, len(SHEET_HEADERS))
            _call_with_retry(
                worksheet.update,
                [SHEET_HEADERS],
                range_name=f"A1:{end_cell}",
                value_input_option="RAW",
            )
            rows = [SHEET_HEADERS]
        elif rows[0] == LEGACY_SHEET_HEADERS:
            if worksheet.col_count < len(SHEET_HEADERS):
                _call_with_retry(worksheet.resize, cols=len(SHEET_HEADERS))
            end_cell = gspread.utils.rowcol_to_a1(1, len(SHEET_HEADERS))
            _call_with_retry(
                worksheet.update,
                [SHEET_HEADERS],
                range_name=f"A1:{end_cell}",
                value_input_option="RAW",
            )
            rows[0] = SHEET_HEADERS
        elif rows[0] != SHEET_HEADERS:
            raise GoogleSheetsError(
                "The CAMP registrations worksheet has unexpected headers. "
                "Check the dedicated CAMP spreadsheet before changing its schema."
            )
    except GoogleSheetsError:
        raise
    except Exception as exc:
        raise GoogleSheetsError("Could not initialize CAMP's registrations worksheet.") from exc
    return worksheet, rows


def _worksheet():
    worksheet, _ = _worksheet_with_rows()
    return worksheet


def get_all_registrations() -> pd.DataFrame:
    _, values = _worksheet_with_rows()
    records = []
    for row in values[1:]:
        if any(str(value).strip() for value in row):
            records.append((row + [""] * len(SHEET_HEADERS))[: len(SHEET_HEADERS)])
    return pd.DataFrame(records, columns=SHEET_HEADERS)


def _normalize_email(email: str) -> str:
    return email.strip().casefold()


def _matching_email_rows(values: list[list[str]], candidate_email: str) -> list[tuple[int, list[str]]]:
    email_index = SHEET_HEADERS.index("Email")
    return [
        (row_number, row)
        for row_number, row in enumerate(values[1:], start=2)
        if len(row) > email_index and _normalize_email(row[email_index]) == candidate_email
    ]


def is_duplicate_email(email: str) -> bool:
    candidate = _normalize_email(email)
    if not candidate:
        return False
    _, values = _worksheet_with_rows()
    return bool(_matching_email_rows(values, candidate))


def get_registration_for_payment(
    email: str, registration_id: str | None = None
) -> dict[str, str] | None:
    """Return payment-resume details matching the participant's registered email."""
    candidate_email = _normalize_email(email)
    candidate_id = registration_id.strip().upper() if registration_id else ""
    if not candidate_email:
        return None

    _, values = _worksheet_with_rows()
    email_index = SHEET_HEADERS.index("Email")
    id_index = SHEET_HEADERS.index("Registration ID")
    matches = [
        row
        for row in values[1:]
        if len(row) > max(email_index, id_index)
        and _normalize_email(row[email_index]) == candidate_email
        and (not candidate_id or row[id_index].strip().upper() == candidate_id)
    ]
    if not matches:
        return None
    if len(matches) != 1:
        raise GoogleSheetsError("The registration email matched more than one record.")

    row = (matches[0] + [""] * len(SHEET_HEADERS))[: len(SHEET_HEADERS)]
    return {header: row[idx] for idx, header in enumerate(SHEET_HEADERS)}


def _raise_duplicate(existing_row: list[str]) -> None:
    id_index = SHEET_HEADERS.index("Registration ID")
    existing_id = existing_row[id_index].strip() if len(existing_row) > id_index else ""
    raise DuplicateRegistrationError(
        "A registration already exists for this email. Switch to "
        "**Check Status / Submit Payment** above and enter your registered email.",
        existing_id=existing_id,
    )


def add_registration(data: dict[str, str]) -> str:
    """Atomically verify email uniqueness and append a single registration row."""
    candidate_email = _normalize_email(data.get("Email", ""))
    id_index = SHEET_HEADERS.index("Registration ID")
    with _REGISTRATION_LOCK:
        worksheet, values = _worksheet_with_rows()
        if candidate_email:
            existing = _matching_email_rows(values, candidate_email)
            if existing:
                _raise_duplicate(existing[0][1])

        registration_id = f"STEM27-{uuid.uuid4().hex[:10].upper()}"
        record = {
            **data,
            "Timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "Registration ID": registration_id,
        }
        row = [record.get(header, "") for header in SHEET_HEADERS]

        # Avoid blind retries on append_row: re-check the sheet first if a transient error occurs.
        appended = False
        for attempt in range(MAX_RETRIES):
            try:
                worksheet.append_row(row, value_input_option="RAW")
                appended = True
                break
            except gspread.exceptions.APIError as exc:
                response = getattr(exc, "response", None)
                status = getattr(response, "status_code", None)
                is_transient = status == 429 or (status is not None and 500 <= status < 600)
                if not is_transient or attempt >= MAX_RETRIES - 1:
                    raise GoogleSheetsError("Could not save the CAMP registration.") from exc
                time.sleep(attempt + 1)
                if candidate_email:
                    check_values = _call_with_retry(worksheet.get_all_values)
                    matches = _matching_email_rows(check_values, candidate_email)
                    if matches:
                        if any(
                            len(r) > id_index and r[id_index].strip() == registration_id
                            for _, r in matches
                        ):
                            appended = True
                            break
                        _raise_duplicate(matches[0][1])
            except Exception as exc:
                raise GoogleSheetsError("Could not save the CAMP registration.") from exc

        if not appended:
            raise GoogleSheetsError("Could not save the CAMP registration.")

        # Post-append verification protects against multi-process race conditions.
        if candidate_email:
            try:
                after_values = _call_with_retry(worksheet.get_all_values)
                matches = _matching_email_rows(after_values, candidate_email)
                if len(matches) > 1:
                    earliest_row_num, earliest_row = matches[0]
                    earliest_id = (
                        earliest_row[id_index].strip() if len(earliest_row) > id_index else ""
                    )
                    if earliest_id != registration_id:
                        for row_num, match_row in reversed(matches[1:]):
                            row_id = match_row[id_index].strip() if len(match_row) > id_index else ""
                            if row_id == registration_id and row_num > earliest_row_num:
                                _call_with_retry(worksheet.delete_rows, row_num)
                                break
                        _raise_duplicate(earliest_row)
            except DuplicateRegistrationError:
                raise
            except Exception:
                # Keep the already-saved registration if the optional post-check read fails.
                pass

        return registration_id


def delete_registration(registration_id: str) -> dict[str, str]:
    """Delete a single registration row matching the exact unique Registration ID."""
    target_id = str(registration_id or "").strip()
    if not target_id:
        raise GoogleSheetsError("A valid Registration ID is required to delete a record.")
    id_index = SHEET_HEADERS.index("Registration ID")
    with _REGISTRATION_LOCK:
        worksheet, values = _worksheet_with_rows()
        matches = [
            (row_number, row)
            for row_number, row in enumerate(values[1:], start=2)
            if len(row) > id_index and row[id_index].strip() == target_id
        ]
        if len(matches) != 1:
            raise GoogleSheetsError("The registration could not be found uniquely.")
        row_number, existing = matches[0]
        padded = (existing + [""] * len(SHEET_HEADERS))[: len(SHEET_HEADERS)]
        record = {header: padded[idx] for idx, header in enumerate(SHEET_HEADERS)}
        try:
            # Do NOT blindly retry delete_rows(row_number), to avoid removing an adjacent row.
            worksheet.delete_rows(row_number)
        except gspread.exceptions.APIError as exc:
            try:
                _, check_values = _worksheet_with_rows()
                still_exists = any(
                    len(row) > id_index and row[id_index].strip() == target_id
                    for row in check_values[1:]
                )
            except Exception:
                still_exists = True
            if still_exists:
                raise GoogleSheetsError("Could not delete this registration. Please try again.") from exc
        except Exception as exc:
            raise GoogleSheetsError("Could not delete this registration.") from exc
        return record


def _find_registration_row(worksheet, registration_id: str) -> tuple[int, list[str]]:
    try:
        values = _call_with_retry(worksheet.get_all_values)
    except Exception as exc:
        raise GoogleSheetsError("Could not read records to update the payment.") from exc
    registration_column = SHEET_HEADERS.index("Registration ID")
    matches = [
        (row_number, row)
        for row_number, row in enumerate(values[1:], start=2)
        if len(row) > registration_column and row[registration_column] == registration_id
    ]
    if len(matches) != 1:
        raise GoogleSheetsError("The registration could not be found uniquely.")
    return matches[0]


def update_payment(registration_id: str, payment: dict[str, object]) -> None:
    worksheet = _worksheet()
    try:
        values = _call_with_retry(worksheet.get_all_values)
        ref_index = SHEET_HEADERS.index("Payment Reference")
        candidate = str(payment["reference"]).strip().casefold()
        for row in values[1:]:
            if len(row) > ref_index and row[ref_index].strip().casefold() == candidate:
                raise GoogleSheetsError("That payment reference has already been submitted.")
        row_number, existing = _find_registration_row(worksheet, registration_id)
        existing = (existing + [""] * len(SHEET_HEADERS))[: len(SHEET_HEADERS)]
        if existing[ref_index].strip():
            raise GoogleSheetsError(
                "Payment details have already been submitted for this registration. "
                "Contact the organizers if they need correction."
            )
        existing[SHEET_HEADERS.index("Payment Amount")] = str(payment["amount"])
        existing[ref_index] = str(payment["reference"]).strip()
        existing[SHEET_HEADERS.index("Payment Method")] = str(payment.get("method", "")).strip()
        existing[SHEET_HEADERS.index("Payment Status")] = "Pending Verification"
        start = gspread.utils.rowcol_to_a1(row_number, 1)
        end = gspread.utils.rowcol_to_a1(row_number, len(SHEET_HEADERS))
        _call_with_retry(
            worksheet.update,
            [existing],
            range_name=f"{start}:{end}",
            value_input_option="RAW",
        )
    except GoogleSheetsError:
        raise
    except Exception as exc:
        raise GoogleSheetsError("Could not save payment details for this CAMP registration.") from exc


def update_payment_status(
    registration_id: str,
    status: str,
    verifier: str,
    notes: str,
) -> dict[str, str]:
    if status not in {"Confirmed", "Rejected"}:
        raise GoogleSheetsError("Payment status must be Confirmed or Rejected.")
    if not verifier.strip():
        raise GoogleSheetsError("Administrator name is required for payment verification.")
    worksheet = _worksheet()
    try:
        row_number, existing = _find_registration_row(worksheet, registration_id)
        existing = (existing + [""] * len(SHEET_HEADERS))[: len(SHEET_HEADERS)]
        payment_reference = existing[SHEET_HEADERS.index("Payment Reference")].strip()
        payment_amount = existing[SHEET_HEADERS.index("Payment Amount")].strip()
        if not payment_reference or not payment_amount:
            raise GoogleSheetsError("Payment details must be submitted before verification.")
        existing[SHEET_HEADERS.index("Payment Status")] = status
        existing[SHEET_HEADERS.index("Verified By")] = verifier.strip()
        existing[SHEET_HEADERS.index("Verification Timestamp")] = datetime.now(
            timezone.utc
        ).isoformat(timespec="seconds")
        existing[SHEET_HEADERS.index("Verification Notes")] = notes.strip()
        start = gspread.utils.rowcol_to_a1(row_number, 1)
        end = gspread.utils.rowcol_to_a1(row_number, len(SHEET_HEADERS))
        _call_with_retry(
            worksheet.update,
            [existing],
            range_name=f"{start}:{end}",
            value_input_option="RAW",
        )
        return {header: existing[idx] for idx, header in enumerate(SHEET_HEADERS)}
    except GoogleSheetsError:
        raise
    except Exception as exc:
        raise GoogleSheetsError("Could not update the CAMP payment verification record.") from exc
