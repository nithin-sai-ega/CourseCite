import json
from collections import Counter

from coursecite.download import ROOT, SOURCES

QUESTIONS = json.loads((ROOT / "eval" / "questions.json").read_text(encoding="utf-8"))

EXPECTED_TYPES = {
    "prerequisite": 8,
    "degree": 6,
    "new_sequence": 5,
    "electives": 4,
    "general": 3,
    "refuse": 4,
}


def test_counts_and_split():
    assert Counter(q["type"] for q in QUESTIONS) == EXPECTED_TYPES
    assert Counter(q["split"] for q in QUESTIONS) == {"practice": 10, "final": 20}
    for split in ("practice", "final"):
        assert {q["type"] for q in QUESTIONS if q["split"] == split} == set(EXPECTED_TYPES)


def test_ids_and_questions_are_unique():
    assert len({q["id"] for q in QUESTIONS}) == len(QUESTIONS)
    assert len({q["question"].lower() for q in QUESTIONS}) == len(QUESTIONS)


def test_every_question_has_an_expected_answer():
    missing = [q["id"] for q in QUESTIONS if not q["facts"]]
    assert missing == []


def test_pages_are_in_the_source_list():
    sources = {s["url"] for s in json.loads(SOURCES.read_text(encoding="utf-8"))}
    for q in QUESTIONS:
        assert set(q["pages"]) <= sources, q["id"]
        # Questions the app should refuse have no correct page.
        assert bool(q["pages"]) == (q["type"] != "refuse"), q["id"]
