"""
Candidate Detail page — full profile with scores, justifications, flags, and questions.
"""

import streamlit as st
import httpx
import plotly.graph_objects as go

st.set_page_config(page_title="Candidate Detail — HireIQ", page_icon="", layout="wide")

API_URL = st.session_state.get("api_url", "http://localhost:8000")

DIMENSION_LABELS = {
    "technical_depth": "Technical Depth",
    "project_complexity": "Project Complexity",
    "stack_alignment": "Stack Alignment",
    "production_experience": "Production Experience",
    "learning_velocity": "Learning Velocity",
    "documentation_quality": "Documentation Quality",
    "domain_relevance": "Domain Relevance",
    "communication_clarity": "Communication Clarity",
}


def create_radar_chart(dimensions: dict, name: str) -> go.Figure:
    """Create a polished radar chart for 8 scoring dimensions."""
    labels = [DIMENSION_LABELS.get(k, k) for k in dimensions.keys()]
    values = list(dimensions.values())
    # Close the polygon
    values.append(values[0])
    labels.append(labels[0])

    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=values,
        theta=labels,
        fill='toself',
        fillcolor='rgba(99, 102, 241, 0.15)',
        line=dict(color='#6366f1', width=2.5),
        name=name,
    ))
    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 10],
                tickfont=dict(color='#64748b', size=10),
                gridcolor='rgba(255, 255, 255, 0.06)',
            ),
            angularaxis=dict(
                gridcolor='rgba(255, 255, 255, 0.08)',
                tickfont=dict(size=11, color='#94a3b8'),
            ),
            bgcolor='rgba(0,0,0,0)',
        ),
        showlegend=False,
        margin=dict(l=80, r=80, t=30, b=30),
        height=420,
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
    )
    return fig


def score_color(score: float) -> str:
    if score >= 7.0:
        return "#22c55e"
    elif score >= 5.0:
        return "#f59e0b"
    return "#ef4444"


# --- Header ---
st.markdown("## Candidate Detail")
st.markdown("---")

candidate_id = st.text_input(
    "Candidate ID",
    value=st.session_state.get("selected_candidate_id", ""),
    placeholder="Enter or paste a candidate ID",
)

