"""
Dashboard page — ranked candidate overview for a job.
"""

import streamlit as st
import httpx

st.set_page_config(page_title="Dashboard — HireIQ", page_icon="", layout="wide")

API_URL = st.session_state.get("api_url", "http://localhost:8000")

st.markdown("## Candidate Dashboard")
st.markdown("Ranked candidates with scores, adversarial flags, and quick actions.")

st.markdown("---")

# --- Job Selection ---
job_id = st.text_input(
    "Job ID",
    value=st.session_state.get("current_job_id", ""),
    placeholder="Paste your job ID here",
)

if job_id:
    st.session_state["current_job_id"] = job_id

    try:
        response = httpx.get(f"{API_URL}/api/v1/candidates/{job_id}", timeout=30.0)

        if response.status_code == 200:
            data = response.json()
            candidates = data.get("candidates", [])

            # --- Summary Metrics ---
            total = len(candidates)
            scored = [c for c in candidates if c.get("overall_score")]
            avg_score = sum(c["overall_score"] for c in scored) / len(scored) if scored else 0
            flagged = [c for c in candidates if (c.get("adversarial_flags") or {}).get("overall_authenticity", 1.0) < 0.7]

            st.markdown(f"**{data.get('job_title', '')}** — {total} candidates")

            col_m1, col_m2, col_m3, col_m4 = st.columns(4)
            with col_m1:
                st.metric("Total", total)
            with col_m2:
                st.metric("Scored", len(scored))
            with col_m3:
                st.metric("Avg Score", f"{avg_score:.1f}" if scored else "—")
            with col_m4:
                st.metric("Flagged", len(flagged))

            st.markdown("---")

            # --- Candidate List ---
            if not candidates:
                st.info("No candidates found for this job. Upload resumes first.")
            else:
                for i, candidate in enumerate(candidates):
                    score = candidate.get("overall_score")
                    rank = candidate.get("rank")
                    name = candidate.get("name", "Unknown")
                    status = candidate.get("status", "")
                    location = candidate.get("location", "")
                    flags = candidate.get("adversarial_flags") or {}
                    auth = flags.get("overall_authenticity", 1.0)

                    # Score color
                    if score and score >= 7.0:
                        score_class = "score-high"
                    elif score and score >= 5.0:
                        score_class = "score-mid"
                    else:
                        score_class = "score-low"

                    # Build row
                    col_rank, col_name, col_score, col_status, col_auth, col_action = st.columns([0.5, 2, 1, 1, 1, 1])

                    with col_rank:
                        st.markdown(f"**#{rank}**" if rank else "—")

                    with col_name:
                        st.markdown(f"**{name}**")
                        if location:
                            st.caption(location)

                    with col_score:
                        if score:
                            color = "#22c55e" if score >= 7 else "#f59e0b" if score >= 5 else "#ef4444"
                            st.markdown(f"<span style='color: {color}; font-weight: 700; font-size: 1.1rem;'>{score:.1f}</span><span style='color: #64748b; font-size: 0.8rem;'>/10</span>", unsafe_allow_html=True)
                        else:
                            st.markdown("—")

                    with col_status:
                        status_map = {"ranked": "Ranked", "scored": "Scored", "uploaded": "Pending", "error": "Error"}
                        st.caption(status_map.get(status, status))

                    with col_auth:
                        if auth < 0.5:
                            st.markdown(f'<div class="flag-high">HIGH RISK ({auth:.0%})</div>', unsafe_allow_html=True)
                        elif auth < 0.7:
                            st.markdown(f'<div class="flag-medium">Medium ({auth:.0%})</div>', unsafe_allow_html=True)
                        else:
                            st.markdown(f"<span style='color: #22c55e;'>{auth:.0%}</span>", unsafe_allow_html=True)

                    with col_action:
                        if st.button("View", key=f"view_{candidate['id']}"):
                            st.session_state["selected_candidate_id"] = candidate["id"]
                            st.switch_page("pages/3_Candidate_Detail.py")

                    if i < len(candidates) - 1:
                        st.markdown("<hr style='border: none; border-top: 1px solid rgba(99,102,241,0.08); margin: 0.3rem 0;'>", unsafe_allow_html=True)

        elif response.status_code == 404:
            st.warning("Job not found. Double-check the Job ID.")
        else:
            st.error(f"API Error: {response.text}")

    except httpx.ConnectError:
        st.error("Cannot connect to API. Check that the backend is running.")
    except Exception as e:
        st.error(f"Error: {str(e)}")
else:
    st.info("Enter a Job ID to view the candidate dashboard. Get your ID after uploading on the Upload page.")
