# app/app.py

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

import json
from datetime import datetime

import streamlit as st

from chatbot.chatbot import TerraformChatbot

st.set_page_config(
    page_title="Terraform RAG", page_icon="🏗️", layout="wide", initial_sidebar_state="expanded"
)

# ── History helpers ────────────────────────────────────────────
HISTORY_FILE = Path("data/history.json")


def load_history() -> list:
    try:
        if HISTORY_FILE.exists():
            with open(HISTORY_FILE, "r") as f:
                return json.load(f)
    except Exception:
        pass
    return []


def save_history(history: list):
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(HISTORY_FILE, "w") as f:
        json.dump(history, f, indent=2)


def add_to_history(question: str, answer: str, sources: list):
    history = load_history()
    history.insert(
        0,
        {
            "question": question,
            "answer": answer,
            "sources": sources,
            "timestamp": datetime.now().strftime("%b %d, %H:%M"),
        },
    )
    save_history(history[:50])


# ── Color themes ───────────────────────────────────────────────
THEMES = {
    "Sand": {
        "bg": "#f0ede8",
        "sidebar": "#e5e1db",
        "border": "#c8c4bc",
        "text": "#111010",
        "muted": "#5a5754",
        "accent": "#5c6ac4",
    },
    "Sage": {
        "bg": "#e8ede6",
        "sidebar": "#dde4da",
        "border": "#b8c4b4",
        "text": "#101410",
        "muted": "#485a44",
        "accent": "#3a6b48",
    },
    "Blush": {
        "bg": "#ede8ea",
        "sidebar": "#e4dade",
        "border": "#c4b4ba",
        "text": "#18100f",
        "muted": "#6a4a52",
        "accent": "#9a3858",
    },
    "Slate": {
        "bg": "#e8eaf0",
        "sidebar": "#dde0e8",
        "border": "#b8bec8",
        "text": "#10111a",
        "muted": "#485060",
        "accent": "#2d4a7a",
    },
    "Dusk": {
        "bg": "#ece8f0",
        "sidebar": "#e2dce8",
        "border": "#c0b8cc",
        "text": "#140f1a",
        "muted": "#584870",
        "accent": "#6a3898",
    },
}

# ── Sidebar ────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(
        """
        <div style='font-family: monospace; font-size: 13px; font-weight: 600;
                    margin-bottom: 16px; padding-bottom: 12px; border-bottom: 1px solid #c8c4bc;'>
            🏗️ terraform / docs
        </div>
    """,
        unsafe_allow_html=True,
    )

    # Theme picker
    st.markdown(
        """
        <div style='font-size:11px; color:#5a5754; margin-bottom:6px;
                    font-family:monospace; text-transform:uppercase; letter-spacing:0.06em;'>
            Theme
        </div>
    """,
        unsafe_allow_html=True,
    )

    selected_theme = st.selectbox(
        "theme", options=list(THEMES.keys()), index=0, label_visibility="collapsed"
    )

    st.divider()

    # History section
    st.markdown(
        """
        <div style='font-size:11px; color:#5a5754; margin-bottom:8px;
                    font-family:monospace; text-transform:uppercase; letter-spacing:0.06em;'>
            History
        </div>
    """,
        unsafe_allow_html=True,
    )

    history = load_history()

    if not history:
        st.markdown(
            "<div style='font-size:12px; color:#9b9895; padding: 4px 0;'>No questions yet</div>",
            unsafe_allow_html=True,
        )
    else:
        for i, item in enumerate(history):
            display_q = item["question"]
            if len(display_q) > 55:
                display_q = display_q[:52] + "..."

            if st.button(display_q, key=f"hist_{i}", use_container_width=True):
                st.session_state.load_from_history = item

            st.markdown(
                f"<div style='font-family:monospace; font-size:10px; "
                f"color:#9b9895; margin:-2px 0 8px 2px;'>{item['timestamp']}</div>",
                unsafe_allow_html=True,
            )

        st.divider()
        if st.button("Clear history", use_container_width=True):
            save_history([])
            st.rerun()

# ── Get active theme ───────────────────────────────────────────
t = THEMES[selected_theme]

