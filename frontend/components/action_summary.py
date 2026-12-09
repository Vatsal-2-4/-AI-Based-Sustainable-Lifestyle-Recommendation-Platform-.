"""Plain-language summary and optional ranking details for an action."""

import streamlit as st


def render_action_summary(action):
    st.subheader(action["title"])
    st.write(action["description"])
    st.write("**Why it fits:** " + " · ".join(action["matched_habits"]))
    st.write(f"**What it takes:** {action['difficulty']}/5 effort · {action['cost_tier'].title()} cost")


def render_ranking_details(action, rank):
    st.write(f"**Profile match:** {action['relevance_score']:.0%} · Rank {rank}")
    st.caption(f"Text similarity: {action['similarity']:.0%} · Category fit: {action['category_fit']:.0%} · Qualitative impact tier: {action['impact_tier'].title()}")
    st.write("The ranking combines TF-IDF and cosine similarity with category fit, effort, impact tier, and cost. The score describes profile fit. It does not estimate emissions savings or model confidence.")
    st.markdown(f"Source: [{action['source_name']}]({action['source_url']})")
