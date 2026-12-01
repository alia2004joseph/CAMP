"""STEM Academy Bootcamp 2027 registration portal."""

import hmac
from datetime import datetime

import pandas as pd
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

from utils.constants import (
    CAMP_VENUES,
    CONTACT_NUMBER,
    EVENT_NAME,
    EVENT_TAGLINE,
    HERO_IMAGE_URL,
    LAB_IMAGE_URL,
    PAYMENT_CODE,
    PAYMENT_RECIPIENT,
    PROGRAMME,
    VOLUNTEER_ROLES,
)
from utils.google_sheets import (
    GoogleSheetsError,
    add_registration,
    get_all_registrations,
    is_duplicate_email,
    update_payment,
    update_payment_status,
)
from utils.validation import (
    validate_payment,
    validate_registration,
)

st.set_page_config(
    page_title="STEM Academy | Bootcamp 2027",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    :root {
        --navy: #081426;
        --navy-light: #10233b;
        --orange: #ff8a36;
        --paper: #f7f8fb;
        --muted: #aebbd0;
    }
    .stApp { background: linear-gradient(180deg, #0b1a2e 0%, #07111f 100%); }
    [data-testid="stHeader"] { background: transparent; }
    h1, h2, h3, h4, p, li, label { color: #f8fafc; }
    .block-container { max-width: 1180px; padding-top: 1.4rem; }
    .hero {
        padding: clamp(2rem, 7vw, 5.5rem) clamp(1.2rem, 5vw, 4rem);
        border: 1px solid rgba(255,255,255,.13);
        border-radius: 28px;
        background:
          radial-gradient(ellipse at 82% 18%, rgba(255,138,54,.27), transparent 34%),
          linear-gradient(125deg, #132945 0%, #0b182a 62%, #111d32 100%);
        margin: 1.5rem 0 2.2rem;
    }
    .eyebrow { color: #ffad70; text-transform: uppercase; letter-spacing: .16em; font-weight: 800; }
    .hero h1 { font-size: clamp(2.4rem, 6vw, 4.9rem); line-height: 1.02; margin: .55rem 0 1rem; }
    .hero p { color: #d7e0ed; font-size: 1.15rem; max-width: 720px; }
    .accent { color: #ff9a4f; }
    .section-card {
        height: 100%; padding: 1.25rem 1.35rem; border-radius: 18px;
        background: rgba(255,255,255,.055); border: 1px solid rgba(255,255,255,.11);
    }
    .section-card p { color: #c8d3e2; }
    .venue-card {
        padding: 1.2rem; border-radius: 16px; height: 100%;
        border: 1px solid rgba(255,138,54,.36);
        background: linear-gradient(145deg, rgba(255,138,54,.12), rgba(255,255,255,.035));
    }
    .image-figure { margin: 1.5rem 0; }
    .image-figure img {
        display: block; width: 100%; max-height: 440px; object-fit: cover;
        border-radius: 20px; border: 1px solid rgba(255,255,255,.13);
    }
    .image-figure figcaption { color: #aebbd0; font-size: .85rem; margin-top: .5rem; }
    .notice {
        padding: 1rem 1.2rem; border-radius: 14px; color: #ffe4c7;
        background: rgba(255,138,54,.10); border: 1px solid rgba(255,138,54,.27);
    }
    .stButton > button, [data-testid="stFormSubmitButton"] > button,
    [data-testid="stDownloadButton"] > button {
        border: 0; border-radius: 12px; font-weight: 800;
        color: #17120e; background: linear-gradient(90deg, #ff9f56, #ff7b32);
    }
    .stButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {
        color: #17120e; border: 0; box-shadow: 0 5px 18px rgba(255,138,54,.22);
    }
    div[data-testid="stTextInput"] input, div[data-testid="stTextArea"] textarea,
    div[data-testid="stNumberInput"] input, div[data-baseweb="select"] > div {
        color: #111827; background: #f8fafc;
    }
    div[data-baseweb="select"] span, div[data-baseweb="select"] input { color: #111827; }
    [data-testid="stMetric"] {
        background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.10);
        border-radius: 14px; padding: 1rem;
    }
    [data-testid="stMetricLabel"], [data-testid="stMetricValue"] { color: #f8fafc; }
    hr { border-color: rgba(255,255,255,.14); }
    @media (max-width: 640px) {
        .block-container { padding: .8rem 1rem; }
        .hero { border-radius: 20px; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

PUBLIC_PAGES = [
    "Home",
    "About",
    "Programme",
    "Camp Experience",
    "Register",
    "Contact",
]


def _admin_route() -> bool:
    """Keep administration out of public navigation; password remains required."""
    return st.query_params.get("admin") == "1"


def _navigate(page: str) -> None:
    st.session_state["page"] = page
    st.session_state["public_navigation"] = page


def _return_home() -> None:
    st.session_state.pop("registration_id", None)
    st.session_state.pop("registration_venue", None)
    _navigate("Home")


def _card(title: str, description: str, icon: str = "✦") -> None:
    st.markdown(
        f'<div class="section-card"><h3>{icon} {title}</h3><p>{description}</p></div>',
        unsafe_allow_html=True,
    )


def _venue_cards() -> None:
    first, second = st.columns(2)
    for column, venue in zip((first, second), CAMP_VENUES.values()):
        with column:
            st.markdown(
                f"""
                <div class="venue-card">
                  <p class="eyebrow">Five-day camp</p>
                  <h3>{venue["name"]}</h3>
                  <p>🗓️ {venue["dates"]}</p>
                  <p>📍 {venue["location"]}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )


def _hero() -> None:
    copy, image = st.columns([1.25, 0.75])
    with copy:
        st.markdown(
            f"""
            <section class="hero">
              <div class="eyebrow">Discover · Create · Connect · Innovate</div>
              <h1>STEM ACADEMY<br><span class="accent">BOOTCAMP 2027</span></h1>
              <p><strong>{EVENT_TAGLINE}</strong></p>
              <p>A holiday technology and innovation experience where students explore new tools,
              build projects, collaborate, and discover their potential.</p>
            </section>
            """,
            unsafe_allow_html=True,
        )
    with image:
        st.markdown(
            f"""
            <figure class="image-figure">
              <img src="{HERO_IMAGE_URL}" alt="Students using a computer in a classroom in Ghana"
                   loading="lazy">
              <figcaption>Illustrative photo: students using a computer in Ghana · CC0</figcaption>
            </figure>
            """,
            unsafe_allow_html=True,
        )


def home_page() -> None:
    _hero()
    left, right = st.columns([1.2, 1])
    with left:
        st.subheader("A place to explore what you can create")
        st.write(
            "Learn practical technology skills, experiment with ideas, work with a team, "
            "and share what you build. The bootcamp brings hands-on learning and camp "
            "community together."
        )
        st.button(
            "Register for the bootcamp →",
            key="home_register",
            on_click=_navigate,
            args=("Register",),
        )
    with right:
        st.markdown(
            '<div class="section-card"><p class="eyebrow">The experience</p>'
            "<h3>Learn by doing.</h3><p>Explore AI, robotics, coding, digital creativity "
            "and project development in a collaborative setting.</p>"
            "<p><strong>All students attend the full STEM programme.</strong></p></div>",
            unsafe_allow_html=True,
        )

    st.markdown("## Choose your camp location")
    _venue_cards()
    st.markdown("## Why join?")
    cols = st.columns(3)
    for col, info in zip(
        cols,
        [
            ("Build practical skills", "Try technology through guided activities and projects.", "🧠"),
            ("Make and share", "Bring ideas to life and present your work with your team.", "🛠️"),
            ("Find your people", "Meet students, collaborate, and make new connections.", "🤝"),
        ],
    ):
        with col:
            _card(*info)
    st.markdown(
        f'<p class="notice">Questions? Call or WhatsApp <strong>{CONTACT_NUMBER}</strong>.</p>',
        unsafe_allow_html=True,
    )


def about_page() -> None:
    st.title("About the Bootcamp")
    st.markdown(
        f'<p class="eyebrow">{EVENT_NAME}</p>'
        "<h2>Technology skills for a changing world</h2>",
        unsafe_allow_html=True,
    )
    st.write(
        "Computers and artificial intelligence are becoming part of work across many "
        "fields. The STEM Bootcamp gives students a chance to explore practical technology "
        "skills, experiment with innovation, and practise abilities that may receive less "
        "attention in a regular classroom."
    )
    st.write(
        "Participants will learn, practise, build projects, collaborate in groups, and "
        "connect with people from different disciplines. It is more than lectures and "
        "assignments: it is a chance to discover, create, connect, and innovate."
    )
    st.info("The bootcamp offers learning and project experience; it does not guarantee employment or professional qualifications.")
    _venue_cards()


def programme_page() -> None:
    st.title("The Programme")
    st.write("Every registered student attends the full STEM programme. There is no session selection during registration.")
    for start in range(0, len(PROGRAMME), 2):
        cols = st.columns(2)
        for col, item in zip(cols, PROGRAMME[start : start + 2]):
            with col:
                _card(item["title"], item["description"], item["icon"])


def experience_page() -> None:
    st.title("More than technology")
    st.write(
        "Camp is a chance to learn together and enjoy time together. The final activity "
        "schedule will be shared by organizers."
    )
    cols = st.columns(3)
    for col, info in zip(
        cols,
        [
            ("Team challenges", "Work together, test ideas, and solve problems.", "🧩"),
            ("Campfire & talent", "Share a talent, enjoy a campfire, and celebrate creativity.", "🔥"),
            ("New connections", "Meet students from other schools and make new friends.", "🌍"),
            ("Games & recreation", "Make time for movement, play, and relaxation.", "⚽"),
            ("Project collaboration", "Exchange ideas and learn from other teams.", "💡"),
            ("Student exchange", "Build connections that continue beyond camp.", "🤝"),
        ],
    ):
        with col:
            _card(*info)
    st.markdown(
        f"""
        <figure class="image-figure">
          <img src="{LAB_IMAGE_URL}" alt="Students working in a school computer lab in Tanzania"
               loading="lazy">
          <figcaption>Illustrative photo: students at a computer lab in Tanzania · CC0</figcaption>
        </figure>
        """,
        unsafe_allow_html=True,
    )


def contact_page() -> None:
    st.title("Contact STEM Academy")
    st.markdown(
        f'<div class="section-card"><p class="eyebrow">Empowering the Next Generation Through Technology</p>'
        f"<h2>We’re happy to help.</h2><p>Registration and inquiries: "
        f"<strong>{CONTACT_NUMBER}</strong></p></div>",
        unsafe_allow_html=True,
    )
    st.write("Call or WhatsApp the registration and inquiries number for event questions.")


def _selected_venue(venue_key: str) -> dict:
    return CAMP_VENUES[venue_key]


def _configured_fee(venue_key: str) -> float | None:
    try:
        fee = st.secrets.get("fees", {}).get(venue_key)
        return float(fee) if fee not in (None, "") else None
    except StreamlitSecretNotFoundError:
        return None
    except (TypeError, ValueError):
        st.error(f"The configured fee for {CAMP_VENUES[venue_key]['name']} must be a number.")
        return None


def _show_payment_instructions(venue_key: str) -> None:
    fee = _configured_fee(venue_key)
    if fee is None:
        st.info("The registration fee for this venue has not yet been confirmed by the organizers.")
    else:
        st.info(f"Configured fee for this venue: UGX {fee:,.0f}")
    st.markdown(
        f'<div class="notice"><strong>Payment code:</strong> {PAYMENT_CODE}<br>'
        f'<strong>Recipient:</strong> {PAYMENT_RECIPIENT}<br>'
        "The official payment method and remaining instructions are to be confirmed by the organizers. "
        "Registration is not payment confirmation.</div>",
        unsafe_allow_html=True,
    )


def _payment_submission(registration_id: str) -> None:
    st.markdown("### Submit payment details")
    st.caption("Only submit these details after making a payment. A transaction reference never confirms payment automatically.")
    with st.form("payment_details_form", clear_on_submit=True):
        reference = st.text_input("Payment transaction/reference ID")
        amount = st.number_input("Amount paid (UGX)", min_value=0, step=1000)
        method = st.text_input("Payment method (if applicable)")
        submit_payment = st.form_submit_button("Submit payment details")
    if submit_payment:
        payment_data = {"reference": reference, "amount": amount, "method": method}
        errors = validate_payment(payment_data)
        if errors:
            for error in errors:
                st.error(error)
            return
        try:
            update_payment(registration_id, payment_data)
        except GoogleSheetsError as exc:
            st.error(f"Could not save your payment details: {exc}")
            return
        st.success("Payment details received and marked Pending Verification.")


def register_page() -> None:
    st.title("Register for STEM Bootcamp 2027")
    st.write("Complete the form to reserve a place at one camp venue.")

    existing_registration_id = st.session_state.get("registration_id")
    if existing_registration_id:
        venue_key = st.session_state["registration_venue"]
        venue = _selected_venue(venue_key)
        st.success(f"Registration received. Your registration ID is **{existing_registration_id}**.")
        st.write(f"**Venue:** {venue['name']}  ·  **Dates:** {venue['dates']}")
        _show_payment_instructions(venue_key)
        _payment_submission(existing_registration_id)
        st.button(
            "Return to Home",
            key="confirmation_home",
            on_click=_return_home,
        )
        return

    venue_key = st.selectbox(
        "Choose one camp venue",
        list(CAMP_VENUES.keys()),
        format_func=lambda key: CAMP_VENUES[key]["name"],
        key="registration_venue_select",
    )
    venue = _selected_venue(venue_key)
    st.markdown(f'<p class="notice">🗓️ {venue["dates"]} · 📍 {venue["location"]}</p>', unsafe_allow_html=True)
    fee = _configured_fee(venue_key)
    if fee is None:
        st.caption("Venue fee: to be confirmed by organizers.")
    else:
        st.caption(f"Venue fee: UGX {fee:,.0f}")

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
    submitted = st.button("Submit registration", key="submit_registration")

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
            st.warning("A registration already exists for this email address. Contact the organizers if you need help.")
            return
        registration_id = add_registration(data)
    except GoogleSheetsError as exc:
        st.error(f"Registration could not be saved. Please try again later. Details: {exc}")
        return

    st.session_state["registration_id"] = registration_id
    st.session_state["registration_venue"] = venue_key
    st.rerun()


def _login_admin() -> bool:
    try:
        configured_password = str(st.secrets.get("admin_password", ""))
    except StreamlitSecretNotFoundError:
        configured_password = ""
    if not configured_password:
        st.error("Admin access is not configured. Set admin_password in Streamlit secrets.")
        return False
    if not st.session_state.get("admin_authenticated", False):
        st.title("Administrator access")
        with st.form("admin_login"):
            password = st.text_input("Admin password", type="password")
            login = st.form_submit_button("Sign in")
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
    if st.button("Log out"):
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
            st.caption(f"{venue['dates']} | Confirmed payments: {int(venue_df['Payment Status'].eq('Confirmed').sum())} | "
                       f"Pending: {int(venue_df['Payment Status'].eq('Pending Verification').sum())}")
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

    if "page" not in st.session_state:
        st.session_state["page"] = "Home"
    selected = st.radio(
        "Main navigation",
        PUBLIC_PAGES,
        horizontal=True,
        label_visibility="collapsed",
        key="public_navigation",
        on_change=lambda: st.session_state.update(page=st.session_state["public_navigation"]),
    )
    if selected == "Home":
        home_page()
    elif selected == "About":
        about_page()
    elif selected == "Programme":
        programme_page()
    elif selected == "Camp Experience":
        experience_page()
    elif selected == "Register":
        register_page()
    elif selected == "Contact":
        contact_page()
    st.markdown("---")
    st.caption(f"© {datetime.now().year} STEM Academy · {EVENT_TAGLINE}")


if __name__ == "__main__":
    main()
