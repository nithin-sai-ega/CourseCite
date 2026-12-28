"""Answer the saved questions in three ways, so the answers can be marked by hand.

Run from the project folder:  python -m coursecite.compare
The final questions need:     python -m coursecite.compare --split final

    vector     A: meaning search (what the app uses)
    hybrid     B: meaning search plus keyword search, nothing else changed
    all_pages  C: no search, the model gets every page

Answers are saved in results/. A question that already has a saved answer is not
asked again, so the final questions can only be answered once.
"""

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor

from coursecite.answer import NOT_FOUND, build_graph, citations_are_valid, cited_numbers
from coursecite.evaluate import QUESTIONS, RESULTS
from coursecite.hybrid import KeywordSearch, hybrid_search
from coursecite.model import Claude
from coursecite.search import embed_question, load_chunks, open_index, vector_search


def make_hybrid(collection, keyword):
    """Hybrid search that keeps the same evidence check as version A.

    Joined scores are tiny (about 0.03), so they cannot be compared with the
    minimum similarity. The best similarity from meaning search is used instead.
    """

    def search(collection, question, k):
        best = vector_search(collection, question, 1)[0]["score"]
        return [{**chunk, "score": best} for chunk in hybrid_search(collection, keyword, question, k)]

    return search


def answer_from_all_pages(model, question, chunks):
    """No search and no second try. The citation check is the same as in the app."""
    reply = model.answer(question, chunks)
    if reply.found and citations_are_valid(reply.answer, chunks):
        return {"answer": reply.answer, "found": True, "sources": chunks}
    return {"answer": NOT_FOUND, "found": False, "sources": []}


def answer_row(question, result, seconds, model):
    """What is saved for one question."""
    numbers = sorted(cited_numbers(result["answer"])) if result["found"] else []
    return {
        "id": question["id"],
        "type": question["type"],
        "question": question["question"],
        "found": result["found"],
        "reworded": result.get("reworded", False),
        "answer": result["answer"],
        "links": {str(n): result["sources"][n - 1]["url"] for n in numbers},
        "seconds": round(seconds, 1),
        "input_tokens": model.input_tokens,
        "output_tokens": model.output_tokens,
    }


def run_version(path, questions, answer, workers):
    """Answer the questions that are not saved yet, saving after each one."""
    rows = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    done = {row["id"] for row in rows}

    def ask(question):
        model = Claude()  # a new one each time, so the token counts are per question
        start = time.perf_counter()
        result = answer(model, question["question"])
        return answer_row(question, result, time.perf_counter() - start, model)

    with ThreadPoolExecutor(workers) as pool:
        for row in pool.map(ask, [q for q in questions if q["id"] not in done]):
            rows.append(row)
            path.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=["practice", "final"], default="practice")
    split = parser.parse_args().split
    questions = [q for q in json.loads(QUESTIONS.read_text(encoding="utf-8")) if q["split"] == split]

    collection, chunks = open_index(), load_chunks()
    hybrid = make_hybrid(collection, KeywordSearch(collection))
    embed_question("load the model before timing starts")
    versions = {
        "vector": lambda model, q: build_graph(collection, model).invoke({"question": q}),
        "hybrid": lambda model, q: build_graph(collection, model, hybrid).invoke({"question": q}),
        "all_pages": lambda model, q: answer_from_all_pages(model, q, chunks),
    }
    for name, answer in versions.items():
        rows = run_version(RESULTS / f"answers_{split}_{name}.json", questions, answer, workers=3)
        count = len(rows)
        print(
            f"{name}: {count} answers, {sum(not row['found'] for row in rows)} refused, "
            f"average {sum(row['seconds'] for row in rows) / count:.1f} s and "
            f"{sum(row['input_tokens'] for row in rows) // count} input tokens"
        )


if __name__ == "__main__":
    main()
