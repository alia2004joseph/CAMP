"""Reusable presentation components for the public CAMP pages."""

from html import escape
from pathlib import Path
from typing import Callable

import streamlit as st

from utils.constants import (
    CAMP_VENUES,
    CONTACT_NUMBER,
    EVENT_TAGLINE,
    PROGRAMME,
    REGISTRATION_FEE_UGX,
)

CSS_PATH = Path(__file__).resolve().parents[1] / "styles" / "styles.css"


def load_styles() -> None:
    css = CSS_PATH.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def topbar() -> None:
    st.markdown(
        f"""
        <div class="stem-topline">
          <div class="stem-brand">
            <div class="stem-mark" aria-hidden="true">✦</div>
            <div>STEM ACADEMY
              <small>DISCOVER · CREATE · CONNECT · INNOVATE</small>
            </div>
          </div>
          <div class="stem-topline-note">STEM Bootcamp · January 2027</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def hero(image_path: str, navigate: Callable[[str], None]) -> None:
    kitovu = CAMP_VENUES["kitovu"]
    nagalama = CAMP_VENUES["nagalama"]
    copy_column, image_column = st.columns([1.15, 0.85], gap="small")
    with copy_column:
        st.markdown(
            f"""
            <section class="stem-hero-copy">
            <div class="stem-kicker">Empowering the next generation through technology</div>
            <h1>STEM<br><span class="stem-highlight">BOOTCAMP</span> 2027</h1>
            <p>Discover, create, and connect through hands-on technology,
            creative projects, and camp activities.</p>
            <div class="stem-hero-fee">UGX {REGISTRATION_FEE_UGX:,.0f}</div>
            <p><strong>{escape(kitovu["name"])}</strong> · {escape(kitovu["dates"])}<br>
            <strong>{escape(nagalama["name"])}</strong> · {escape(nagalama["dates"])}</p>
            </section>
            """,
            unsafe_allow_html=True,
        )
        st.button(
            "Register now",
            key="home_register",
            on_click=navigate,
            args=("Register",),
            use_container_width=True,
        )
    with image_column:
        st.image(image_path, use_container_width=True)


def section_heading(kicker: str, title: str, intro: str = "") -> None:
    st.markdown(
        f"""
        <div class="stem-section">
          <div class="stem-kicker">{escape(kicker)}</div>
          <h2>{escape(title)}</h2>
          <div class="stem-section-intro">{escape(intro)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def venue_cards() -> None:
    columns = st.columns(2, gap="large")
    for column, venue in zip(columns, CAMP_VENUES.values()):
        with column:
            st.markdown(
                f"""
                <div class="stem-card">
                  <div class="stem-date">{escape(venue["location"])} venue · Five days</div>
                  <h3>{escape(venue["name"])}</h3>
                  <div class="stem-venue-date">{escape(venue["dates"])}</div>
                  <p>Registration fee: UGX {REGISTRATION_FEE_UGX:,.0f}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )


def programme_cards() -> None:
    columns = st.columns(2, gap="medium")
    for index, item in enumerate(PROGRAMME):
        with columns[index % len(columns)]:
            st.markdown(
                f"""
                <div class="stem-card">
                  <div class="stem-icon">{escape(item["icon"])}</div>
                  <h3>{escape(item["title"])}</h3>
                  <p>{escape(item["description"])}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )


def camp_experience() -> None:
    activities = (
        "Team challenges",
        "Games and sports",
        "Campfires",
        "Talent showcases",
        "Networking",
        "New friendships",
    )
    pills = "".join(
        f'<span class="stem-pill">{escape(activity)}</span>' for activity in activities
    )
    st.markdown(
        f"""
        <div class="stem-card dark">
          <div class="stem-kicker">Beyond the classroom</div>
          <h3>Learn together. Play together. Grow together.</h3>
          <p>Take part in camp activities, share ideas, and connect with other young innovators.</p>
          <div class="stem-pills">{pills}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def registration_pathways(navigate: Callable[[str], None]) -> None:
    first, second = st.columns(2, gap="large")
    with first:
        st.markdown(
            """
            <div class="stem-card stem-pathway">
              <div class="stem-icon">＋</div>
              <h3>New participant?</h3>
              <p>Register once and save your Registration ID for later.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.button(
            "Go to registration",
            key="stem_new_registration",
            on_click=navigate,
            args=("Register",),
            use_container_width=True,
        )
    with second:
        st.markdown(
            """
            <div class="stem-card stem-pathway">
              <div class="stem-icon">✓</div>
              <h3>Already registered?</h3>
              <p>Use your registered email and Registration ID to submit payment details or check status.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.button(
            "Payment / Status",
            key="stem_existing_registration",
            on_click=navigate,
            args=("Payment / Status",),
            use_container_width=True,
        )


def footer() -> None:
    phone = escape(CONTACT_NUMBER)
    st.markdown(
        f"""
        <div class="stem-footer">
          <div class="stem-kicker">STEM Academy · 2027</div>
          <h2>Your ideas can shape tomorrow.</h2>
          <p>For enquiries and registration support:<br>
          <strong>+256 {phone[1:4]} {phone[4:7]} {phone[7:]}</strong></p>
          <p>{escape(EVENT_TAGLINE)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
