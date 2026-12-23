"""STEM Academy Bootcamp 2027 — two-page Streamlit showcase and registration portal."""

import hmac
import re
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

from components.ui import (
    admin_kpi_strip,
    airtel_payment_guide,
    assistance_guidance_card,
    camp_activities_showcase,
    code_buddy_showcase,
    footer,
    hero,
    load_styles,
    programme_showcase,
    registration_pathways,
    registrations_table,
    section_heading,
    topbar,
    venue_report_header,
    why_attend_and_venues,
)
from utils.constants import (
    CAMP_VENUES,
    DEFAULT_PHONE_PREFIX,
    EVENT_TAGLINE,
    OFFICIAL_SENDER_EMAIL,
    PAYMENT_CODE,
    PAYMENT_NETWORK,
    PAYMENT_RECIPIENT,
    PAYMENT_TRANSACTION_ID_LENGTH,
    PAYMENT_USSD,
    REGISTRATION_FEE_UGX,
    VOLUNTEER_ROLES,
)
from utils.google_sheets import (
    DuplicateRegistrationError,
    GoogleSheetsError,
    add_registration,
    delete_registration,
    get_all_registrations,
    get_registration_for_payment,
    update_payment,
    update_payment_status,
)
from utils.validation import (
    is_valid_email,
    normalize_email,
    normalize_transaction_id,
    normalize_ug_phone,
    normalize_uppercase_text,
    validate_payment,
    validate_registration,
)
from utils.reports import (
    PdfGenerationError,
    build_participant_receipt_pdf,
    build_registrations_pdf,
    format_eat_timestamp,
    is_pdf_available,
)
from utils.email_service import (
    EmailConfigError,
    EmailDeliveryError,
    is_email_configured,
    send_verification_email,
)
from utils.bot_assistant import QUICK_PROMPTS, reply_to_user

st.set_page_config(
    page_title="STEM Academy | Bootcamp 2027",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="collapsed",
)

ASSET_DIRECTORY = Path(__file__).parent / "assets" / "images"
load_styles()

PUBLIC_PAGES = ["Showcase", "Register / Payment Status"]
REGISTER_MODES = ["New Registration", "Check Status / Submit Payment"]


def _admin_route() -> bool:
    """Allow either bookmarkable ?admin=1 or the footer shortcut; password remains required."""
    return st.query_params.get("admin") == "1" or bool(st.session_state.get("admin_view", False))


def _open_admin() -> None:
    st.query_params.pop("bot", None)
    st.session_state["bot_view"] = False
    st.query_params["admin"] = "1"
    st.session_state["admin_view"] = True


def _exit_admin() -> None:
    st.query_params.pop("admin", None)
    st.session_state["admin_view"] = False


def _bot_route() -> bool:
    """Allow either ?bot=1 or the top-bar Help Bot button."""
    return st.query_params.get("bot") == "1" or bool(st.session_state.get("bot_view", False))


def _open_bot() -> None:
    st.query_params.pop("admin", None)
    st.session_state["admin_view"] = False
    st.query_params["bot"] = "1"
    st.session_state["bot_view"] = True


def _exit_bot() -> None:
    st.query_params.pop("bot", None)
    st.session_state["bot_view"] = False


def _reset_bot_chat() -> None:
    st.session_state["bot_messages"] = []
    st.session_state.pop("bot_receipt_record", None)


def _navigate_to_register(mode: str = "New Registration") -> None:
    st.session_state["public_navigation"] = "Register / Payment Status"
    st.session_state["register_submode"] = mode


def _clear_payment_record() -> None:
    st.session_state.pop("payment_resume_record", None)


def _start_another_registration() -> None:
    st.session_state.pop("registration_id", None)
    st.session_state.pop("registration_venue", None)


def showcase_page() -> None:
    hero(str(ASSET_DIRECTORY / "bootcamp-registration-flyer.jpeg"), _navigate_to_register)

    section_heading(
        "Why Attend & Two January Venues",
        "Choose your January 2027 camp",
        "Both five-day physical camps deliver the full curriculum, project mentorship, and camp games.",
    )
    why_attend_and_venues()

    section_heading(
        "What Students Will Learn",
        "Practical STEM skills & real projects",
        "Hands-on workshops designed around robotics, Python & web coding, artificial intelligence, and digital strategy.",
    )
    programme_showcase(str(ASSET_DIRECTORY / "bootcamp-event-poster.webp"))

    section_heading(
        "Mentorship & Collaboration",
        "Learn with a Code Buddy",
        "Guided small-team learning with university mentors from the Inter-University Mentorship Forum.",
    )
    code_buddy_showcase(str(ASSET_DIRECTORY / "code-buddy-mentorship.jpeg"))

    section_heading(
        "Beyond the Classroom",
        "Camp activities & games",
        "Twenty outdoor games, relays, team challenges, and evening campfires keep students energized all week.",
    )
    camp_activities_showcase(str(ASSET_DIRECTORY / "camp-activities-poster.jpeg"))

    section_heading(
        "Registration Made Easy",
        "Ready to join Bootcamp 2027?",
        "Register once to receive your Registration ID, then submit payment details or check verification status anytime.",
    )
    registration_pathways(_navigate_to_register)