if candidate_id:
    try:
        response = httpx.get(f"{API_URL}/api/v1/candidate/{candidate_id}", timeout=30.0)

        if response.status_code == 200:
            c = response.json()

            # --- Profile Header ---
            col_info, col_score = st.columns([3, 1])
            with col_info:
                st.markdown(f"### {c.get('name', 'Unknown')}")
                info_parts = []
                if c.get("email"):
                    info_parts.append(c["email"])
                if c.get("phone"):
                    info_parts.append(c["phone"])
                if c.get("location"):
                    info_parts.append(c["location"])
                if info_parts:
                    st.caption(" · ".join(info_parts))

            with col_score:
                score = c.get("overall_score")
                if score:
                    color = score_color(score)
                    st.markdown(
                        f"<div style='text-align: right;'>"
                        f"<span style='font-size: 2.5rem; font-weight: 700; color: {color};'>{score:.1f}</span>"
                        f"<span style='font-size: 1rem; color: #64748b;'>/10</span><br>"
                        f"<span style='font-size: 0.85rem; color: #94a3b8;'>Rank #{c.get('rank', '—')}</span>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )

            st.markdown("---")

            # --- Tabs ---
            tab_scores, tab_flags, tab_questions = st.tabs(["Scores & Growth", "Adversarial Analysis", "Interview Questions"])

            # ========== TAB: Scores ==========
            with tab_scores:
                scores = c.get("scores")
                if scores:
                    col_radar, col_breakdown = st.columns([1, 1])

                    with col_radar:
                        st.markdown("##### Skill Depth Radar")
                        dims = {k: scores.get(k, 0) for k in DIMENSION_LABELS}
                        fig = create_radar_chart(dims, c.get("name", ""))
                        st.plotly_chart(fig, use_container_width=True)

                    with col_breakdown:
                        st.markdown("##### Dimension Breakdown")
                        for dim_key, dim_label in DIMENSION_LABELS.items():
                            dim_score = scores.get(dim_key, 0)
                            color = score_color(dim_score)
                            st.markdown(
                                f"**{dim_label}** "
                                f"<span style='color: {color}; font-weight: 700;'>{dim_score:.1f}/10</span>",
                                unsafe_allow_html=True,
                            )
                            st.progress(dim_score / 10.0)

                    # Justifications
                    st.markdown("---")
                    st.markdown("##### Score Justifications")
                    justifications = scores.get("score_justifications", {})
                    for dim_key, justification in justifications.items():
                        label = DIMENSION_LABELS.get(dim_key, dim_key.replace("_", " ").title())
                        with st.expander(label, expanded=False):
                            st.markdown(justification)

                    # Growth Trajectory
                    growth = scores.get("growth_trajectory", {})
                    if growth:
                        st.markdown("---")
                        st.markdown("##### Growth Trajectory")

                        trajectory = growth.get("trajectory", "unknown")
                        velocity = growth.get("velocity_score", 0)

                        col_g1, col_g2 = st.columns(2)
                        with col_g1:
                            st.metric("Trajectory", trajectory.title())
                        with col_g2:
                            st.metric("Velocity Score", f"{velocity:.1f}/10")

                        if growth.get("growth_summary"):
                            st.info(growth["growth_summary"])

                        transitions = growth.get("key_transitions", [])
                        if transitions:
                            st.markdown("**Key Transitions**")
                            for t in transitions:
                                st.markdown(
                                    f"- **{t.get('from', '?')}** → **{t.get('to', '?')}** "
                                    f"({t.get('timeframe', '')}): {t.get('significance', '')}"
                                )
                else:
                    st.info("Scores not available. Run the screening pipeline first.")

            # ========== TAB: Adversarial ==========
            with tab_flags:
                flags = c.get("adversarial_flags", {})
                if flags:
                    col_a1, col_a2, col_a3 = st.columns(3)
                    with col_a1:
                        auth = flags.get("overall_authenticity", 1.0)
                        st.metric("Authenticity", f"{auth:.0%}")
                    with col_a2:
                        ai_score = flags.get("ai_generation_score", 0.0)
                        st.metric("AI Content Risk", f"{ai_score:.0%}")
                    with col_a3:
                        risk = flags.get("risk_level", "low")
                        st.metric("Risk Level", risk.upper())

                    flagged_skills = flags.get("flagged_skills", [])
                    if flagged_skills:
                        st.markdown("---")
                        st.warning(f"**Flagged Skills** (unvalidated by project evidence): {', '.join(flagged_skills)}")

                    stuffing_flags = flags.get("keyword_stuffing_flags", [])
                    if stuffing_flags:
                        st.markdown("**Inconsistencies Found**")
                        for flag in stuffing_flags:
                            if isinstance(flag, dict):
                                st.markdown(
                                    f"- **{flag.get('claimed_skill', '?')}**: "
                                    f"{flag.get('issue', 'No details')} "
                                    f"(Confidence: {flag.get('confidence', 0):.0%})"
                                )
                else:
                    st.info("No adversarial analysis available.")

            # ========== TAB: Questions ==========
            with tab_questions:
                questions = c.get("interview_questions", [])
                if questions:
                    for q in questions:
                        q_type = "Technical" if q.get("question_type") == "technical" else "Situational"
                        with st.expander(f"[{q_type}] Q{q.get('question_order', '?')}: {q['question_text'][:80]}...", expanded=False):
                            st.markdown(f"**{q['question_text']}**")
                            st.caption(f"Tests: {q.get('target_dimension', '').replace('_', ' ').title()}")

                            criteria = q.get("evaluation_criteria", {})
                            if criteria.get("strong_answer_includes"):
                                st.markdown("**Strong answer includes:**")
                                for a in criteria["strong_answer_includes"]:
                                    st.markdown(f"- {a}")
                            if criteria.get("red_flags"):
                                st.markdown("**Red flags:**")
                                for rf in criteria["red_flags"]:
                                    st.markdown(f"- {rf}")
                else:
                    st.info("No interview questions generated for this candidate yet.")

        elif response.status_code == 404:
            st.warning("Candidate not found.")
        else:
            st.error(f"API Error: {response.text}")

    except httpx.ConnectError:
        st.error("Cannot connect to API.")
    except Exception as e:
        st.error(f"Error: {str(e)}")
else:
    st.info("Enter a Candidate ID or click 'View' from the Dashboard.")
