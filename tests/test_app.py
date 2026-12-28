from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from coursecite import answer, model, search

APP = str(Path(__file__).resolve().parent.parent / "app.py")
SOURCE = {"title": "CS901: Robots", "heading": "Prerequisites", "url": "https://example.test/cs901"}


class FakeGraph:
    def __init__(self, result):
        self.result = result

    def invoke(self, state):
        return self.result


@pytest.fixture
def open_app(monkeypatch):
    """Open the page with a prepared result, without the index, the model or a key."""

    def start(result):
        import streamlit as st

        st.cache_resource.clear()
        monkeypatch.setattr(search, "open_index", lambda: None)
        monkeypatch.setattr(search, "embed_question", lambda question: None)
        monkeypatch.setattr(model, "Claude", lambda: None)
        monkeypatch.setattr(answer, "build_graph", lambda collection, model: FakeGraph(result))
        return AppTest.from_file(APP, default_timeout=30).run()

    return start


def ask(app, question):
    app.text_input[0].set_value(question)
    return app.button[0].click().run()


def test_answer_is_shown_with_its_link(open_app):
    app = ask(open_app({"found": True, "answer": "It needs CS900 [1].", "sources": [SOURCE]}), "What does CS901 need?")
    text = [block.value for block in app.markdown]
    assert "It needs CS900 [1]." in text
    assert "[1] [CS901: Robots](https://example.test/cs901) (Prerequisites)" in text


def test_refusal_has_no_sources(open_app):
    app = ask(open_app({"found": False, "answer": answer.NOT_FOUND, "sources": []}), "Open seats?")
    assert answer.NOT_FOUND in [block.value for block in app.markdown]
    assert not app.subheader


def test_missing_key_gives_a_clear_message(open_app, monkeypatch):
    def no_key():
        raise SystemExit("No API key found.")

    import streamlit as st

    st.cache_resource.clear()
    monkeypatch.setattr(search, "open_index", lambda: None)
    monkeypatch.setattr(model, "Claude", no_key)
    app = AppTest.from_file(APP, default_timeout=30).run()
    assert app.error[0].value == "No API key found."