def _selected_venue(venue_key: str) -> dict:
    return CAMP_VENUES[venue_key]


def _show_payment_instructions() -> None:
    st.info(
        f"Registration fee: UGX {REGISTRATION_FEE_UGX:,.0f} · "
        f"{PAYMENT_NETWORK} Only (Dial {PAYMENT_USSD} · Merchant ID {PAYMENT_CODE} · {PAYMENT_RECIPIENT})"
    )
    airtel_payment_guide()


def _payment_submission(registration_id: str) -> None:
    st.markdown("### Submit payment details")
    st.caption(
        f"Only submit these details after completing your {PAYMENT_NETWORK} transfer. "
        f"Enter the {PAYMENT_TRANSACTION_ID_LENGTH}-digit Transaction ID from your SMS confirmation."
    )
    with st.form("payment_details_form"):
        reference = st.text_input(
            f"Airtel Money Transaction ID ({PAYMENT_TRANSACTION_ID_LENGTH} digits)",
            placeholder="e.g. 123456789012",
            max_chars=24,
        )
        amount = st.number_input("Amount paid (UGX)", min_value=0, step=1000)
        method = st.text_input("Payment method", value=f"{PAYMENT_NETWORK} ({PAYMENT_USSD})")
        submit_payment = st.form_submit_button("Submit payment details", use_container_width=True)
    if submit_payment:
        cleaned_reference = normalize_transaction_id(reference)
        cleaned_method = normalize_uppercase_text(method)
        payment_data = {
            "reference": cleaned_reference,
            "amount": amount,
            "method": cleaned_method,
        }
        errors = validate_payment(payment_data)
        if errors:
            for error in errors:
                st.error(error)
            return
        if amount != REGISTRATION_FEE_UGX:
            st.error(f"Enter the full registration fee of UGX {REGISTRATION_FEE_UGX:,.0f}.")
            return
        try:
            update_payment(registration_id, payment_data)
        except GoogleSheetsError as exc:
            st.error(f"Could not save your payment details: {exc}")
            return
        st.session_state["payment_resume_record"] = {
            **st.session_state["payment_resume_record"],
            "Payment Amount": str(int(amount)),
            "Payment Reference": cleaned_reference,
            "Payment Method": cleaned_method,
            "Payment Status": "Pending Verification",
        }
        st.rerun()


