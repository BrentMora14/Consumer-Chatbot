"""
app.py
Streamlit UI for the P&G Consumer Insights Chatbot.

Run with:
    streamlit run app.py
"""

import os

import streamlit as st
from dotenv import load_dotenv

from src.chatbot import ChatbotEngine

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

load_dotenv()

DB_PATH = os.path.join("data", "insights.db")
API_KEY = os.getenv("GROQ_API_KEY", "")

st.set_page_config(
    page_title="P&G Consumer Insights",
    page_icon="🧴",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Session state initialisation
# ---------------------------------------------------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []  # list of {"role": str, "content": str, "sql": str, "result": df}


# ---------------------------------------------------------------------------
# Cached resource — one engine per session
# ---------------------------------------------------------------------------

@st.cache_resource(show_spinner="Loading database…")
def get_engine() -> ChatbotEngine:
    if not os.path.exists(DB_PATH):
        st.error(
            "Database not found. Please run `python seed_data.py` first.",
            icon="🚨",
        )
        st.stop()
    if not API_KEY:
        st.error("GROQ_API_KEY not set. Add it to your .env file.", icon="🔑")
        st.stop()
    return ChatbotEngine(DB_PATH, API_KEY)


engine = get_engine()

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    st.image(
        "https://upload.wikimedia.org/wikipedia/commons/thumb/8/85/Procter_%26_Gamble_logo.svg/320px-Procter_%26_Gamble_logo.svg.png",
        width=160,
    )
    st.title("Consumer Insights")
    st.caption("Ask questions about P&G product sales and reviews in plain English.")

    st.divider()
    st.subheader("💡 Try asking…")
    for q in engine.get_suggested_questions():
        if st.button(q, key=q, use_container_width=True):
            st.session_state["prefill"] = q

    st.divider()
    if st.button("🗑 Clear chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# ---------------------------------------------------------------------------
# Main chat area
# ---------------------------------------------------------------------------

st.title("🧴 P&G Consumer Insights Chatbot")
st.caption(
    "Type a question about sales, revenue, ratings, or reviews across P&G brands. "
    "No SQL required."
)

# Render existing chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant" and msg.get("sql"):
            with st.expander("🔍 View SQL & raw data"):
                st.code(msg["sql"], language="sql")
                if msg.get("result") is not None and not msg["result"].empty:
                    st.dataframe(msg["result"], use_container_width=True)

# ---------------------------------------------------------------------------
# Input handling
# ---------------------------------------------------------------------------

# Handle sidebar button prefill
prefill = st.session_state.pop("prefill", None)

question = st.chat_input("Ask a question about P&G brands, sales, or reviews…")

# Sidebar button click acts like a chat submission
if prefill and not question:
    question = prefill

if question:
    # Show user message
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    # Run pipeline
    with st.chat_message("assistant"):
        with st.spinner("Analysing…"):
            response = engine.ask(question)

        answer = response["answer"]
        sql = response["sql"]
        result = response["result"]

        st.markdown(answer)

        if sql:
            with st.expander("🔍 View SQL & raw data"):
                st.code(sql, language="sql")
                if result is not None and not result.empty:
                    st.dataframe(result, use_container_width=True)
                elif result is not None and result.empty:
                    st.info("Query returned no rows.")

    # Persist assistant message
    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": answer,
            "sql": sql,
            "result": result,
        }
    )