# ── CSS ────────────────────────────────────────────────────────
st.markdown(
    f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@300;400;500&display=swap');

    /* ── Base ── */
    .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stAppViewContainer"] > .main,
    [data-testid="stMain"],
    section.main {{
        background-color: {t['bg']} !important;
        color: {t['text']} !important;
        font-family: 'IBM Plex Sans', sans-serif !important;
    }}

    /* ── Hide Streamlit chrome ── */
    #MainMenu, footer, header {{ visibility: hidden; }}
    [data-testid="stDecoration"] {{ display: none; }}

    /* ── Main content width ── */
    .main .block-container {{
        max-width: 740px;
        padding-top: 3rem;
        padding-bottom: 8rem;
        margin: 0 auto;
    }}

    /* ── Sidebar ── */
    [data-testid="stSidebar"],
    [data-testid="stSidebar"] > div,
    [data-testid="stSidebarContent"] {{
        background-color: {t['sidebar']} !important;
        border-right: 1px solid {t['border']} !important;
    }}

    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] div,
    [data-testid="stSidebar"] span,
    [data-testid="stSidebar"] label {{
        color: {t['text']} !important;
        font-family: 'IBM Plex Sans', sans-serif !important;
    }}

    [data-testid="stSidebar"] button {{
        background: transparent !important;
        border: 1px solid {t['border']} !important;
        border-radius: 5px !important;
        color: {t['text']} !important;
        font-size: 12px !important;
        font-family: 'IBM Plex Sans', sans-serif !important;
        text-align: left !important;
        padding: 6px 10px !important;
        margin-bottom: 2px !important;
        white-space: normal !important;
        height: auto !important;
        line-height: 1.4 !important;
    }}

    [data-testid="stSidebar"] button:hover {{
        background: {t['border']} !important;
    }}

    /* ── Selectbox ── */
    [data-testid="stSelectbox"] > div > div {{
        background-color: {t['bg']} !important;
        border: 1px solid {t['border']} !important;
        color: {t['text']} !important;
        font-family: 'IBM Plex Sans', sans-serif !important;
    }}

    /* ── Chat input — kill dark border/background ── */
    [data-testid="stBottom"],
    [data-testid="stBottom"] > div,
    [data-testid="stBottom"] * {{
        background-color: {t['bg']} !important;
        border-color: {t['border']} !important;
        box-shadow: none !important;
        outline: none !important;
    }}

    [data-testid="stChatInput"],
    [data-testid="stChatInputTextArea"],
    [data-baseweb="textarea"],
    [data-baseweb="base-input"],
    [data-baseweb="base-input"] *,
    .stChatInput textarea,
    textarea {{
        background-color: {t['sidebar']} !important;
        color: {t['text']} !important;
        border: 1px solid {t['border']} !important;
        border-radius: 8px !important;
        font-family: 'IBM Plex Sans', sans-serif !important;
        font-size: 14px !important;
        caret-color: {t['text']} !important;
        box-shadow: none !important;
        outline: none !important;
    }}

    /* Placeholder text */
    textarea::placeholder {{
        color: {t['muted']} !important;
        opacity: 1 !important;
    }}

    /* Send button */
    [data-testid="stChatInputSubmitButton"] button {{
        background-color: {t['accent']} !important;
        border: none !important;
        border-radius: 6px !important;
    }}

    /* ── Message rows ── */
    .msg-row {{
        padding: 1.2rem 0;
        border-bottom: 1px solid {t['border']};
    }}

    .msg-label {{
        font-family: 'IBM Plex Mono', monospace;
        font-size: 10px;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 6px;
    }}

    .msg-text {{
        font-family: 'IBM Plex Sans', sans-serif;
        font-size: 15px;
        line-height: 1.75;
        color: {t['text']};
    }}

    /* ── Expander ── */
    [data-testid="stExpander"] {{
        background: {t['sidebar']} !important;
        border: 1px solid {t['border']} !important;
        border-radius: 6px !important;
        margin-top: 8px !important;
    }}

    [data-testid="stExpander"] summary p {{
        color: {t['muted']} !important;
        font-size: 11px !important;
        font-family: 'IBM Plex Mono', monospace !important;
    }}

    /* ── Source pill ── */
    .source-pill {{
        display: inline-block;
        font-family: 'IBM Plex Mono', monospace;
        font-size: 10px;
        color: {t['accent']};
        background: {t['bg']};
        border: 1px solid {t['border']};
        border-radius: 3px;
        padding: 2px 8px;
        margin: 2px 3px 2px 0;
    }}

    /* ── Divider ── */
    hr {{
        border-color: {t['border']} !important;
        margin: 1rem 0 !important;
    }}

    /* ── Scrollbar ── */
    ::-webkit-scrollbar {{ width: 4px; }}
    ::-webkit-scrollbar-thumb {{ background: {t['border']}; border-radius: 2px; }}