def _new_registration_section() -> None:
    existing_registration_id = st.session_state.get("registration_id")
    if existing_registration_id:
        venue_key = st.session_state["registration_venue"]
        venue = _selected_venue(venue_key)
        resume_rec = st.session_state.get("payment_resume_record") or {}
        saved_phone = str(resume_rec.get("Phone Number", "")).strip()
        phone_note = f"  ·  **Phone:** {saved_phone}" if saved_phone else ""
        st.success(f"Registration received. Your Registration ID is **{existing_registration_id}**.")
        st.warning("Save or screenshot your Registration ID for your records. You can use your registered email anytime to check your status or submit payment details.")
        st.write(f"**Venue:** {venue['name']}  ·  **Dates:** {venue['dates']}{phone_note}")
        _show_payment_instructions()
        st.info("Your registration is saved. Payment is not required to complete registration.")
        col1, col2 = st.columns(2, gap="small")
        with col1:
            st.button(
                "Continue to Payment / Status →",
                key="registration_payment_status",
                on_click=_navigate_to_register,
                args=("Check Status / Submit Payment",),
                use_container_width=True,
            )
        with col2:
            st.button(
                "Register another participant",
                key="register_another_participant",
                on_click=_start_another_registration,
                use_container_width=True,
            )
        return

    venue_key = st.selectbox(
        "Choose one camp venue",
        list(CAMP_VENUES.keys()),
        format_func=lambda key: f"{CAMP_VENUES[key]['name']} ({CAMP_VENUES[key]['dates']})",
        key="registration_venue_select",
    )
    venue = _selected_venue(venue_key)
    st.markdown(
        f'<div class="stem-notice"><strong>{venue["name"]}</strong> · {venue["dates"]} · '
        f'{venue["location"]}<br>Registration fee: <span class="stem-mono">UGX {REGISTRATION_FEE_UGX:,.0f}</span></div>',
        unsafe_allow_html=True,
    )

    st.subheader("Student information")
    st.caption("Student names, schools, classes, and project names are automatically formatted in UPPERCASE.")
    full_name = st.text_input("Full name", key="registration_full_name")
    phone_number = st.text_input(
        "Phone number (Uganda +256)",
        value=DEFAULT_PHONE_PREFIX,
        placeholder="+256 7XX XXX XXX",
        help="Pre-filled with Uganda (+256). Enter your 9-digit mobile number after +256.",
        key="registration_phone_number",
    )
    email = st.text_input("Email address", key="registration_email")
    school = st.text_input("School", key="registration_school")
    student_class = st.text_input("Class", key="registration_class")

    st.subheader("Volunteering")
    volunteer = st.radio(
        "Would you like to volunteer?",
        ["No", "Yes"],
        horizontal=True,
        key="registration_volunteer",
    )
    roles = (
        st.multiselect("Preferred volunteer roles", VOLUNTEER_ROLES, key="registration_roles")
        if volunteer == "Yes"
        else []
    )

    st.subheader("Transport and project showcase")
    transport = st.radio(
        "Will you be part of the team setting off from Makerere University to the camp venue and returning?",
        ["No", "Yes"],
        horizontal=True,
        key="registration_transport",
    )
    showcase = st.radio(
        "Will you be bringing a project to showcase during the Open Day / Camp Fire?",
        ["No", "Yes"],
        horizontal=True,
        key="registration_showcase",
    )
    project_name = ""
    team_size = None
    if showcase == "Yes":
        project_name = st.text_input("Project name (optional)", key="registration_project_name")
        team_size = st.number_input(
            "How many people are on your project team?",
            min_value=1,
            step=1,
            key="registration_project_team_size",
        )
    is_submitting = bool(st.session_state.get("registration_submitting", False))
    submitted = st.button(
        "Saving registration..." if is_submitting else "Submit registration",
        key="submit_registration",
        disabled=is_submitting,
        use_container_width=True,
    )

    if not submitted or is_submitting:
        return

    data = {
        "Full Name": normalize_uppercase_text(full_name),
        "Phone Number": normalize_ug_phone(phone_number),
        "Email": normalize_email(email),
        "School": normalize_uppercase_text(school),
        "Class": normalize_uppercase_text(student_class),
        "Camp Venue": venue["name"],
        "Camp Dates": venue["dates"],
        "Volunteer Interest": volunteer,
        "Volunteer Roles": ", ".join(roles),
        "Transport from Makerere": transport,
        "Project Showcase": showcase,
        "Project Name": normalize_uppercase_text(project_name),
        "Project Team Size": str(int(team_size)) if showcase == "Yes" and team_size else "",
        "Registration Status": "Registered",
        "Payment Amount": "",
        "Payment Reference": "",
        "Payment Status": "Pending Verification",
        "Payment Method": "",
        "Verified By": "",
        "Verification Timestamp": "",
        "Verification Notes": "",
    }
    errors = validate_registration(data)
    if errors:
        for error in errors:
            st.error(error)
        return

    st.session_state["registration_submitting"] = True
    try:
        with st.spinner("Saving your registration, please wait — do not tap Submit again..."):
            registration_id = add_registration(data)
    except DuplicateRegistrationError as exc:
        st.warning(str(exc))
        return
    except GoogleSheetsError as exc:
        st.error(f"Registration could not be saved. Please try again later. Details: {exc}")
        return
    finally:
        st.session_state["registration_submitting"] = False

    st.session_state["registration_id"] = registration_id
    st.session_state["registration_venue"] = venue_key
    st.session_state["payment_resume_record"] = {
        **data,
        "Registration ID": registration_id,
    }
    st.rerun()


