"""
Bias Audit page — fairness analysis and decision audit trail.
"""

import streamlit as st
import httpx
import plotly.graph_objects as go

st.set_page_config(page_title="Bias Audit — HireIQ", page_icon="", layout="wide")

API_URL = st.session_state.get("api_url", "http://localhost:8000")

st.markdown("## Bias Audit")
st.markdown("Score distributions by demographics. Every scoring decision is logged with reasoning.")

st.markdown("---")

job_id = st.text_input(
    "Job ID",
    value=st.session_state.get("current_job_id", ""),
    placeholder="Enter job ID for bias audit",
)


def make_bar_chart(data_list, title, color_sequence=None):
    """Build a horizontal bar chart from distribution data."""
    if not data_list:
        return None

    names = [d["group_name"] for d in data_list]
    means = [d["mean_score"] for d in data_list]
    counts = [d["count"] for d in data_list]

    colors = color_sequence or ['#6366f1'] * len(names)
    if len(colors) < len(names):
        colors = colors * ((len(names) // len(colors)) + 1)

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=means,
        y=names,
        orientation='h',
        marker_color=colors[:len(names)],
        text=[f"{m:.1f} (n={c})" for m, c in zip(means, counts)],
        textposition='outside',
        textfont=dict(size=11, color='#94a3b8'),
    ))
    fig.update_layout(
        title=dict(text=title, font=dict(size=14, color='#f1f5f9')),
        xaxis=dict(range=[0, 10], title="Mean Score", gridcolor='rgba(255,255,255,0.05)', tickfont=dict(color='#64748b')),
        yaxis=dict(autorange="reversed", tickfont=dict(color='#94a3b8')),
        height=max(250, len(names) * 45 + 80),
        margin=dict(l=10, r=40, t=40, b=30),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
    )
    return fig


if job_id:
    try:
        response = httpx.get(f"{API_URL}/api/v1/report/{job_id}/bias", timeout=30.0)

        if response.status_code == 200:
            report = response.json()

            # --- Summary ---
            st.markdown(f"**{report.get('job_title', 'Unknown')}** — {report.get('total_candidates', 0)} candidates analyzed")

            score_range = report.get("score_range", {})
            col_s1, col_s2, col_s3, col_s4 = st.columns(4)
            with col_s1:
                st.metric("Min Score", f"{score_range.get('min', 0):.1f}")
            with col_s2:
                st.metric("Max Score", f"{score_range.get('max', 0):.1f}")
            with col_s3:
                st.metric("Mean", f"{score_range.get('mean', 0):.1f}")
            with col_s4:
                st.metric("Median", f"{score_range.get('median', 0):.1f}")

            st.markdown("---")

            # --- Distribution Charts ---
            tab_uni, tab_loc, tab_exp, tab_deg = st.tabs(["By University", "By Location", "By Experience", "By Degree"])

            with tab_uni:
                by_uni = report.get("by_university", [])
                if by_uni:
                    fig = make_bar_chart(by_uni, "Score Distribution by University", ['#6366f1', '#8b5cf6', '#a78bfa', '#c4b5fd', '#818cf8'])
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No university data available.")

            with tab_loc:
                by_loc = report.get("by_location", [])
                if by_loc:
                    fig = make_bar_chart(by_loc, "Score Distribution by Location", ['#059669', '#34d399', '#6ee7b7', '#a7f3d0', '#10b981'])
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No location data available.")

            with tab_exp:
                by_exp = report.get("by_experience_level", [])
                if by_exp:
                    fig = make_bar_chart(by_exp, "Score Distribution by Experience Level", ['#22c55e', '#6366f1', '#8b5cf6', '#f59e0b', '#ef4444'])
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No experience data available.")

            with tab_deg:
                by_deg = report.get("by_degree", [])
                if by_deg:
                    fig = make_bar_chart(by_deg, "Score Distribution by Degree", ['#0891b2', '#22d3ee', '#67e8f9', '#a5f3fc', '#06b6d4'])
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No degree data available.")

            # --- Fairness Metrics ---
            st.markdown("---")
            st.markdown("##### Fairness Metrics")

            dp_diff = report.get("demographic_parity_diff", 0)
            eo_diff = report.get("equal_opportunity_diff", 0)

            col_f1, col_f2 = st.columns(2)
            with col_f1:
                st.metric("Demographic Parity Gap", f"{dp_diff:.1f} pts")
                if dp_diff > 2.0:
                    st.error(f"High scoring disparity detected ({dp_diff:.1f} points between groups).")
                elif dp_diff > 1.0:
                    st.warning(f"Moderate gap ({dp_diff:.1f} points). Review distributions.")
                else:
                    st.success("Low gap. Scores are relatively evenly distributed.")

            with col_f2:
                st.metric("Equal Opportunity Diff", f"{eo_diff:.1f}")
                if eo_diff > 0.5:
                    st.warning("Selection rates differ across groups.")
                else:
                    st.success("Selection rates are balanced.")

            # --- Decision Trail ---
            trail = report.get("decision_trail", [])
            if trail:
                st.markdown("---")
                st.markdown("##### Decision Audit Trail")
                st.caption(f"Most recent {len(trail)} decisions")

                for entry in trail:
                    action = entry.get("action", "unknown")
                    agent = entry.get("agent", "unknown")
                    reasoning = entry.get("reasoning", "")
                    demo = entry.get("demographic", {}) or {}
                    timestamp = entry.get("timestamp", "")

                    info_parts = []
                    if demo.get("university"):
                        info_parts.append(demo["university"])
                    if demo.get("location"):
                        info_parts.append(demo["location"])
                    if demo.get("experience_years"):
                        info_parts.append(f"{demo['experience_years']} years")

                    with st.expander(f"{action} — {agent} ({timestamp[:10] if timestamp else 'N/A'})", expanded=False):
                        if info_parts:
                            st.caption(" · ".join(info_parts))
                        st.markdown(reasoning)

        elif response.status_code == 404:
            st.warning("Job not found.")
        else:
            st.error(f"API Error: {response.text}")

    except httpx.ConnectError:
        st.error("Cannot connect to API.")
    except Exception as e:
        st.error(f"Error: {str(e)}")
else:
    st.info("Enter a Job ID to generate the bias audit report.")
