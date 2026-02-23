"""
Interview Questions page — personalized questions for each candidate.
"""

import streamlit as st
import httpx

st.set_page_config(page_title="Interview Questions — HireIQ", page_icon="", layout="wide")

API_URL = st.session_state.get("api_url", "http://localhost:8000")

st.markdown("## Interview Questions")
st.markdown("AI-generated questions tailored to each candidate's weak spots — not generic templates.")

st.markdown("---")

candidate_id = st.text_input(
    "Candidate ID",
    value=st.session_state.get("selected_candidate_id", ""),
    placeholder="Enter candidate ID to view their personalized questions",
)

if candidate_id:
    try:
        response = httpx.get(f"{API_URL}/api/v1/questions/{candidate_id}", timeout=30.0)

        if response.status_code == 200:
            data = response.json()

            st.markdown(f"### Questions for **{data.get('candidate_name', 'Unknown')}**")
            st.caption(f"Total: {data.get('total_questions', 0)} questions")

            # --- Technical ---
            tech_qs = data.get("technical_questions", [])
            if tech_qs:
                st.markdown("---")
                st.markdown("#### Technical Questions")
                st.caption("These probe specific technical weak spots and unvalidated claims.")

                for q in tech_qs:
                    with st.expander(f"Q{q.get('order', '?')}: {q.get('question', '')[:100]}...", expanded=True):
                        st.markdown(f"**Question:**\n\n{q.get('question', '')}")

                        col1, col2 = st.columns(2)
                        with col1:
                            st.markdown(f"**Target Dimension:** {q.get('target_dimension', '').replace('_', ' ').title()}")
                        with col2:
                            if q.get("target_skill"):
                                st.markdown(f"**Target Skill:** {q['target_skill']}")

                        criteria = q.get("evaluation_criteria", {})
                        if criteria.get("what_it_tests"):
                            st.info(f"**What it tests:** {criteria['what_it_tests']}")

                        col_good, col_bad = st.columns(2)
                        with col_good:
                            strong = criteria.get("strong_answer_includes", [])
                            if strong:
                                st.markdown("**Strong answer includes:**")
                                for s in strong:
                                    st.markdown(f"- {s}")
                        with col_bad:
                            red_flags = criteria.get("red_flags", [])
                            if red_flags:
                                st.markdown("**Red flags:**")
                                for r in red_flags:
                                    st.markdown(f"- {r}")

                        difficulty = criteria.get("difficulty", "medium")
                        st.caption(f"Difficulty: {difficulty.title()}")

            # --- Situational ---
            sit_qs = data.get("situational_questions", [])
            if sit_qs:
                st.markdown("---")
                st.markdown("#### Situational Questions")
                st.caption("These assess judgment, leadership, and collaboration based on career stage.")

                for q in sit_qs:
                    with st.expander(f"Q{q.get('order', '?')}: {q.get('question', '')[:100]}...", expanded=True):
                        st.markdown(f"**Question:**\n\n{q.get('question', '')}")

                        criteria = q.get("evaluation_criteria", {})
                        if criteria.get("what_it_tests"):
                            st.info(f"**What it tests:** {criteria['what_it_tests']}")

                        col_good, col_bad = st.columns(2)
                        with col_good:
                            strong = criteria.get("strong_answer_includes", [])
                            if strong:
                                st.markdown("**Strong answer includes:**")
                                for s in strong:
                                    st.markdown(f"- {s}")
                        with col_bad:
                            red_flags = criteria.get("red_flags", [])
                            if red_flags:
                                st.markdown("**Red flags:**")
                                for r in red_flags:
                                    st.markdown(f"- {r}")

            if not tech_qs and not sit_qs:
                st.info("No interview questions generated yet. Run the screening pipeline first.")

        elif response.status_code == 404:
            st.warning("Candidate not found.")
        else:
            st.error(f"API Error: {response.text}")

    except httpx.ConnectError:
        st.error("Cannot connect to API.")
    except Exception as e:
        st.error(f"Error: {str(e)}")
else:
    st.info("Enter a Candidate ID to view their personalized interview questions.")
