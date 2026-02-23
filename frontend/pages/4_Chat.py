"""
Chat page — RAG-powered Q&A across candidate pool.
"""

import streamlit as st
import httpx

st.set_page_config(page_title="Chat — HireIQ", page_icon="", layout="wide")

API_URL = st.session_state.get("api_url", "http://localhost:8000")

st.markdown("## Candidate Intelligence Chat")
st.markdown("Ask natural language questions about your candidate pool. Answers are sourced from parsed resumes.")

st.markdown("---")

# --- Config ---
col_config, col_clear = st.columns([3, 1])
with col_config:
    job_id = st.text_input(
        "Job ID",
        value=st.session_state.get("current_job_id", ""),
        placeholder="Enter the job ID to scope your questions",
    )

with col_clear:
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("Clear Chat History"):
        st.session_state["chat_messages"] = []
        st.rerun()

# --- Example Queries ---
with st.expander("Example Questions", expanded=False):
    examples = [
        "Who has the deepest experience with distributed systems?",
        "Compare the top 3 candidates on production experience.",
        "Which candidate has the strongest growth trajectory?",
        "Are there any red flags in the adversarial analysis?",
    ]
    for i, example in enumerate(examples):
        if st.button(example, key=f"example_{i}", use_container_width=True):
            st.session_state["chat_input"] = example

st.markdown("---")

if job_id:
    # --- Chat History ---
    if "chat_messages" not in st.session_state:
        st.session_state["chat_messages"] = []

    for msg in st.session_state["chat_messages"]:
        if msg["role"] == "user":
            st.markdown(f'<div class="msg-user"><strong>You:</strong><br>{msg["content"]}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="msg-bot"><strong>HireIQ:</strong><br>{msg["content"]}</div>', unsafe_allow_html=True)

            # Citations
            if msg.get("citations"):
                with st.expander(f"{len(msg['citations'])} Sources", expanded=False):
                    for cite in msg["citations"]:
                        st.markdown(
                            f"**{cite.get('candidate_name', 'Unknown')}** — "
                            f"{cite.get('section', '')} (relevance: {cite.get('relevance_score', 0):.0%})"
                        )

    # --- Input ---
    default_input = st.session_state.pop("chat_input", "")
    question = st.chat_input("Ask a question about your candidates...", key="chat_query")
    if default_input and not question:
        question = default_input

    if question:
        st.session_state["chat_messages"].append({"role": "user", "content": question})

        with st.spinner("Searching across all resumes..."):
            try:
                response = httpx.post(
                    f"{API_URL}/api/v1/chat",
                    json={"job_id": job_id, "question": question},
                    timeout=60.0,
                )
                if response.status_code == 200:
                    data = response.json()
                    st.session_state["chat_messages"].append({
                        "role": "assistant",
                        "content": data.get("answer", "No answer returned."),
                        "citations": data.get("citations", []),
                    })
                else:
                    st.session_state["chat_messages"].append({
                        "role": "assistant",
                        "content": f"Error: {response.text}",
                    })
            except httpx.ConnectError:
                st.session_state["chat_messages"].append({
                    "role": "assistant",
                    "content": "Cannot connect to API.",
                })
            except Exception as e:
                st.session_state["chat_messages"].append({
                    "role": "assistant",
                    "content": f"Error: {str(e)}",
                })

        st.rerun()
else:
    st.warning("Enter a Job ID to scope your questions.")
