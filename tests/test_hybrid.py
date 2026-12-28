import chromadb
import pytest

from coursecite.hybrid import RRF_K, KeywordSearch, hybrid_search, join_results, words
from coursecite.search import build_index


def results(*ids):
    return [{"id": id_, "score": 0} for id_ in ids]


def test_course_codes_match_with_and_without_the_letters():
    assert words("What do I need before CS344?") == ["before", "cs", "344"]
    assert words("344 prereqs") == ["344", "prereqs"]


def test_joining_adds_points_by_position():
    joined = join_results(results("a", "b"), results("b", "c"))
    assert [chunk["id"] for chunk in joined] == ["b", "a", "c"]
    assert joined[0]["score"] == pytest.approx(1 / (RRF_K + 2) + 1 / (RRF_K + 1), abs=1e-5)


def test_joining_returns_at_most_k():
    assert len(join_results(results("a", "b", "c"), results("d", "e"), k=2)) == 2


@pytest.fixture
def collection(tmp_path):
    chunks = [
        {"id": f"cs{number}#1", "url": f"https://example.test/{number}", "type": "course", "title": f"CS{number}", "heading": "", "text": f"CS{number}: {topic}"}
        for number, topic in [(901, "robots"), (902, "databases"), (903, "security"), (904, "graphics")]
    ]
    return build_index(chromadb.PersistentClient(path=str(tmp_path)), chunks, embed=lambda texts: [[1.0, 0.0]] * len(texts))


def test_keyword_search_finds_an_exact_code(collection):
    found = KeywordSearch(collection).search("what is 903 about")
    assert [chunk["id"] for chunk in found] == ["cs903#1"]


def test_keyword_match_lifts_a_result_that_meaning_search_cannot_separate(collection):
    # Every fake embedding is the same, so only the keyword can choose.
    found = hybrid_search(collection, KeywordSearch(collection), "903", embed=lambda question: [1.0, 0.0])
    assert found[0]["id"] == "cs903#1"
    assert len(found) == 4