</style>
""",
    unsafe_allow_html=True,
)


# ── Load chatbot ───────────────────────────────────────────────
@st.cache_resource
def load_chatbot():
    return TerraformChatbot()


chatbot = load_chatbot()

# ── Header ─────────────────────────────────────────────────────
st.markdown(
    f"""
    <div style='margin-bottom: 2.5rem; padding-bottom: 1.5rem;
                border-bottom: 2px solid {t['border']};'>
        <div style='font-family: IBM Plex Mono, monospace; font-size: 36px;
                    font-weight: 600; color: {t['text']}; margin-bottom: 8px;
                    letter-spacing: -0.02em;'>
            🏗️ Terraform RAG
        </div>
        <div style='font-size: 14px; color: {t['muted']};
                    font-family: IBM Plex Sans, sans-serif;'>
            Ask questions about Terraform — answers grounded in official documentation
        </div>
    </div>
""",
    unsafe_allow_html=True,
)

# ── Session state ──────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []

# Load from history click
if "load_from_history" in st.session_state:
    item = st.session_state.pop("load_from_history")
    st.session_state.messages = [
        {"role": "user", "content": item["question"], "sources": []},
        {"role": "assistant", "content": item["answer"], "sources": item["sources"]},
    ]
    st.rerun()

# ── Render existing messages ───────────────────────────────────
for msg in st.session_state.messages:
    is_user = msg["role"] == "user"
    label = "You" if is_user else "Terraform Assistant"
    label_color = t["muted"] if is_user else t["accent"]

    st.markdown(
        f"""
        <div class='msg-row'>
            <div class='msg-label' style='color: {label_color};'>{label}</div>
            <div class='msg-text'>{msg['content']}</div>
        </div>
    """,
        unsafe_allow_html=True,
    )

    if not is_user and msg.get("sources"):
        with st.expander("sources", expanded=False):
            for s in msg["sources"]:
                st.markdown(f"<span class='source-pill'>{s}</span>", unsafe_allow_html=True)

# ── Chat input ─────────────────────────────────────────────────
question = st.chat_input("Ask anything about Terraform...")

if question:
    # Render user message
    st.markdown(
        f"""
        <div class='msg-row'>
            <div class='msg-label' style='color: {t['muted']};'>You</div>
            <div class='msg-text'>{question}</div>
        </div>
    """,
        unsafe_allow_html=True,
    )

    # Generate answer
    with st.spinner(""):
        result = chatbot.ask(question)

    answer = result["answer"]
    sources = result["sources"]

    # Render assistant message
    st.markdown(
        f"""
        <div class='msg-row'>
            <div class='msg-label' style='color: {t['accent']};'>Terraform Assistant</div>
            <div class='msg-text'>{answer}</div>
        </div>
    """,
        unsafe_allow_html=True,
    )

    if result["has_context"] and sources:
        with st.expander("sources", expanded=False):
            for s in sources:
                print(result["has_context"])
                st.markdown(f"<span class='source-pill'>{s}</span>", unsafe_allow_html=True)

    # Save to session + disk
    st.session_state.messages.append({"role": "user", "content": question, "sources": []})
    st.session_state.messages.append({"role": "assistant", "content": answer, "sources": sources})
    add_to_history(question, answer, sources)
