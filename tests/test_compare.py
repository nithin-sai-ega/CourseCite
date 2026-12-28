import json

from coursecite import compare
from coursecite.answer import NOT_FOUND
from coursecite.model import Reply

CHUNKS = [{"id": "a", "url": "https://example.test/a", "text": "CS901 needs CS900."}]


class FakeModel:
    input_tokens, output_tokens = 10, 2

    def __init__(self, reply=None):
        self.reply = reply

    def answer(self, question, sources):
        return self.reply


def test_all_pages_uses_the_same_citation_check():
    good = compare.answer_from_all_pages(FakeModel(Reply(found=True, answer="CS900 [1].")), "q", CHUNKS)
    fake_source = compare.answer_from_all_pages(FakeModel(Reply(found=True, answer="CS900 [9].")), "q", CHUNKS)
    assert good["found"]
    assert fake_source["answer"] == NOT_FOUND


def test_saved_questions_are_not_asked_again(tmp_path, monkeypatch):
    monkeypatch.setattr(compare, "Claude", FakeModel)
    questions = [{"id": id_, "type": "general", "question": id_} for id_ in ("q1", "q2")]
    asked = []

    def answer(model, question):
        asked.append(question)
        return {"found": True, "answer": "Yes [1].", "sources": CHUNKS}

    path = tmp_path / "answers.json"
    compare.run_version(path, questions[:1], answer, workers=1)
    compare.run_version(path, questions, answer, workers=1)
    assert asked == ["q1", "q2"]
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert [row["id"] for row in saved] == ["q1", "q2"]
    assert saved[0]["links"] == {"1": "https://example.test/a"}


def test_hybrid_keeps_the_similarity_score(monkeypatch):
    monkeypatch.setattr(compare, "vector_search", lambda collection, question, k: [{"score": 0.7}])
    monkeypatch.setattr(compare, "hybrid_search", lambda *args: [{"id": "a", "score": 0.03}])
    assert compare.make_hybrid(None, None)(None, "q", 5) == [{"id": "a", "score": 0.7}]
