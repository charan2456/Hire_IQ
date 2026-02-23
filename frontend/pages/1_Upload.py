"""
Upload page — submit job description and candidate resumes.
"""

import streamlit as st
import httpx

st.set_page_config(page_title="Upload — HireIQ", page_icon="", layout="wide")

API_URL = st.session_state.get("api_url", "http://localhost:8000")

st.markdown("## Upload")
st.markdown("Submit a job description and candidate resumes to start screening.")

st.markdown("---")

col_form, col_guide = st.columns([2, 1])

with col_form:
    with st.form("upload_form", clear_on_submit=False):
        st.markdown("**Job Details**")

        title = st.text_input("Job Title *", placeholder="e.g. Senior Python Engineer")
        company = st.text_input("Company (optional)", placeholder="e.g. Acme Corp")

        description = st.text_area(
            "Job Description *",
            height=200,
            placeholder="Paste the full job description here...",
        )

        st.markdown("---")
        st.markdown("**Resumes**")

        resumes = st.file_uploader(
            "Upload resume files (PDF or DOCX)",
            type=["pdf", "docx", "doc"],
            accept_multiple_files=True,
        )

        if resumes:
            st.caption(f"{len(resumes)} file(s) selected")
            for r in resumes:
                st.caption(f"  {r.name} ({r.size / 1024:.1f} KB)")

        submitted = st.form_submit_button("Start Upload", use_container_width=True)

    if submitted:
        if not title or not description:
            st.warning("Job title and description are required.")
        elif not resumes:
            st.warning("Upload at least one resume file.")
        else:
            with st.spinner("Uploading files..."):
                try:
                    files = [("resumes", (r.name, r.read(), r.type or "application/octet-stream")) for r in resumes]
                    data = {"title": title, "description": description}
                    if company:
                        data["company"] = company

                    response = httpx.post(
                        f"{API_URL}/api/v1/upload",
                        data=data,
                        files=files,
                        timeout=120.0,
                    )

                    if response.status_code == 200:
                        result = response.json()
                        st.success(f"Uploaded {result.get('candidates_uploaded', 0)} resumes.")
                        st.session_state["current_job_id"] = result["job_id"]

                        st.markdown("---")
                        st.markdown(f"**Job ID:** `{result['job_id']}`")
                        st.markdown(f"Copy this ID and head to **Dashboard** to view results after screening.")
                        st.markdown(f"Or run screening: `POST /api/v1/screen/{result['job_id']}`")
                    else:
                        st.error(f"Upload failed: {response.text}")

                except httpx.ConnectError:
                    st.error("Cannot connect to API. Check that the backend is running.")
                except Exception as e:
                    st.error(f"Error: {str(e)}")

with col_guide:
    st.markdown("""
    <div class="glass-card" style="background: rgba(17, 24, 39, 0.7); border: 1px solid rgba(99, 102, 241, 0.12); border-radius: 16px; padding: 1.5rem;">
        <div class="card-title" style="font-size: 1rem; font-weight: 600; color: #f1f5f9; margin-bottom: 0.8rem;">How It Works</div>
        <div class="card-desc" style="font-size: 0.85rem; color: #64748b; line-height: 1.7;">
            <strong style="color: #94a3b8;">1. Upload</strong> — Paste a JD and upload resumes<br><br>
            <strong style="color: #94a3b8;">2. Screen</strong> — Pipeline parses, scores, and ranks<br><br>
            <strong style="color: #94a3b8;">3. Review</strong> — Dashboard shows ranked candidates<br><br>
            <strong style="color: #94a3b8;">4. Explore</strong> — Deep dive, chat, and interview prep
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    st.markdown("""
    <div style="background: rgba(17, 24, 39, 0.5); border: 1px solid rgba(99, 102, 241, 0.08); border-radius: 12px; padding: 1.2rem;">
        <p style="font-size: 0.75rem; color: #64748b; text-transform: uppercase; letter-spacing: 0.08em; font-weight: 600; margin-bottom: 0.5rem;">Supported Formats</p>
        <p style="font-size: 0.85rem; color: #94a3b8;">PDF, DOCX, DOC</p>
        <p style="font-size: 0.75rem; color: #64748b; text-transform: uppercase; letter-spacing: 0.08em; font-weight: 600; margin-bottom: 0.5rem; margin-top: 1rem;">Max Batch Size</p>
        <p style="font-size: 0.85rem; color: #94a3b8;">50 resumes per job</p>
    </div>
    """, unsafe_allow_html=True)
