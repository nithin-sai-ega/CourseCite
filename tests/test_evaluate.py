import pytest

from coursecite.evaluate import first_correct_rank, hit_rate, mean_reciprocal_rank, score_search


def results(*urls):
    return [{"id": url, "url": url} for url in urls]


def test_first_correct_rank():
    assert first_correct_rank(results("a", "b", "c"), ["b", "c"]) == 2
    assert first_correct_rank(results("a", "b"), ["z"]) is None


def test_scores_worked_out_by_hand():
    ranks = [1, 2, None, 4]
    assert hit_rate(ranks) == 0.75
    assert mean_reciprocal_rank(ranks) == pytest.approx((1 + 1 / 2 + 0 + 1 / 4) / 4)


def test_refusal_questions_are_left_out_and_only_five_results_count():
    questions = [
        {"id": "q1", "type": "general", "question": "one", "pages": ["f"]},
        {"id": "q2", "type": "refuse", "question": "two", "pages": []},
    ]
    scores = score_search(lambda question: results("a", "b", "c", "d", "e", "f"), questions)
    assert scores["questions"] == 1
    assert scores["hits"] == 0
