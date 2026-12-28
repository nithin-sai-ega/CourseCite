"""The web page. Run from the project folder:  streamlit run app.py"""

import anthropic
import streamlit as st
from chromadb.errors import NotFoundError

from coursecite.answer import build_graph, cited_numbers
from coursecite.model import Claude
from coursecite.search import embed_question, open_index

EXAMPLES = [
    "What do I need before CS344?",
    "CS111 is gone. What do I take now?",
    "Which courses cover machine learning?",
    "Are there open seats in CS344 right now?",
]


@st.cache_resource(show_spinner="Loading the search model...")
def load_graph():
    """Load everything once, not on every click."""
    graph = build_graph(open_index(), Claude())
    embed_question("load the model now, so the first question is not slow")
    return graph


def show_answer(result):
    st.markdown(result["answer"].replace("$", r"\$"))
    if not result["found"]:
        return
    st.subheader("Sources")
    for number in sorted(cited_numbers(result["answer"])):
        source = result["sources"][number - 1]
        heading = f" ({source['heading']})" if source["heading"] else ""
        st.markdown(f"[{number}] [{source['title']}]({source['url']}){heading}")


st.set_page_config(page_title="CourseCite")
st.title("CourseCite")
st.write("Ask about Rutgers New Brunswick computer science courses and degree rules. Every answer links to its page.")
st.caption("Unofficial student project, not connected to Rutgers. It can be wrong, so check with a CS advisor.")

try:
    graph = load_graph()
except NotFoundError:
    st.error("There is no search index yet. Follow the setup steps in the README first.")
    st.stop()
except SystemExit as error:  # no API key
    st.error(str(error))
    st.stop()

example = st.pills("Examples", EXAMPLES)
with st.form("question", border=False):
    typed = st.text_input("Your question", value=example or "", max_chars=300)
    asked = st.form_submit_button("Ask", type="primary")

if asked and typed.strip():
    try:
        with st.spinner("Searching the pages..."):
            answer = graph.invoke({"question": typed.strip()})
    except (anthropic.APIError, RuntimeError):
        st.error("The answer service did not respond properly. Try again in a minute.")
    else:
        show_answer(answer)
