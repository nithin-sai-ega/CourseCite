"""Score both searches on the saved questions, and compare them.

Run from the project folder:  python -m coursecite.evaluate

Uses the 10 practice questions. The 20 final questions stay unused until the
search and the prompt are finished, and need --split final.
"""

import argparse
import json

from coursecite.download import ROOT
from coursecite.hybrid import KeywordSearch, hybrid_search
from coursecite.search import open_index, vector_search

QUESTIONS = ROOT / "eval" / "questions.json"
RESULTS = ROOT / "results"
K = 5


def first_correct_rank(results, pages):
    """Position of the first result from a correct page, counting from 1. None if there is none."""
    for rank, result in enumerate(results, start=1):
        if result["url"] in pages:
            return rank
    return None


def hit_rate(ranks):
    """Hit@K: the share of questions with a correct page anywhere in the results."""
    return sum(rank is not None for rank in ranks) / len(ranks)


def mean_reciprocal_rank(ranks):
    """MRR: 1 for first place, 1/2 for second, 1/3 for third, 0 if not found, averaged."""
    return sum(1 / rank for rank in ranks if rank) / len(ranks)


def score_search(search, questions):
    """Run a search function on every question that has a correct page."""
    rows = []
    for question in questions:
        if question["type"] == "refuse":
            continue
        results = search(question["question"])[:K]
        rows.append(
            {
                "id": question["id"],
                "question": question["question"],
                "rank": first_correct_rank(results, question["pages"]),
                "found": [result["id"] for result in results],
            }
        )
    ranks = [row["rank"] for row in rows]
    return {
        "questions": len(rows),
        "hits": sum(rank is not None for rank in ranks),
        f"hit@{K}": round(hit_rate(ranks), 3),
        "mrr": round(mean_reciprocal_rank(ranks), 3),
        "rows": rows,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=["practice", "final"], default="practice")
    split = parser.parse_args().split

    questions = [q for q in json.loads(QUESTIONS.read_text(encoding="utf-8")) if q["split"] == split]
    collection = open_index()
    keyword = KeywordSearch(collection)
    searches = {
        "vector": lambda question: vector_search(collection, question, K),
        "hybrid": lambda question: hybrid_search(collection, keyword, question, K),
    }
    scores = {name: score_search(search, questions) for name, search in searches.items()}

    print("id   vector  hybrid  question")
    for old, new in zip(scores["vector"]["rows"], scores["hybrid"]["rows"]):
        print(f"{old['id']}  {old['rank'] or '-':>6}  {new['rank'] or '-':>6}  {old['question']}")
    print()

    RESULTS.mkdir(exist_ok=True)
    for name, score in scores.items():
        print(f"{name}: Hit@{K} {score['hits']} of {score['questions']}, MRR {score['mrr']}")
        path = RESULTS / f"search_{split}_{name}.json"
        path.write_text(json.dumps(score, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
