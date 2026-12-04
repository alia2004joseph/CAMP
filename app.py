"""STEM Academy Bootcamp 2027 — two-page Streamlit showcase and registration portal."""

import hmac
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

from components.ui import (
    camp_activities_showcase,
    code_buddy_showcase,
    footer,
    hero,
    load_styles,
    programme_showcase,
    registration_pathways,
    section_heading,
    topbar,
    why_attend_and_venues,
)
from utils.constants import (
    CAMP_VENUES,
    CONTACT_NUMBER,
    EVENT_TAGLINE,
    PAYMENT_CODE,
    PAYMENT_RECIPIENT,
    REGISTRATION_FEE_UGX,
    SECONDARY_CONTACT_NUMBER,
    VOLUNTEER_ROLES,
)
from utils.google_sheets import (
    GoogleSheetsError,
    add_registration,
    get_all_registrations,
    get_registration_for_payment,
    is_duplicate_email,
    update_payment,
    update_payment_status,
)
from utils.validation import (
    is_valid_email,
    validate_payment,
    validate_registration,
)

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
    st.query_params["admin"] = "1"
    st.session_state["admin_view"] = True


def _exit_admin() -> None:
    st.query_params.pop("admin", None)
    st.session_state["admin_view"] = False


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
    st.info(f"Registration fee: UGX {REGISTRATION_FEE_UGX:,.0f}")
    st.markdown(
        f'<div class="stem-notice"><strong>Payment code:</strong> <span class="stem-mono">{PAYMENT_CODE}</span><br>'
        f'<strong>Recipient:</strong> {PAYMENT_RECIPIENT}<br>'
        f'<strong>Support (Call / WhatsApp):</strong> +256 {CONTACT_NUMBER[1:4]} {CONTACT_NUMBER[4:7]} {CONTACT_NUMBER[7:]} / '
        f'+256 {SECONDARY_CONTACT_NUMBER[1:4]} {SECONDARY_CONTACT_NUMBER[4:7]} {SECONDARY_CONTACT_NUMBER[7:]}<br>'
        "Follow the organizers’ official payment instructions. Registration alone does not confirm payment.</div>",
        unsafe_allow_html=True,
    )


def _payment_submission(registration_id: str) -> None:
    st.markdown("### Submit payment details")
    st.caption("Only submit these details after making a payment. A transaction reference never confirms payment automatically.")
    with st.form("payment_details_form"):
        reference = st.text_input("Payment transaction/reference ID")
        amount = st.number_input("Amount paid (UGX)", min_value=0, step=1000)
        method = st.text_input("Payment method (if applicable)")
        submit_payment = st.form_submit_button("Submit payment details", use_container_width=True)
    if submit_payment:
        payment_data = {"reference": reference, "amount": amount, "method": method}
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
            "Payment Reference": reference.strip(),
            "Payment Status": "Pending Verification",
        }
        st.rerun()


