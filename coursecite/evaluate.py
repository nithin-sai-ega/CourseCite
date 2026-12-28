"""Score the search on the saved questions.

Run from the project folder:  python -m coursecite.evaluate

Uses the 10 practice questions. The 20 final questions stay unused until the
search and the prompt are finished, and need --split final.
"""

import argparse
import json

from coursecite.download import ROOT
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
    scores = score_search(lambda question: vector_search(collection, question, K), questions)

    for row in scores["rows"]:
        print(f"{row['id']}  rank {row['rank'] or '-'}  {row['question']}")
    print(f"\nvector: Hit@{K} {scores['hits']} of {scores['questions']}, MRR {scores['mrr']}")

    RESULTS.mkdir(exist_ok=True)
    path = RESULTS / f"search_{split}_vector.json"
    path.write_text(json.dumps(scores, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"saved to {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
