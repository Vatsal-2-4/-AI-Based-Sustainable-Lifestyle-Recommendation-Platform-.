"""Shared navigation for the first profile, estimate, and action."""

import streamlit as st


STEPS = (
    ("Questionnaire", "Complete your profile"),
    ("Carbon footprint", "Save a footprint estimate"),
    ("Recommendations", "Pick an action"),
)


def completed_steps():
    return (
        bool(st.session_state.get("questionnaire_saved")),
        bool(st.session_state.get("latest_footprint_record_id")),
        bool(st.session_state.get("goals")),
    )


def next_step():
    for step, complete in zip(STEPS, completed_steps()):
        if not complete:
            return step
    return "Progress tracking", "View your goals"


def navigate(page):
    st.session_state.page = page
    st.session_state.nav = page


def next_step_button(key):
    page, label = next_step()
    st.button(label, key=key, type="primary", on_click=navigate, args=(page,))
