# app.py
import streamlit as st
from query import search, get_latest_reranker
from feedback_store import append_feedback
from train_reranker import train_model
import os

if "last_results" not in st.session_state:
    st.session_state.last_results = []
if "last_candidates" not in st.session_state:
    st.session_state.last_candidates = []
if "last_query" not in st.session_state:
    st.session_state.last_query = ""

st.title("Proposal Slide Retriever")

st.subheader("Admin Actions")
if st.button("Train Reranker"):
    with st.spinner("Training reranker on collected feedback..."):
        success = train_model()
    if success:
        st.success("Training complete! Model updated.")
    else:
        st.info("No usable feedback data found for training.")

query = st.text_input("Search for slides", "")
k = st.slider("Top K", 1, 10, 10)

get_latest_reranker = get_latest_reranker()
st.write(get_latest_reranker)

# SEARCH BUTTON
if st.button("Search") and query:
    results = search(query, final_k=k)
    st.session_state.last_results = results
    st.session_state.last_candidates = [r["id"] for r in results]
    st.session_state.last_query = query

# DISPLAY RESULTS & FEEDBACK FORM (persists after search)
if st.session_state.last_results:
    st.subheader("Results")
    judgments = {}

    with st.form("feedback_form"):
        for i, r in enumerate(st.session_state.last_results):
            st.subheader(f"{i+1}. {r['file']} — Slide {r['slide_no']}")
            img_path = r.get("image_path")
            with st.container():
                if img_path and os.path.exists(img_path):
                    st.image(img_path)
                else:
                    st.write("No thumbnail available.")
            checked = st.checkbox("Relevant?", key=f"judge_{r['id']}")
            judgments[r["id"]] = 1 if checked else 0

        submitted = st.form_submit_button("Submit Feedback")
        if submitted:
            append_feedback(
                st.session_state.last_query,
                st.session_state.last_candidates,
                judgments
            )
            st.success("Feedback saved!")
