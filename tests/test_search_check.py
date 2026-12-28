"""A small check of the real search, on made-up course pages.

It uses the real embedding model, so it fails if a change to the cleaning,
splitting or search makes the right page harder to find. The full scores on the
real pages are run by hand with coursecite.evaluate.
"""

import chromadb
import pytest
from test_chunk import course_page

from coursecite.chunk import chunk_page
from coursecite.evaluate import score_search
from coursecite.hybrid import KeywordSearch, hybrid_search
from coursecite.search import build_index, vector_search

PAGES = {
    "901": ("Robot Gardening", "Students program small robots to plant seeds and water vegetables.", "01:198:900"),
    "902": ("Weather Computing", "How computers predict rain, wind and storms from sensor data.", "01:198:901"),
    "903": ("Music and Code", "Writing programs that compose melodies and mix sound.", "None"),
    "904": ("Secure Messages", "Encryption, passwords and how attackers break into systems.", "01:198:902"),
    "905": ("Map Making", "Drawing maps and finding the shortest route between two cities.", "01:198:903"),
    "906": ("Game Worlds", "Building video games with graphics, physics and levels.", "01:198:904"),
}

QUESTIONS = [
    ("Is there a class about growing plants with machines?", "901"),
    ("What do I need before weather computing?", "902"),
    ("I like songs. Which class is for me?", "903"),
    ("Which course teaches about hackers?", "904"),
    ("What are the prerequisites for CS905?", "905"),
    ("Where can I learn to make video games?", "906"),
]


def url(number):
    return f"https://example.test/course-details/{number}"


@pytest.fixture(scope="module")
def collection(tmp_path_factory):
    chunks = []
    for number, (title, description, needs) in PAGES.items():
        html = course_page(f"01:198:{number} - {title}", Credits="4", Description=description, Prerequisite_Information=needs)
        chunks += chunk_page(html, {"type": "course", "url": url(number)})
    return build_index(chromadb.PersistentClient(path=str(tmp_path_factory.mktemp("index"))), chunks)


@pytest.mark.parametrize("version", ["vector", "hybrid"])
def test_search_scores_do_not_drop(collection, version):
    keyword = KeywordSearch(collection)
    search = {
        "vector": lambda question: vector_search(collection, question),
        "hybrid": lambda question: hybrid_search(collection, keyword, question),
    }[version]
    questions = [
        {"id": page, "type": "check", "question": question, "pages": [url(page)]} for question, page in QUESTIONS
    ]
    scores = score_search(search, questions)
    assert scores["hits"] == len(QUESTIONS)
    assert scores["mrr"] >= 0.9
