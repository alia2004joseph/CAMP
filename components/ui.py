"""Reusable presentation components for the CAMP Showcase and Registration pages."""

from html import escape
from pathlib import Path
from typing import Callable

import streamlit as st

from utils.constants import (
    CAMP_ACTIVITIES_GROUPS,
    CAMP_VENUES,
    CODE_BUDDY_PILLARS,
    CONTACT_NUMBER,
    EVENT_TAGLINE,
    PAYMENT_CODE,
    PAYMENT_RECIPIENT,
    PROGRAMME,
    REGISTRATION_FEE_UGX,
    SECONDARY_CONTACT_NUMBER,
    WHY_ATTEND,
)
from utils.reports import format_eat_timestamp

CSS_PATH = Path(__file__).resolve().parents[1] / "styles" / "styles.css"


def _render_html(markup: str) -> None:
    """Strip indentation and blank lines so CommonMark never treats HTML as code blocks."""
    cleaned = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)


def _format_ug_phone(raw: str) -> str:
    digits = raw.strip()
    if len(digits) == 10 and digits.startswith("0"):
        return f"+256 {digits[1:4]} {digits[4:7]} {digits[7:]}"
    return digits


def load_styles() -> None:
    css = CSS_PATH.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def topbar() -> None:
    _render_html(
        """
        <div class="stem-topline">
          <div class="stem-brand">
            <div class="stem-mark" aria-hidden="true">✦</div>
            <div>STEM ACADEMY
              <small>DISCOVER · CREATE · CONNECT · INNOVATE</small>
            </div>
          </div>
          <div class="stem-topline-meta">STEM Bootcamp · January 2027</div>
        </div>
        """
    )


def hero(poster_path: str, navigate_to_register: Callable[[str], None]) -> None:
    kitovu = CAMP_VENUES["kitovu"]
    nagalama = CAMP_VENUES["nagalama"]
    copy_column, image_column = st.columns([1.15, 0.85], gap="large")
    with copy_column:
        _render_html(
            f"""
            <section class="stem-hero-copy">
              <div class="stem-kicker">STEM Academy · January 2027 · Uganda</div>
              <h1>STEM BOOTCAMP <span class="stem-highlight">2027</span></h1>
              <p class="stem-hero-lead">
                Discover, create, connect, and innovate through a five-day hands-on technology
                and innovation camp—combining robotics, coding, AI, mentorship, and 20+ camp games.
              </p>
              <div class="stem-hero-fee-row">
                <span class="stem-hero-fee">UGX {REGISTRATION_FEE_UGX:,.0f}</span>
                <span class="stem-hero-fee-note">Full 5-day bootcamp · Virtual &amp; Physical sessions</span>
              </div>
              <div class="stem-hero-venues">
                <div class="stem-hero-venue">
                  <strong>{escape(kitovu["name"])}</strong>
                  <span>{escape(kitovu["dates"])}</span>
                </div>
                <div class="stem-hero-venue">
                  <strong>{escape(nagalama["name"])}</strong>
                  <span>{escape(nagalama["dates"])}</span>
                </div>
              </div>
            </section>
            """
        )
        primary_col, secondary_col = st.columns(2, gap="small")
        with primary_col:
            st.button(
                "Register Now →",
                key="hero_register_now",
                on_click=navigate_to_register,
                args=("New Registration",),
                use_container_width=True,
            )
        with secondary_col:
            st.button(
                "Check Status / Pay",
                key="hero_check_status",
                on_click=navigate_to_register,
                args=("Check Status / Submit Payment",),
                use_container_width=True,
            )
    with image_column:
        st.image(
            poster_path,
            caption="Official STEM Bootcamp 2027 Registration Flyer · UGX 150,000",
            use_container_width=True,
        )


def section_heading(kicker: str, title: str, intro: str = "") -> None:
    intro_html = f'<p class="stem-section-intro">{escape(intro)}</p>' if intro else ""
    _render_html(
        f"""
        <div class="stem-section">
          <div class="stem-kicker">{escape(kicker)}</div>
          <h2>{escape(title)}</h2>
          {intro_html}
        </div>
        """
    )


