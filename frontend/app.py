"""
Streamlit frontend entry point.
"""

import streamlit as st

st.set_page_config(
    page_title="HireIQ",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Design System CSS ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

    :root {
        --bg-primary: #0b0f19;
        --bg-card: rgba(17, 24, 39, 0.7);
        --bg-card-hover: rgba(24, 33, 50, 0.85);
        --border-subtle: rgba(99, 102, 241, 0.12);
        --border-hover: rgba(99, 102, 241, 0.35);
        --accent-1: #6366f1;
        --accent-2: #8b5cf6;
        --accent-gradient: linear-gradient(135deg, #6366f1 0%, #8b5cf6 50%, #a78bfa 100%);
        --text-primary: #f1f5f9;
        --text-secondary: #94a3b8;
        --text-muted: #64748b;
        --success: #22c55e;
        --warning: #f59e0b;
        --danger: #ef4444;
        --radius-lg: 16px;
        --radius-md: 12px;
        --radius-sm: 8px;
    }

    .stApp {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Hero */
    .hero-title {
        font-size: 3rem;
        font-weight: 800;
        background: var(--accent-gradient);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        letter-spacing: -0.03em;
        line-height: 1.1;
        margin-bottom: 0.5rem;
    }

    .hero-tagline {
        font-size: 1.15rem;
        color: var(--text-secondary);
        font-weight: 400;
        line-height: 1.6;
        max-width: 600px;
    }

    /* Glass Cards */
    .glass-card {
        background: var(--bg-card);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid var(--border-subtle);
        border-radius: var(--radius-lg);
        padding: 1.8rem;
        transition: all 0.35s cubic-bezier(0.4, 0, 0.2, 1);
        position: relative;
        overflow: hidden;
    }

    .glass-card::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 1px;
        background: linear-gradient(90deg, transparent, rgba(99, 102, 241, 0.3), transparent);
    }

    .glass-card:hover {
        border-color: var(--border-hover);
        transform: translateY(-3px);
        box-shadow: 0 20px 40px rgba(0, 0, 0, 0.3), 0 0 60px rgba(99, 102, 241, 0.05);
    }

    .card-icon {
        width: 48px;
        height: 48px;
        border-radius: var(--radius-md);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.3rem;
        font-weight: 700;
        margin-bottom: 1rem;
        color: white;
    }

    .card-icon.purple { background: linear-gradient(135deg, #6366f1, #8b5cf6); }
    .card-icon.emerald { background: linear-gradient(135deg, #059669, #34d399); }
    .card-icon.amber { background: linear-gradient(135deg, #d97706, #fbbf24); }
    .card-icon.rose { background: linear-gradient(135deg, #e11d48, #fb7185); }
    .card-icon.cyan { background: linear-gradient(135deg, #0891b2, #22d3ee); }
    .card-icon.slate { background: linear-gradient(135deg, #475569, #94a3b8); }

    .card-title {
        font-size: 1rem;
        font-weight: 600;
        color: var(--text-primary);
        margin-bottom: 0.4rem;
    }

    .card-desc {
        font-size: 0.85rem;
        color: var(--text-muted);
        line-height: 1.5;
    }

    /* Metric Display */
    .metric-lg {
        font-size: 2.2rem;
        font-weight: 700;
        background: var(--accent-gradient);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }

    .metric-label {
        font-size: 0.75rem;
        color: var(--text-muted);
        text-transform: uppercase;
        letter-spacing: 0.08em;
        font-weight: 500;
    }

    /* Score Pills */
    .score-high { color: #22c55e; font-weight: 600; }
    .score-mid { color: #f59e0b; font-weight: 600; }
    .score-low { color: #ef4444; font-weight: 600; }

    /* Candidate Row */
    .candidate-row {
        background: var(--bg-card);
        border: 1px solid var(--border-subtle);
        border-radius: var(--radius-md);
        padding: 1rem 1.2rem;
        margin-bottom: 0.6rem;
        transition: all 0.25s ease;
        display: flex;
        align-items: center;
        justify-content: space-between;
    }

    .candidate-row:hover {
        border-color: var(--border-hover);
        background: var(--bg-card-hover);
    }

    /* Flags */
    .flag-high {
        background: rgba(239, 68, 68, 0.1);
        border-left: 3px solid #ef4444;
        padding: 0.6rem 1rem;
        border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
        font-size: 0.85rem;
        color: #fca5a5;
    }

    .flag-medium {
        background: rgba(245, 158, 11, 0.1);
        border-left: 3px solid #f59e0b;
        padding: 0.6rem 1rem;
        border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
        font-size: 0.85rem;
        color: #fcd34d;
    }

    /* Divider */
    .divider {
        height: 1px;
        background: linear-gradient(90deg, transparent, var(--border-subtle), transparent);
        margin: 2rem 0;
    }

    /* Chat */
    .msg-user {
        background: rgba(99, 102, 241, 0.08);
        border: 1px solid rgba(99, 102, 241, 0.15);
        padding: 1rem 1.2rem;
        border-radius: var(--radius-md);
        margin: 0.5rem 0;
    }

    .msg-bot {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.06);
        padding: 1rem 1.2rem;
        border-radius: var(--radius-md);
        margin: 0.5rem 0;
    }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #070a12 0%, #0d1117 100%);
    }

    /* Hide branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    /* Section headers */
    .section-header {
        font-size: 0.7rem;
        text-transform: uppercase;
        letter-spacing: 0.12em;
        color: var(--text-muted);
        font-weight: 600;
        margin-bottom: 0.8rem;
    }
</style>
""", unsafe_allow_html=True)

# --- Sidebar ---
with st.sidebar:
    st.markdown('<p class="hero-title" style="font-size: 1.4rem; margin-bottom: 0;">HireIQ</p>', unsafe_allow_html=True)
    st.markdown('<p style="font-size: 0.75rem; color: var(--text-muted); margin-top: 0;">Candidate Intelligence</p>', unsafe_allow_html=True)
    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

    api_url = st.text_input("API URL", value="http://localhost:8000", help="Backend URL")
    st.session_state["api_url"] = api_url

    st.markdown("---")
    st.markdown('<p class="section-header">Navigation</p>', unsafe_allow_html=True)
    st.markdown("""
    - **Upload** — Submit JD + resumes
    - **Dashboard** — View rankings
    - **Candidate Detail** — Deep dive
    - **Chat** — Ask questions
    - **Interview Qs** — Per-candidate
    - **Bias Audit** — Fairness report
    """)

    st.markdown("---")
    st.markdown('<p style="font-size: 0.7rem; color: var(--text-muted);">v1.0.0</p>', unsafe_allow_html=True)

# --- Landing Page ---
st.markdown('<p class="hero-title">HireIQ</p>', unsafe_allow_html=True)
st.markdown('<p class="hero-tagline">Reason about candidates like a senior engineer, not a keyword matcher. 8-dimension scoring, adversarial detection, and RAG-powered Q&A across your entire candidate pool.</p>', unsafe_allow_html=True)

st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

# --- Feature Grid ---
col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("""
    <div class="glass-card">
        <div class="card-icon rose">AD</div>
        <div class="card-title">Adversarial Detection</div>
        <div class="card-desc">Cross-validates skills against project evidence. Catches keyword stuffing and inflated claims.</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="glass-card">
        <div class="card-icon purple">8D</div>
        <div class="card-title">8-Dimension Scoring</div>
        <div class="card-desc">Depth analysis across technical ability, production experience, stack alignment, and 5 more axes.</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div class="glass-card">
        <div class="card-icon emerald">GT</div>
        <div class="card-title">Growth Trajectory</div>
        <div class="card-desc">Career acceleration analysis. A fast-learning junior can outrank a stagnating senior.</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

col4, col5, col6 = st.columns(3)

with col4:
    st.markdown("""
    <div class="glass-card">
        <div class="card-icon cyan">QA</div>
        <div class="card-title">Conversational Q&A</div>
        <div class="card-desc">RAG-powered chat with citations. Ask anything about your candidate pool and get sourced answers.</div>
    </div>
    """, unsafe_allow_html=True)

with col5:
    st.markdown("""
    <div class="glass-card">
        <div class="card-icon amber">IQ</div>
        <div class="card-title">Smart Interview Questions</div>
        <div class="card-desc">Personalized questions that probe each candidate's specific weak spots — not generic templates.</div>
    </div>
    """, unsafe_allow_html=True)

with col6:
    st.markdown("""
    <div class="glass-card">
        <div class="card-icon slate">BA</div>
        <div class="card-title">Bias Audit</div>
        <div class="card-desc">Score distributions by demographics. Every decision is logged with chain-of-thought reasoning.</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)
st.markdown("Use the sidebar to navigate to **Upload** and get started.")