def _payment_status_section() -> None:
    payment_record = st.session_state.get("payment_resume_record")
    if not payment_record:
        with st.form("resume_payment_lookup"):
            resume_email = st.text_input("Registered email", key="resume_email")
            resume_submitted = st.form_submit_button("Find my registration", use_container_width=True)
        if not resume_submitted:
            _show_payment_instructions()
            return
        cleaned_email = normalize_email(resume_email)
        if not cleaned_email:
            st.error("Enter your registered email address.")
            return
        if not is_valid_email(cleaned_email):
            st.error("Enter a valid email address.")
            return
        try:
            payment_record = get_registration_for_payment(cleaned_email)
        except GoogleSheetsError as exc:
            st.error(f"Could not look up your registration: {exc}")
            return
        if payment_record is None:
            st.error("We could not find a registration for that email address. Check it and try again.")
            return
        st.session_state["payment_resume_record"] = payment_record
        st.rerun()

    venue_key = next(
        (
            key
            for key, venue in CAMP_VENUES.items()
            if venue["name"] == payment_record.get("Camp Venue")
        ),
        None,
    )
    if venue_key is None:
        st.error("The registration has an unrecognized venue. Please contact the organizers.")
        st.button(
            "Look up another registration",
            key="clear_invalid_payment_record",
            on_click=_clear_payment_record,
            use_container_width=True,
        )
        return

    refresh_column, another_column = st.columns(2, gap="small")
    with refresh_column:
        refresh_status = st.button("Refresh payment status", key="refresh_payment_status", use_container_width=True)
    with another_column:
        st.button(
            "Look up another registration",
            key="clear_payment_record",
            on_click=_clear_payment_record,
            use_container_width=True,
        )
    if refresh_status:
        try:
            refreshed_record = get_registration_for_payment(payment_record.get("Email", ""))
        except GoogleSheetsError as exc:
            st.error(f"Could not refresh your registration status: {exc}")
            return
        if refreshed_record is None:
            st.error("This registration could not be found in the spreadsheet. Contact the organizers.")
            return
        st.session_state["payment_resume_record"] = refreshed_record
        st.rerun()

    venue = _selected_venue(venue_key)
    st.success(f"Registration found: **{payment_record['Registration ID']}**")
    participant_name = payment_record.get("Full Name", "").strip()
    participant_phone = payment_record.get("Phone Number", "").strip()
    details_parts = []
    if participant_name:
        details_parts.append(f"**Participant:** {participant_name}")
    if participant_phone:
        details_parts.append(f"**Phone:** {participant_phone}")
    details_parts.extend([f"**Venue:** {venue['name']}", f"**Dates:** {venue['dates']}"])
    st.write(" · ".join(details_parts))

    payment_reference = payment_record.get("Payment Reference", "").strip()
    if payment_reference:
        payment_status = payment_record.get("Payment Status") or "Pending Verification"
        st.info(f"Payment reference: **{payment_reference}** · Status: **{payment_status}**")
        try:
            amount_paid = float(payment_record.get("Payment Amount") or "")
        except (TypeError, ValueError):
            st.error("The saved payment amount is invalid. Please contact the organizers.")
        else:
            st.write(f"**Amount submitted:** UGX {amount_paid:,.0f}")
        if payment_status == "Confirmed":
            st.success(
                f"Payment confirmed. Download your official QR-coded receipt PDF below to present at the camp "
                f"(a copy is also sent from **{OFFICIAL_SENDER_EMAIL}** — check your Spam/Junk folder if not in your Inbox)."
            )
            if is_pdf_available():
                try:
                    receipt_pdf = build_participant_receipt_pdf(payment_record)
                except PdfGenerationError as exc:
                    st.warning(str(exc))
                else:
                    safe_id = re.sub(
                        r"[^A-Za-z0-9_-]+",
                        "_",
                        str(payment_record.get("Registration ID", "receipt")),
                    )
                    st.download_button(
                        "Download Official Receipt (PDF)",
                        data=receipt_pdf,
                        file_name=f"STEM_Bootcamp_2027_Receipt_{safe_id}.pdf",
                        mime="application/pdf",
                        key="download_status_receipt_pdf",
                        use_container_width=True,
                    )
            else:
                st.info("PDF receipt generation requires fpdf2. Ensure requirements.txt is updated on Streamlit Cloud.")
        elif payment_status == "Rejected":
            st.warning(
                f"Contact the organizers for help with a rejected payment, or check your Inbox and Spam/Junk folder "
                f"for an update from **{OFFICIAL_SENDER_EMAIL}**."
            )
        elif payment_status == "Pending Verification":
            st.info(
                f"Your payment details have been submitted and are awaiting verification. "
                f"Once confirmed, check both your **Email Inbox** and **Spam/Junk folder** for a message from "
                f"**{OFFICIAL_SENDER_EMAIL}** and download the receipt to present during the camp."
            )
    else:
        st.info("No payment details have been submitted for this registration yet.")
        _show_payment_instructions()
        _payment_submission(payment_record["Registration ID"])


def register_and_status_page() -> None:
    if st.session_state.get("register_submode") not in REGISTER_MODES:
        st.session_state["register_submode"] = "New Registration"

    section_heading(
        "Bootcamp 2027 Enrollment",
        "Register & Check Payment Status",
        f"Enroll for Kitovu or Nagalama, or enter your registered email to check status or submit payment details (UGX {REGISTRATION_FEE_UGX:,.0f}).",
    )

    mode = st.radio(
        "Registration mode",
        REGISTER_MODES,
        horizontal=True,
        label_visibility="collapsed",
        key="register_submode",
    )
    if mode == "New Registration":
        _new_registration_section()
    else:
        _payment_status_section()

    assistance_guidance_card()


def _configured_admin_passwords() -> list[str]:
    passwords: list[str] = []
    try:
        multi = st.secrets.get("admin_passwords")
        single = st.secrets.get("admin_password")
    except StreamlitSecretNotFoundError:
        return []

    if isinstance(multi, str):
        if multi:
            passwords.append(multi)
    elif multi is not None:
        for item in multi:
            text = str(item)
            if text:
                passwords.append(text)

    if single:
        text = str(single)
        if text and text not in passwords:
            passwords.append(text)

    return passwords