def why_attend_and_venues() -> None:
    why_col, venues_col = st.columns([1.05, 0.95], gap="large")
    with why_col:
        items_html = "".join(
            f'<li class="stem-why-item">'
            f'<div class="stem-why-check" aria-hidden="true">✓</div>'
            f'<div class="stem-why-text"><strong>{escape(item["title"])}</strong>'
            f'<span>{escape(item["detail"])}</span></div>'
            f"</li>"
            for item in WHY_ATTEND
        )
        _render_html(f'<ul class="stem-why-list">{items_html}</ul>')
    with venues_col:
        for venue in CAMP_VENUES.values():
            _render_html(
                f"""
                <div class="stem-card stem-venue-card">
                  <div class="stem-meta-line">{escape(venue["location"])} · {escape(venue["format"])}</div>
                  <h3>{escape(venue["name"])}</h3>
                  <div class="stem-venue-date">{escape(venue["dates"])}</div>
                  <p>Registration fee: <strong class="stem-mono">UGX {REGISTRATION_FEE_UGX:,.0f}</strong> ·
                  Optional Makerere University group transport available.</p>
                </div>
                """
            )


def programme_showcase(curriculum_poster_path: str) -> None:
    tracks_col, poster_col = st.columns([1.25, 0.85], gap="large")
    with tracks_col:
        cards_html = "".join(
            f'<article class="stem-track-card tone-{escape(item["tone"])}">'
            f'<div class="stem-track-num">{escape(item["index"])}</div>'
            f'<h4>{escape(item["title"])}</h4>'
            f'<p>{escape(item["description"])}</p>'
            f"</article>"
            for item in PROGRAMME
        )
        _render_html(f'<div class="stem-track-grid">{cards_html}</div>')
    with poster_col:
        st.image(
            curriculum_poster_path,
            caption="What Students Will Learn — Kitovu (4–8 Jan) & Nagalama (11–15 Jan 2027)",
            use_container_width=True,
        )


def code_buddy_showcase(code_buddy_path: str) -> None:
    image_col, copy_col = st.columns([0.88, 1.12], gap="large")
    with image_col:
        st.image(
            code_buddy_path,
            caption="Code Buddy · STEM Academy & Inter-University Mentorship Forum",
            use_container_width=True,
        )
    with copy_col:
        pillars_html = "".join(
            f'<div class="stem-buddy-card">'
            f'<span>{escape(pillar["step"])}</span>'
            f'<h4>{escape(pillar["title"])}</h4>'
            f'<p>{escape(pillar["description"])}</p>'
            f"</div>"
            for pillar in CODE_BUDDY_PILLARS
        )
        _render_html(
            f"""
            <div class="stem-card">
              <div class="stem-meta-line">Mentorship Model · Code Buddy</div>
              <h3>Do you have a Code Buddy?</h3>
              <p>
                Students learn how to code and build hardware in small teams of six.
                Sessions open with unplugged icebreakers, continue through mentored step-by-step
                project work, and conclude with live &ldquo;show and tell&rdquo; presentations.
              </p>
              <div class="stem-buddy-grid">{pillars_html}</div>
            </div>
            """
        )


def camp_activities_showcase(activities_poster_path: str) -> None:
    list_col, poster_col = st.columns([1.15, 0.85], gap="large")
    with list_col:
        groups_html = "".join(
            f'<div class="stem-activity-group">'
            f'<h4>{escape(group["category"])}</h4>'
            f'<p>{escape(" · ".join(group["items"]))}</p>'
            f"</div>"
            for group in CAMP_ACTIVITIES_GROUPS
        )
        _render_html(
            f"""
            <section class="stem-activities-band">
              <div class="stem-kicker">Play · Connect · Build Together</div>
              <h3>20+ Camp Activities &amp; Outdoor Games</h3>
              <p>
                Beyond coding and robotics labs, campers compete in relays, team sports,
                strategy games, evening campfires, and Open Day talent showcases.
              </p>
              <div class="stem-activity-groups">{groups_html}</div>
            </section>
            """
        )
    with poster_col:
        st.image(
            activities_poster_path,
            caption="Camp Activities List — Together We Learn. Together We Grow.",
            use_container_width=True,
        )


