"""Streamlit demo: ask questions about 10 companies' 10-K filings.
Run from the project root:  streamlit run src/rag/app.py
Needs: Docker container rag-pg running, and Ollama running with llama3.2."""
import re

import requests
import streamlit as st

from pipeline import NAMES, retrieve_final

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "llama3.2"
REFUSAL = "I can't find this in the provided filings."
SYSTEM = (
    "You answer questions about company annual reports (10-K filings). "
    "Use ONLY the numbered sources provided. Cite sources like [1] or [2] after each claim. "
    f"If the sources do not contain the answer, reply exactly: {REFUSAL}"
)

EXAMPLES = {
    "NVDA": ["How large is NVIDIA's workforce?", "What retirement plan does NVIDIA offer its employees?"],
    "AAPL": ["How is Apple's fiscal year defined?", "Does Apple make cars?"],
    "MSFT": ["What are Microsoft's business segments?", "What is Azure?"],
    "GOOGL": ["How does Google make money?", "What services does Google offer?"],
    "META": ["What are Meta's two reporting segments?", "Does Meta own Netflix?"],
    "TSLA": ["Where does Tesla manufacture its cars?", "Does Tesla make mobile phones?"],
    "AMD": ["What are AMD's business segments?", "Where are AMD's headquarters?"],
    "SMCI": ["Who is the CEO of Super Micro?", "When does Super Micro's fiscal year end?"],
    "HOOD": ["Who regulates Robinhood?", "Where is Robinhood's headquarters?"],
    "PLTR": ["What are Palantir's platforms?", "Who founded Palantir?"],
}


def ask_model(question, hits):
    sources = "\n\n".join(
        f"[{i}] {h['ticker']}, {h['year']}, {h['section']}\n{h['text']}" for i, h in enumerate(hits, 1)
    )
    prompt = f"Sources:\n{sources}\n\nQuestion: {question}"
    r = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "stream": False,
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
            "options": {"temperature": 0, "num_ctx": 8192},
        },
        timeout=180,
    )
    r.raise_for_status()
    return r.json()["message"]["content"].strip()


def pretty(answer, hits):
    """Turn [1] into [TICKER, year, Section]."""
    def repl(m):
        i = int(m.group(1))
        if 1 <= i <= len(hits):
            h = hits[i - 1]
            return f"[{h['ticker']}, {h['year']}, {h['section']}]"
        return m.group(0)
    return re.sub(r"\[(\d+)\]", repl, answer)


def md(text):
    return text.replace("$", "\\$")  # stop Streamlit treating $...$ as math


def set_question(q):
    st.session_state.q = q


st.set_page_config(page_title="Ask the 10-Ks", layout="wide")
st.title("Ask the 10-Ks")
st.caption(
    "Plain-English questions about 10 companies' annual reports (SEC 10-K filings). "
    "Every answer shows the exact passages it came from."
)

if "q" not in st.session_state:
    st.session_state.q = ""

with st.sidebar:
    st.header("Settings")
    ticker = st.selectbox("Company", list(NAMES))
    year_choice = st.selectbox("Filing year", ["2026", "2025", "Both"])
    k = st.slider("Passages to use", 3, 8, 5)
    use_llm = st.checkbox("Write an answer with the local model", value=True)
    st.caption(
        "Retrieval: BGE embeddings + pgvector, company name stripped from the query, "
        "cross-encoder reranker. Answers: llama3.2 running locally."
    )

year = None if year_choice == "Both" else int(year_choice)

st.write("Try one:")
cols = st.columns(2)
for col, ex in zip(cols, EXAMPLES[ticker]):
    col.button(ex, on_click=set_question, args=(ex,), use_container_width=True)

st.text_input("Your question", key="q", placeholder="e.g. Who regulates Robinhood?")

if st.button("Ask", type="primary"):
    question = st.session_state.q.strip()
    if not question:
        st.warning("Type a question first.")
        st.stop()

    with st.spinner("Searching the filings..."):
        hits = retrieve_final(question, ticker, year, k)
    if not hits:
        st.warning("No passages found. Try a different year.")
        st.stop()

    if use_llm:
        with st.spinner("Writing an answer..."):
            try:
                answer = ask_model(question, hits)
            except requests.exceptions.RequestException:
                answer = None
                st.error("Couldn't reach Ollama. Open the Ollama app (or run `ollama serve`) and try again.")
        if answer:
            st.subheader("Answer")
            st.markdown(md(pretty(answer, hits)))
            if REFUSAL in answer:
                st.caption("The model couldn't find this in the retrieved passages. That is the intended behavior for questions the filings don't cover.")

    st.subheader("Sources")
    for i, h in enumerate(hits, 1):
        with st.expander(f"[{i}] {h['ticker']}, {h['year']}, {h['section']}  (score {h['score']:.2f})"):
            st.markdown(md(h["text"]))

st.divider()
st.caption(
    "Limits: 10 companies, 2 filings each. A small local model can give incomplete answers, "
    "so check the sources. Not financial advice."
)
