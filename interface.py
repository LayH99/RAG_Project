# interface.py
import streamlit as st
from query import search, get_latest_reranker
from feedback_store import append_feedback
from train_reranker import train_model
import os

st.set_page_config(layout="wide")

# --- Session state init ---
if "last_results" not in st.session_state:
    st.session_state.last_results = []
if "last_candidates" not in st.session_state:
    st.session_state.last_candidates = []
if "last_query" not in st.session_state:
    st.session_state.last_query = ""

# --- Search helper ---
def search_slides(query, k):
    results = search(query, final_k=k)
    st.session_state.last_results = results
    st.session_state.last_candidates = [r["id"] for r in results]
    st.session_state.last_query = query

# --- Layout ---
st.title("Proposal Slide Retriever")

# Controls
st.subheader("Admin Actions", anchor=False)
if st.button("Train Reranker", use_container_width=True):
    with st.spinner("Training reranker on collected feedback..."):
        success = train_model()
    if success:
        st.success("Training complete! Model updated.")
    else:
        st.info("No usable feedback data found for training.")

st.subheader("Instructions", anchor=False)
st.write("""
1. Select the number of slides to retrieve using the slider below. This controls how many candidate slides are fetched from the database.
2. Enter a search query to find related slides among previous proposals loaded in the databas.
3. Review the results and mark them as **Relevant** or **Not relevant**. This is a key step, as the model learns from your feedback.
4. After clasfiying all results, click **Submit Feedback** to save your results.
5. You can reset your judgments at any time.
""")

k = st.slider("Select nº of slides to retrieve", 1, 10, 5)

# --- Chat input ---
user_query = st.chat_input("Search for slides about...")
if user_query:
    search_slides(user_query, k)

# --- Display results (always below title/controls) ---
# --- Display results + feedback (NO st.form here) ---
if st.session_state.last_results:
    st.subheader(f"Results for: {st.session_state.last_query}")

    # Reset judgments when a new query arrives
    if "judgments" not in st.session_state or st.session_state.get("judgments_query") != st.session_state.last_query:
        st.session_state.judgments = {}
        st.session_state.judgments_query = st.session_state.last_query

    results = st.session_state.last_results

    # Break into pairs of 2
    for i in range(0, len(results), 2):
        cols = st.columns(2)  # create two equal-width columns

        for j, col in enumerate(cols):
            if i + j < len(results):  # check if slide exists
                r = results[i + j]
                with col:
                    st.markdown(f"**{i+j+1}. {r['file']} — Slide {r['slide_no']}**")
                    img_path = r.get("image_path")

                    if img_path and os.path.exists(img_path):
                        st.image(img_path, use_container_width=True)
                    else:
                        st.caption("No thumbnail available.")

                    # Show current selection badge if any
                    current = st.session_state.judgments.get(r["id"])
                    if current is not None:
                        st.caption(f"Selected: {'✅ Relevant' if current==1 else '❌ Not relevant'}")

                    c1, c2 = st.columns([1, 1])
                    with c1:
                        st.button(
                            "✅ Relevant",
                            key=f"rel_{r['id']}",
                            disabled=(current is not None),  # lock after selection
                            use_container_width=True,
                            on_click=lambda rid=r["id"]: st.session_state.judgments.update({rid: 1})
                        )
                    with c2:
                        st.button(
                            "❌ Not relevant",
                            key=f"notrel_{r['id']}",
                            disabled=(current is not None),
                            use_container_width=True,
                            on_click=lambda rid=r["id"]: st.session_state.judgments.update({rid: 0})
                        )

                    st.divider()

    # Enable submit only when all are judged
    all_judged = len(st.session_state.judgments) == len(results)

    submit_col, reset_col = st.columns([1, 1])
    with submit_col:
        if st.button("Submit Feedback", disabled=not all_judged):
            append_feedback(
                st.session_state.last_query,
                st.session_state.last_candidates,
                st.session_state.judgments
            )
            st.success("Feedback saved!")
            # clear judgments for next round
            st.session_state.judgments = {}

    with reset_col:
        if st.button("Reset labels"):
            st.session_state.judgments = {}


# --- Debug: show active reranker ---
reranker_model = get_latest_reranker()
st.write(f"Active reranker: {reranker_model}")