def registration_pathways(navigate_to_register: Callable[[str], None]) -> None:
    first, second = st.columns(2, gap="large")
    with first:
        _render_html(
            """
            <div class="stem-card stem-pathway">
              <div class="stem-meta-line">Step 01 · Enrollment</div>
              <h3>New participant?</h3>
              <p>Choose your January 2027 venue, register once, and save your unique Registration ID.</p>
            </div>
            """
        )
        st.button(
            "Go to New Registration →",
            key="stem_new_registration",
            on_click=navigate_to_register,
            args=("New Registration",),
            use_container_width=True,
        )
    with second:
        _render_html(
            """
            <div class="stem-card stem-pathway">
              <div class="stem-meta-line">Step 02 · Payment &amp; Verification</div>
              <h3>Already registered?</h3>
              <p>Enter your registered email to submit payment details or check your status.</p>
            </div>
            """
        )
        st.button(
            "Check Status / Submit Payment →",
            key="stem_existing_registration",
            on_click=navigate_to_register,
            args=("Check Status / Submit Payment",),
            use_container_width=True,
        )


def footer(open_admin: Callable[[], None] | None = None, copyright_text: str = "") -> None:
    primary_phone = escape(_format_ug_phone(CONTACT_NUMBER))
    secondary_phone = escape(_format_ug_phone(SECONDARY_CONTACT_NUMBER))
    _render_html(
        f"""
        <footer class="stem-footer">
          <div class="stem-footer-brand">
            <strong>STEM ACADEMY</strong>
            <span>{escape(EVENT_TAGLINE)}</span>
          </div>
          <div class="stem-footer-meta">
            <span class="stem-mono">{primary_phone} · {secondary_phone}</span>
            <span aria-hidden="true">·</span>
            <span>Pay code <strong class="stem-mono">{escape(PAYMENT_CODE)}</strong> ({escape(PAYMENT_RECIPIENT)})</span>
          </div>
        </footer>
        """
    )
    if open_admin is not None or copyright_text:
        copy_col, admin_col = st.columns([5, 1], gap="small")
        with copy_col:
            if copyright_text:
                st.caption(copyright_text)
        with admin_col:
            if open_admin is not None:
                _render_html('<span class="stem-admin-trigger-marker" aria-hidden="true"></span>')
                st.button(
                    "Admin",
                    key="footer_admin_access",
                    on_click=open_admin,
                    use_container_width=True,
                )


def _payment_status_class(status: str) -> str:
    normalized = status.strip().casefold()
    if normalized == "confirmed":
        return "status-confirmed"
    if normalized == "pending verification":
        return "status-pending"
    if normalized == "rejected":
        return "status-rejected"
    return "status-unpaid"