def _new_registration_section() -> None:
    existing_registration_id = st.session_state.get("registration_id")
    if existing_registration_id:
        venue_key = st.session_state["registration_venue"]
        venue = _selected_venue(venue_key)
        st.success(f"Registration received. Your Registration ID is **{existing_registration_id}**.")
        st.warning("Save or screenshot your Registration ID for your records. You can use your registered email anytime to check your status or submit payment details.")
        st.write(f"**Venue:** {venue['name']}  ·  **Dates:** {venue['dates']}")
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
    full_name = st.text_input("Full name", key="registration_full_name")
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
    submitted = st.button("Submit registration", key="submit_registration", use_container_width=True)

    if not submitted:
        return

    data = {
        "Full Name": full_name.strip(),
        "Email": email.strip(),
        "School": school.strip(),
        "Class": student_class.strip(),
        "Camp Venue": venue["name"],
        "Camp Dates": venue["dates"],
        "Volunteer Interest": volunteer,
        "Volunteer Roles": ", ".join(roles),
        "Transport from Makerere": transport,
        "Project Showcase": showcase,
        "Project Name": project_name.strip(),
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

    try:
        if is_duplicate_email(email):
            st.warning(
                "A registration already exists for this email. Switch to "
                "**Check Status / Submit Payment** above and enter your registered email."
            )
            return
        registration_id = add_registration(data)
    except GoogleSheetsError as exc:
        st.error(f"Registration could not be saved. Please try again later. Details: {exc}")
        return

    st.session_state["registration_id"] = registration_id
    st.session_state["registration_venue"] = venue_key
    st.session_state["payment_resume_record"] = {
        "Registration ID": registration_id,
        "Full Name": data["Full Name"],
        "Email": data["Email"],
        "Camp Venue": data["Camp Venue"],
        "Camp Dates": data["Camp Dates"],
        "Payment Amount": "",
        "Payment Reference": "",
        "Payment Status": "Pending Verification",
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
        cleaned_email = resume_email.strip()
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
    details_line = f"**Participant:** {participant_name} · " if participant_name else ""
    st.write(f"{details_line}**Venue:** {venue['name']} · **Dates:** {venue['dates']}")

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
        if payment_status == "Rejected":
            st.warning("Contact the organizers for help with a rejected payment.")
        elif payment_status == "Pending Verification":
            st.caption("Your payment details were submitted and are waiting for manual verification.")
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


def _login_admin() -> bool:
    try:
        configured_password = str(st.secrets.get("admin_password", ""))
    except StreamlitSecretNotFoundError:
        configured_password = ""
    if not configured_password:
        st.button(
            "← Back to Showcase",
            key="admin_login_back",
            on_click=_exit_admin,
        )
        st.error("Admin access is not configured. Set admin_password in Streamlit secrets.")
        return False
    if not st.session_state.get("admin_authenticated", False):
        st.button(
            "← Back to Showcase",
            key="admin_login_back",
            on_click=_exit_admin,
        )
        st.title("Administrator access")
        with st.form("admin_login"):
            password = st.text_input("Admin password", type="password")
            login = st.form_submit_button("Sign in", use_container_width=True)
        if login:
            if hmac.compare_digest(password, configured_password):
                st.session_state["admin_authenticated"] = True
                st.rerun()
            st.error("Incorrect password.")
        return False
    return True


def _filtered_registrations(df: pd.DataFrame) -> pd.DataFrame:
    search = st.text_input("Search name, email, or registration ID").strip().casefold()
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
    return result


def _admin_page() -> None:
    if not _login_admin():
        return
    st.title("STEM Bootcamp Admin Dashboard")
    verifier = st.text_input("Administrator name (required when verifying payments)", key="admin_verifier").strip()
    back_col, logout_col = st.columns(2, gap="small")
    with back_col:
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
    confirmed = df["Payment Status"].eq("Confirmed")
    pending = df["Payment Status"].eq("Pending Verification")
    rejected = df["Payment Status"].eq("Rejected")
    transport = df["Transport from Makerere"].eq("Yes")
    volunteering = df["Volunteer Interest"].eq("Yes")
    projects = df["Project Showcase"].eq("Yes")
    metrics = [
        ("Total registrations", len(df)),
        ("Kitovu", int(df["Camp Venue"].eq(kitovu).sum())),
        ("Nagalama", int(df["Camp Venue"].eq(nagalama).sum())),
        ("Confirmed payments", int(confirmed.sum())),
        ("Pending verification", int(pending.sum())),
        ("Rejected payments", int(rejected.sum())),
        ("Transport requests", int(transport.sum())),
        ("Volunteers", int(volunteering.sum())),
        ("Project participants", int(projects.sum())),
    ]
    for offset in range(0, len(metrics), 3):
        columns = st.columns(3)
        for column, (label, value) in zip(columns, metrics[offset : offset + 3]):
            column.metric(label, value)

    st.markdown("## Registrations")
    filtered = _filtered_registrations(df)
    st.dataframe(filtered, use_container_width=True, hide_index=True)
    st.download_button(
        "Download filtered registrations as CSV",
        filtered.to_csv(index=False).encode("utf-8-sig"),
        file_name="stem_bootcamp_registrations.csv",
        mime="text/csv",
    )

    st.markdown("## Manual payment verification")
    pending_df = df[
        df["Payment Status"].eq("Pending Verification")
        & df["Payment Reference"].astype(str).str.strip().ne("")
    ]
    st.dataframe(pending_df, use_container_width=True, hide_index=True)
    if not pending_df.empty:
        id_options = pending_df["Registration ID"].astype(str).tolist()
        with st.form("payment_verification"):
            selected_id = st.selectbox("Registration ID", id_options)
            decision = st.radio("Decision", ["Confirmed", "Rejected"], horizontal=True)
            notes = st.text_area("Verification notes")
            verify = st.form_submit_button("Save verification decision")
        if verify:
            if not verifier:
                st.error("Enter your administrator name before verifying a payment.")
            else:
                try:
                    update_payment_status(selected_id, decision, verifier, notes)
                except GoogleSheetsError as exc:
                    st.error(f"Could not update payment status: {exc}")
                else:
                    st.success(f"Payment marked {decision}.")
                    st.rerun()
    else:
        st.info("No submitted payments are awaiting verification.")

    st.markdown("## Venue reports")
    for venue in venues:
        venue_df = df[df["Camp Venue"].eq(venue["name"])]
        with st.expander(f"{venue['name']} · {len(venue_df)} registrations"):
            st.caption(
                f"{venue['dates']} | Confirmed payments: {int(venue_df['Payment Status'].eq('Confirmed').sum())} | "
                f"Pending: {int(venue_df['Payment Status'].eq('Pending Verification').sum())}"
            )
            st.dataframe(venue_df, use_container_width=True, hide_index=True)
            st.download_button(
                f"Download {venue['name']} CSV",
                venue_df.to_csv(index=False).encode("utf-8-sig"),
                file_name=f"{venue['key']}_registrations.csv",
                mime="text/csv",
                key=f"download_{venue['key']}",
            )


def main() -> None:
    if _admin_route():
        _admin_page()
        return

    if st.session_state.get("public_navigation") not in PUBLIC_PAGES:
        st.session_state["public_navigation"] = "Showcase"

    brand_col, admin_col = st.columns([5.2, 1], gap="small")
    with brand_col:
        topbar()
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