def _login_admin() -> bool:
    valid_passwords = _configured_admin_passwords()
    if not valid_passwords:
        st.button(
            "← Back to Showcase",
            key="admin_login_back",
            on_click=_exit_admin,
        )
        st.error("Admin access is not configured. Set admin_passwords in Streamlit secrets.")
        return False
    if not st.session_state.get("admin_authenticated", False):
        st.button(
            "← Back to Showcase",
            key="admin_login_back",
            on_click=_exit_admin,
        )
        st.title("Administrator access")
        with st.form("admin_login"):
            password = st.text_input("Admin password", type="password", placeholder="")
            login = st.form_submit_button("Sign in", use_container_width=True)
        if login:
            if any(hmac.compare_digest(password, candidate) for candidate in valid_passwords):
                st.session_state["admin_authenticated"] = True
                st.rerun()
            st.error("Incorrect password.")
        return False
    return True


def _filtered_registrations(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    search = st.text_input("Search name, phone, email, or registration ID").strip().casefold()
    venues = ["All venues"] + sorted(df.get("Camp Venue", pd.Series(dtype=str)).dropna().unique().tolist())
    statuses = ["All payment statuses"] + sorted(df.get("Payment Status", pd.Series(dtype=str)).dropna().unique().tolist())
    col1, col2 = st.columns(2)
    with col1:
        venue_filter = st.selectbox("Venue filter", venues)
    with col2:
        status_filter = st.selectbox("Payment status filter", statuses)
    result = df.copy()
    if search:
        searchable = result.fillna("").astype(str).apply(lambda col: col.str.casefold()).agg(" ".join, axis=1)
        result = result[searchable.str.contains(search, regex=False)]
    if venue_filter != "All venues":
        result = result[result["Camp Venue"] == venue_filter]
    if status_filter != "All payment statuses":
        result = result[result["Payment Status"] == status_filter]
    summary_parts = [f"Venue: {venue_filter}", f"Status: {status_filter}"]
    if search:
        summary_parts.append(f"Search: '{search}'")
    return result, " | ".join(summary_parts)


def _render_record_inspector(df: pd.DataFrame) -> None:
    if df.empty:
        return
    with st.expander("Inspect full student details", expanded=False):
        options = df["Registration ID"].astype(str).tolist()
        labels = {
            str(row["Registration ID"]): (
                f"{row.get('Full Name', '')} · {row.get('Registration ID', '')} "
                f"({row.get('Payment Status', 'Not Paid') or 'Not Paid'})"
            )
            for _, row in df.iterrows()
        }
        selected_id = st.selectbox(
            "Select a registration to inspect all details",
            options,
            format_func=lambda rid: labels.get(rid, rid),
            key="inspect_registration_id",
        )
        matched = df[df["Registration ID"].astype(str) == selected_id]
        if matched.empty:
            return
        record = matched.iloc[0]
        left_col, right_col = st.columns(2)
        with left_col:
            st.markdown(f"**Registered (EAT):** {format_eat_timestamp(record.get('Timestamp', ''))}")
            st.markdown(f"**Student:** {record.get('Full Name', '—')}")
            st.markdown(f"**Phone:** {record.get('Phone Number') or '—'}")
            st.markdown(f"**Email:** {record.get('Email', '—')}")
            st.markdown(f"**School / Class:** {record.get('School', '—')} ({record.get('Class', '—')})")
            st.markdown(f"**Venue:** {record.get('Camp Venue', '—')} · {record.get('Camp Dates', '—')}")
        with right_col:
            st.markdown(f"**Makerere Transport:** {record.get('Transport from Makerere', 'No')}")
            st.markdown(
                f"**Volunteer:** {record.get('Volunteer Interest', 'No')} "
                f"{('(' + str(record.get('Volunteer Roles', '')) + ')') if record.get('Volunteer Roles') else ''}"
            )
            st.markdown(
                f"**Project Showcase:** {record.get('Project Showcase', 'No')} "
                f"{('— ' + str(record.get('Project Name', ''))) if record.get('Project Name') else ''}"
            )
            st.markdown(
                f"**Payment:** {record.get('Payment Status', 'Not Paid') or 'Not Paid'} "
                f"{('· Ref: ' + str(record.get('Payment Reference', ''))) if record.get('Payment Reference') else ''}"
            )
            verified_at = format_eat_timestamp(record.get("Verification Timestamp", ""))
            if verified_at != "—":
                st.markdown(
                    f"**Verified (EAT):** {verified_at} "
                    f"{('· ' + str(record.get('Verification Notes', ''))) if record.get('Verification Notes') else ''}"
                )
        st.divider()
        st.caption("Temporary cleanup control — only delete duplicate or invalid entries.")
        confirm_delete = st.checkbox(
            f"Confirm permanent deletion of {selected_id} ({record.get('Full Name', '')})",
            key=f"confirm_delete_{selected_id}",
        )
        if st.button(
            f"Delete {selected_id}",
            key=f"delete_btn_{selected_id}",
            disabled=not confirm_delete,
            use_container_width=True,
        ):
            try:
                deleted = delete_registration(selected_id)
            except GoogleSheetsError as exc:
                st.error(f"Could not delete registration: {exc}")
            else:
                st.session_state["admin_delete_feedback"] = (
                    f"Deleted {deleted.get('Registration ID', selected_id)} "
                    f"({deleted.get('Full Name', '—')} · {deleted.get('Email', '—')})."
                )
                st.rerun()


def _render_duplicate_cleanup(df: pd.DataFrame) -> None:
    """Highlight duplicate email entries inside the Admin Dashboard for easy mobile cleanup."""
    if df.empty or "Email" not in df.columns:
        return
    work = df.copy()
    work["_email_key"] = work["Email"].fillna("").astype(str).str.strip().str.casefold()
    work = work[work["_email_key"].ne("")]
    dup_emails = work["_email_key"][work["_email_key"].duplicated(keep=False)].unique().tolist()
    if not dup_emails:
        return

    dups = work[work["_email_key"].isin(dup_emails)].sort_values(["_email_key", "Timestamp"])
    with st.expander(
        f"Temporary: Duplicate emails found ({len(dup_emails)} email{'s' if len(dup_emails) != 1 else ''}, {len(dups)} rows) — tap to clean up",
        expanded=True,
    ):
        st.caption(
            "Keep one registration per email (usually the first or the one with a Payment Reference) "
            "and tick confirm to delete the extra duplicate rows."
        )
        for g_idx, email_key in enumerate(dup_emails):
            group = dups[dups["_email_key"] == email_key]
            st.markdown(f"**{group.iloc[0].get('Email', email_key)}** ({len(group)} entries)")
            for idx, (_, row) in enumerate(group.iterrows()):
                rid = str(row.get("Registration ID", "")).strip()
                when = format_eat_timestamp(row.get("Timestamp", ""))
                pay_ref = str(row.get("Payment Reference", "")).strip()
                pay_label = f" · Ref: {pay_ref}" if pay_ref else " · No payment ref"
                keep_hint = " (earliest)" if idx == 0 else " (duplicate)"
                st.markdown(
                    f"- `{rid}`{keep_hint} — {row.get('Full Name', '—')} · {when}{pay_label}"
                )
                c1, c2 = st.columns([2, 1], gap="small")
                with c1:
                    confirmed = st.checkbox(
                        f"Confirm delete `{rid}`",
                        key=f"dup_confirm_{g_idx}_{idx}_{rid}",
                    )
                with c2:
                    if st.button(
                        "Delete",
                        key=f"dup_delete_{g_idx}_{idx}_{rid}",
                        disabled=not confirmed,
                        use_container_width=True,
                    ):
                        try:
                            deleted = delete_registration(rid)
                        except GoogleSheetsError as exc:
                            st.error(f"Could not delete {rid}: {exc}")
                        else:
                            st.session_state["admin_delete_feedback"] = (
                                f"Deleted duplicate {deleted.get('Registration ID', rid)} "
                                f"({deleted.get('Full Name', '—')} · {deleted.get('Email', '—')})."
                            )
                            st.rerun()


def _admin_page() -> None:
    if not _login_admin():
        return
    st.markdown('<h1 class="stem-admin-title">STEM Bootcamp Admin Dashboard</h1>', unsafe_allow_html=True)
    back_col, logout_col = st.columns(2, gap="small")
    with back_col:
        st.markdown('<span class="stem-keep-row" aria-hidden="true"></span>', unsafe_allow_html=True)
        st.button(
            "← Back to Showcase",
            key="admin_dashboard_back",
            on_click=_exit_admin,
            use_container_width=True,
        )
    with logout_col:
        if st.button("Log out", key="admin_logout", use_container_width=True):
            st.session_state["admin_authenticated"] = False
            st.rerun()
    try:
        df = get_all_registrations()
    except GoogleSheetsError as exc:
        st.error(f"Could not load registration records: {exc}")
        return

    if df.empty:
        st.info("There are no registrations to display yet.")
        return

    venues = list(CAMP_VENUES.values())
    kitovu = venues[0]["name"]
    nagalama = venues[1]["name"]
    pending = df["Payment Status"].eq("Pending Verification")
    metrics = [
        ("Total registrations", len(df)),
        ("Kitovu", int(df["Camp Venue"].eq(kitovu).sum())),
        ("Nagalama", int(df["Camp Venue"].eq(nagalama).sum())),
        ("Pending verification", int(pending.sum())),
    ]
    admin_kpi_strip(metrics)

    st.markdown("## Registrations")
    delete_feedback = st.session_state.pop("admin_delete_feedback", None)
    if delete_feedback:
        st.success(delete_feedback)
    _render_duplicate_cleanup(df)
    filtered, filter_summary = _filtered_registrations(df)
    registrations_table(filtered, empty_message="No registrations match the current search or filters.")
    _render_record_inspector(filtered)

    if is_pdf_available():
        try:
            filtered_pdf = build_registrations_pdf(
                filtered,
                report_title="STEM Bootcamp 2027 - Official Registration Report",
                subtitle_context=filter_summary,
            )
        except PdfGenerationError as exc:
            st.warning(str(exc))
        else:
            st.download_button(
                "Download Filtered Registrations (PDF)",
                data=filtered_pdf,
                file_name="stem_bootcamp_2027_registrations.pdf",
                mime="application/pdf",
                key="download_filtered_pdf",
            )
    else:
        st.info("PDF report generation requires fpdf2. Ensure requirements.txt is updated and reboot the app on Streamlit Cloud.")

    st.markdown("## Manual payment verification")
    verification_feedback = st.session_state.pop("admin_verification_feedback", None)
    if verification_feedback:
        level, msg = verification_feedback
        if level == "success":
            st.success(msg)
        else:
            st.warning(msg)

    if not is_email_configured():
        st.caption(
            "Automatic email notifications are currently off: add [email] sender_email and app_password in Streamlit Secrets to enable."
        )

    pending_df = df[
        df["Payment Status"].eq("Pending Verification")
        & df["Payment Reference"].astype(str).str.strip().ne("")
    ]
    registrations_table(
        pending_df,
        empty_message="No submitted payments are awaiting verification.",
    )
    if not pending_df.empty:
        id_options = pending_df["Registration ID"].astype(str).tolist()
        option_labels = {
            str(row["Registration ID"]): (
                f"{row.get('Registration ID', '')} · {row.get('Full Name', '')} "
                f"(Ref: {row.get('Payment Reference', '')})"
            )
            for _, row in pending_df.iterrows()
        }
        with st.form("payment_verification"):
            selected_id = st.selectbox(
                "Registration ID",
                id_options,
                format_func=lambda rid: option_labels.get(rid, rid),
            )
            decision = st.radio("Decision", ["Confirmed", "Rejected"], horizontal=True)
            notes = st.text_area("Verification notes (optional)")
            verify = st.form_submit_button("Save verification decision")
        if verify:
            try:
                updated_record = update_payment_status(selected_id, decision, "Admin", notes)
            except GoogleSheetsError as exc:
                st.error(f"Could not update payment status: {exc}")
            else:
                try:
                    sent_to = send_verification_email(updated_record, decision)
                except EmailConfigError as exc:
                    st.session_state["admin_verification_feedback"] = (
                        "warning",
                        f"Payment marked {decision}, but no email was sent: {exc}",
                    )
                except EmailDeliveryError as exc:
                    st.session_state["admin_verification_feedback"] = (
                        "warning",
                        f"Payment marked {decision}, but email delivery failed: {exc}",
                    )
                else:
                    receipt_note = " with PDF receipt attached" if decision == "Confirmed" else ""
                    st.session_state["admin_verification_feedback"] = (
                        "success",
                        f"Payment marked {decision} and notification email sent to {sent_to}{receipt_note}.",
                    )
                st.rerun()

    st.markdown("## Venue reports")
    for venue in venues:
        venue_df = df[df["Camp Venue"].eq(venue["name"])]
        confirmed_count = int(venue_df["Payment Status"].eq("Confirmed").sum())
        pending_count = int(venue_df["Payment Status"].eq("Pending Verification").sum())
        venue_report_header(
            venue_name=venue["name"],
            location=venue["location"],
            dates=venue["dates"],
            total_count=len(venue_df),
            confirmed_count=confirmed_count,
            pending_count=pending_count,
        )
        with st.expander(
            f"View {venue['name']} registrations ({len(venue_df)})",
            expanded=len(venue_df) > 0,
        ):
            registrations_table(
                venue_df,
                empty_message=f"No registrations recorded for {venue['name']} yet.",
            )
        if is_pdf_available():
            try:
                venue_pdf = build_registrations_pdf(
                    venue_df,
                    report_title=f"STEM Bootcamp 2027 - {venue['name']} Report",
                    subtitle_context=f"Venue Roster ({venue['location']})",
                    venue_dates=venue["dates"],
                )
            except PdfGenerationError as exc:
                st.warning(str(exc))
            else:
                st.download_button(
                    f"Download {venue['name']} Report (PDF)",
                    data=venue_pdf,
                    file_name=f"stem_bootcamp_2027_{venue['key']}_report.pdf",
                    mime="application/pdf",
                    key=f"download_{venue['key']}_pdf",
                )


def _handle_bot_submission(prompt_text: str) -> None:
    messages = st.session_state.setdefault("bot_messages", [])
    messages.append({"role": "user", "content": prompt_text})
    reply, receipt_record = reply_to_user(prompt_text)
    messages.append({"role": "assistant", "content": reply})
    if receipt_record is not None:
        st.session_state["bot_receipt_record"] = receipt_record
    else:
        st.session_state.pop("bot_receipt_record", None)


def _help_bot_page() -> None:
    title_col, clear_col, exit_col = st.columns([3.6, 1.05, 0.95], gap="small")
    with title_col:
        st.markdown(
            """
            <div class="stem-bot-topbar">
                <div class="stem-bot-badge" aria-hidden="true">✦</div>
                <div>
                    <div class="stem-bot-name">Bootcamp Help Bot</div>
                    <div class="stem-bot-sub">Ask camp questions or enter your email to check status</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with clear_col:
        st.markdown('<span class="stem-admin-trigger-marker" aria-hidden="true"></span>', unsafe_allow_html=True)
        st.button(
            "New chat",
            key="bot_clear_chat",
            on_click=_reset_bot_chat,
            use_container_width=True,
        )
    with exit_col:
        st.markdown('<span class="stem-admin-trigger-marker" aria-hidden="true"></span>', unsafe_allow_html=True)
        st.button(
            "← Back",
            key="bot_back_home",
            on_click=_exit_bot,
            use_container_width=True,
        )

    messages = st.session_state.setdefault("bot_messages", [])

    if not messages:
        st.markdown(
            """
            <div class="stem-bot-empty-hero">
                <h2>How can I help with Bootcamp 2027?</h2>
                <p>Ask about venues, dates, fees, Airtel Money (*185*9# ID 6701543), registration steps, or type your registered email to check live status.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        for row_start in range(0, len(QUICK_PROMPTS), 2):
            cols = st.columns(2, gap="small")
            for idx, (label, question) in enumerate(QUICK_PROMPTS[row_start : row_start + 2]):
                with cols[idx]:
                    st.markdown('<span class="stem-bot-quick-marker" aria-hidden="true"></span>', unsafe_allow_html=True)
                    if st.button(label, key=f"bot_quick_{row_start + idx}", use_container_width=True):
                        _handle_bot_submission(question)
                        st.rerun()
    else:
        for message in messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        receipt_record = st.session_state.get("bot_receipt_record")
        if (
            isinstance(receipt_record, dict)
            and receipt_record.get("Payment Status") == "Confirmed"
            and is_pdf_available()
        ):
            try:
                receipt_pdf = build_participant_receipt_pdf(receipt_record)
                st.download_button(
                    "Download Official Receipt (PDF)",
                    data=receipt_pdf,
                    file_name=f"STEM_Bootcamp_2027_Receipt_{receipt_record.get('Registration ID', 'confirmed')}.pdf",
                    mime="application/pdf",
                    key="bot_download_receipt_pdf",
                    use_container_width=True,
                )
            except PdfGenerationError as exc:
                st.warning(str(exc))

    user_prompt = st.chat_input("Message Bootcamp Help Bot or enter your email...")
    if user_prompt:
        _handle_bot_submission(user_prompt)
        st.rerun()


def main() -> None:
    if _admin_route():
        _admin_page()
        return

    if _bot_route():
        _help_bot_page()
        return

    if st.session_state.get("public_navigation") not in PUBLIC_PAGES:
        st.session_state["public_navigation"] = "Showcase"

    brand_col, bot_col, admin_col = st.columns([4.4, 1.05, 0.9], gap="small")
    with brand_col:
        topbar()
    with bot_col:
        st.markdown('<span class="stem-admin-trigger-marker" aria-hidden="true"></span>', unsafe_allow_html=True)
        st.button(
            "Help Bot",
            key="top_help_bot_access",
            on_click=_open_bot,
            use_container_width=True,
        )
    with admin_col:
        st.markdown('<span class="stem-admin-trigger-marker" aria-hidden="true"></span>', unsafe_allow_html=True)
        st.button(
            "Admin",
            key="top_admin_access",
            on_click=_open_admin,
            use_container_width=True,
        )

    selected = st.radio(
        "Main navigation",
        PUBLIC_PAGES,
        horizontal=True,
        label_visibility="collapsed",
        key="public_navigation",
    )

    if selected == "Showcase":
        showcase_page()
    else:
        register_and_status_page()

    footer()
    st.caption(f"© {datetime.now().year} STEM Academy · {EVENT_TAGLINE}")


if __name__ == "__main__":
    main()