def registrations_table(df, empty_message: str = "No registration records to display.") -> None:
    """Render a scannable, mobile-scrollable registration table with EAT timestamps and status tags."""
    if df is None or df.empty:
        _render_html(f'<div class="stem-table-empty">{escape(empty_message)}</div>')
        return

    rows_html: list[str] = []
    for _, row in df.iterrows():
        registered_eat = format_eat_timestamp(row.get("Timestamp", ""))
        reg_id = str(row.get("Registration ID", "")).strip() or "—"
        full_name = str(row.get("Full Name", "")).strip() or "—"
        email = str(row.get("Email", "")).strip() or "—"
        school = str(row.get("School", "")).strip() or "—"
        student_class = str(row.get("Class", "")).strip()
        venue = str(row.get("Camp Venue", "")).strip() or "—"
        dates = str(row.get("Camp Dates", "")).strip()

        logistics_parts: list[str] = []
        if str(row.get("Transport from Makerere", "")).strip() == "Yes":
            logistics_parts.append("Makerere bus")
        if str(row.get("Project Showcase", "")).strip() == "Yes":
            project_name = str(row.get("Project Name", "")).strip()
            team_size = str(row.get("Project Team Size", "")).strip()
            project_label = f"Project: {project_name}" if project_name else "Project showcase"
            if team_size:
                project_label = f"{project_label} ({team_size})"
            logistics_parts.append(project_label)
        if str(row.get("Volunteer Interest", "")).strip() == "Yes":
            roles = str(row.get("Volunteer Roles", "")).strip()
            logistics_parts.append(f"Volunteer: {roles}" if roles else "Volunteer")
        logistics_main = logistics_parts[0] if logistics_parts else "Standard attendee"
        logistics_sub = " · ".join(logistics_parts[1:]) if len(logistics_parts) > 1 else ""

        payment_status = str(row.get("Payment Status", "")).strip() or "Not Paid"
        status_cls = _payment_status_class(payment_status)
        amount_raw = str(row.get("Payment Amount", "")).strip()
        method = str(row.get("Payment Method", "")).strip()
        ref = str(row.get("Payment Reference", "")).strip()
        payment_sub = ""
        if amount_raw:
            try:
                amount_fmt = f"UGX {int(float(amount_raw)):,}"
            except ValueError:
                amount_fmt = f"UGX {amount_raw}"
            payment_sub = f"{amount_fmt} · {method}" if method else amount_fmt

        rows_html.append(
            "<tr>"
            f'<td><span class="stem-cell-main">{escape(registered_eat)}</span>'
            f'<span class="stem-cell-mono">{escape(reg_id)}</span></td>'
            f'<td><span class="stem-cell-main">{escape(full_name)}</span>'
            f'<span class="stem-cell-sub">{escape(email)}</span></td>'
            f'<td><span class="stem-cell-main">{escape(school)}</span>'
            + (f'<span class="stem-cell-sub">{escape(student_class)}</span>' if student_class else "")
            + "</td>"
            f'<td><span class="stem-cell-main">{escape(venue)}</span>'
            + (f'<span class="stem-cell-sub">{escape(dates)}</span>' if dates else "")
            + "</td>"
            f'<td><span class="stem-cell-main">{escape(logistics_main)}</span>'
            + (f'<span class="stem-cell-sub">{escape(logistics_sub)}</span>' if logistics_sub else "")
            + "</td>"
            f'<td><span class="stem-status-tag {status_cls}">{escape(payment_status)}</span>'
            + (f'<span class="stem-cell-sub">{escape(payment_sub)}</span>' if payment_sub else "")
            + (f'<span class="stem-cell-mono">Ref: {escape(ref)}</span>' if ref else "")
            + "</td>"
            "</tr>"
        )

    _render_html(
        f"""
        <div class="stem-table-wrap">
          <table class="stem-admin-table">
            <thead>
              <tr>
                <th>Registered (EAT)</th>
                <th>Student</th>
                <th>School &amp; Class</th>
                <th>Camp Venue</th>
                <th>Logistics</th>
                <th>Payment</th>
              </tr>
            </thead>
            <tbody>
              {''.join(rows_html)}
            </tbody>
          </table>
        </div>
        """
    )


def venue_report_header(
    venue_name: str,
    location: str,
    dates: str,
    total_count: int,
    confirmed_count: int,
    pending_count: int,
) -> None:
    _render_html(
        f"""
        <div class="stem-venue-report-head">
          <div>
            <div class="stem-kicker">{escape(location)} · {escape(dates)}</div>
            <h3>{escape(venue_name)}</h3>
          </div>
          <div class="stem-venue-report-stats">
            <span>Total: <strong>{total_count}</strong></span>
            <span aria-hidden="true">·</span>
            <span>Confirmed: <strong>{confirmed_count}</strong></span>
            <span aria-hidden="true">·</span>
            <span>Pending: <strong>{pending_count}</strong></span>
          </div>
        </div>
        """
    )


def admin_kpi_strip(metrics: list[tuple[str, int]]) -> None:
    """Render equal-height KPI cards in a 4-across desktop / 2x2 mobile horizontal grid."""
    cards_html = "".join(
        f'<div class="stem-kpi-card">'
        f'<span class="stem-kpi-label">{escape(label)}</span>'
        f'<strong class="stem-kpi-value">{value}</strong>'
        f"</div>"
        for label, value in metrics
    )
    _render_html(f'<div class="stem-kpi-grid">{cards_html}</div>')


