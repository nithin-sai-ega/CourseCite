import chromadb
import pytest

from coursecite.answer import NOT_FOUND, REPLACEMENT_HEADINGS, TOP_K, build_graph, citations_are_valid, cited_numbers, show
from coursecite.model import Reply
from coursecite.search import build_index


class FakeModel:
    """Gives prepared replies in order, and remembers what it was asked."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.sources = []
        self.reworded = 0

    def answer(self, question, sources):
        self.sources.append(sources)
        return self.replies.pop(0)

    def reword(self, question):
        self.reworded += 1
        return "reworded " + question


def chunk(id_, text, heading=""):
    return {"id": id_, "url": f"https://example.test/{id_}", "type": "course", "title": id_, "heading": heading, "text": text}


RULE = chunk("rules#1", "Courses that needed CS112 will need CS122.", REPLACEMENT_HEADINGS[0])


@pytest.fixture
def collection(tmp_path):
    chunks = [chunk("cs901#1", "CS901: robots"), RULE]
    return build_index(chromadb.PersistentClient(path=str(tmp_path)), chunks, embed=lambda texts: [[1.0]] * len(texts))


def run(collection, model, *searches):
    """Run the graph. Each search is (score, text), given back in order."""
    queries, waiting = [], list(searches)

    def search(collection, query, k):
        queries.append(query)
        score, text = waiting.pop(0)
        return [{**chunk("found#1", text), "score": score}]

    result = build_graph(collection, model, search).invoke({"question": "a question"})
    return result, queries


GOOD = Reply(found=True, answer="It needs CS900 [1].")
NOTHING = Reply(found=False, answer="")


def test_good_answer_is_shown_with_its_link(collection):
    result, queries = run(collection, FakeModel(GOOD), (0.8, "CS901 needs CS900"))
    assert queries == ["a question"]
    assert show(result) == "It needs CS900 [1].\n\n[1] found#1\n    https://example.test/found#1"


def test_weak_search_rewords_once_then_answers(collection):
    model = FakeModel(GOOD)
    result, queries = run(collection, model, (0.3, "x"), (0.8, "y"))
    assert queries == ["a question", "reworded a question"]
    assert result["found"]


def test_two_weak_searches_refuse_without_asking_for_an_answer(collection):
    model = FakeModel()
    result, queries = run(collection, model, (0.3, "x"), (0.3, "y"))
    assert (len(queries), model.reworded, model.sources) == (2, 1, [])
    assert show(result) == NOT_FOUND


def test_model_says_not_found_twice_then_refuses(collection):
    model = FakeModel(NOTHING, NOTHING)
    result, queries = run(collection, model, (0.8, "x"), (0.8, "y"))
    assert (len(queries), model.reworded) == (2, 1)
    assert show(result) == NOT_FOUND


@pytest.mark.parametrize("answer", ["It needs CS900.", "It needs CS900 [7].", "It needs CS900 [1][0]."])
def test_missing_or_made_up_source_numbers_are_refused(collection, answer):
    result, _ = run(collection, FakeModel(Reply(found=True, answer=answer)), (0.8, "x"))
    assert show(result) == NOT_FOUND


def test_search_is_asked_for_the_chosen_number_of_chunks(collection):
    asked = []

    def search(collection, query, k):
        asked.append(k)
        return [{**chunk("found#1", "x"), "score": 0.8}]

    build_graph(collection, FakeModel(GOOD), search).invoke({"question": "a question"})
    build_graph(collection, FakeModel(GOOD), search, k=3).invoke({"question": "a question"})
    assert asked == [TOP_K, 3]


def test_source_number_formats():
    assert cited_numbers("a [1], b [2][3] and c [4, 5]") == {1, 2, 3, 4, 5}
    assert citations_are_valid("a [2]", [{}, {}])
    assert not citations_are_valid("a [3]", [{}, {}])


def test_replacement_rule_is_added_only_for_old_course_numbers(collection):
    model = FakeModel(GOOD, GOOD)
    run(collection, model, (0.8, "CS901 needs CS112"))
    run(collection, model, (0.8, "CS901 needs CS122"))
    assert [source["id"] for source in model.sources[0]] == ["found#1", "rules#1"]
    assert [source["id"] for source in model.sources[1]] == ["found#1"]
