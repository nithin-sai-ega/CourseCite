import chromadb
import pytest

from coursecite.search import build_index, vector_search

TOPICS = ["robot", "database", "security"]
CHUNKS = [
    {"id": f"{topic}#1", "url": f"https://example.test/{topic}", "type": "course", "title": topic, "heading": "Overview", "text": f"All about {topic} systems."}
    for topic in TOPICS
]


def fake_embed(text):
    """One number per topic word, plus a small constant so no vector is all zeros."""
    return [float(topic in text.lower()) for topic in TOPICS] + [0.1]


@pytest.fixture
def collection(tmp_path):
    client = chromadb.PersistentClient(path=str(tmp_path))
    return build_index(client, CHUNKS, embed=lambda texts: [fake_embed(text) for text in texts])


def test_best_match_comes_first(collection):
    results = vector_search(collection, "a class about database design", k=2, embed=fake_embed)
    assert [result["id"] for result in results][0] == "database#1"
    assert results[0]["url"] == "https://example.test/database"
    assert results[0]["score"] == pytest.approx(1, abs=0.001)
    assert results[0]["score"] > results[1]["score"]


def test_building_again_replaces_old_chunks(tmp_path):
    client = chromadb.PersistentClient(path=str(tmp_path))
    embed = lambda texts: [fake_embed(text) for text in texts]
    build_index(client, CHUNKS, embed=embed)
    assert build_index(client, CHUNKS[:1], embed=embed).count() == 1
