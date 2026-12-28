"""Meaning search plus keyword search, joined into one list.

Try a question:  python -m coursecite.hybrid "What do I need before CS344?"
"""

import re
import sys

from rank_bm25 import BM25Okapi

from coursecite.search import embed_question, open_index, vector_search

# How many results to take from each search before joining them.
CANDIDATES = 20
# The usual value for reciprocal rank fusion. A larger number makes first place
# count for less, so agreement between the two lists matters more.
RRF_K = 60

# Everyday question words. They are rare in the course pages, so BM25 would
# treat them as important, and "I" would match "Calculus I".
STOPWORDS = set(
    "a an and are at be can could do does for from get got have how i if im in is it me my need of on or "
    "s should so t take that the there this to want was what when which who will with would you".split()
)


def words(text):
    """Lowercase words and numbers. Splits CS344 into "cs" and "344", so "344" alone also matches."""
    return [word for word in re.findall(r"[a-z]+|\d+", text.lower()) if word not in STOPWORDS]


class KeywordSearch:
    """BM25 search over the same chunks that are in the index."""

    def __init__(self, collection):
        stored = collection.get(include=["documents", "metadatas"])
        self.chunks = [
            {"id": id_, "text": text, **metadata}
            for id_, text, metadata in zip(stored["ids"], stored["documents"], stored["metadatas"])
        ]
        self.bm25 = BM25Okapi([words(chunk["text"]) for chunk in self.chunks])

    def search(self, question, k=5):
        scores = self.bm25.get_scores(words(question))
        best = sorted(zip(scores, self.chunks), key=lambda pair: pair[0], reverse=True)[:k]
        # A score of 0 means no word matched, so it is not a result.
        return [{**chunk, "score": round(float(score), 4)} for score, chunk in best if score > 0]


def join_results(*result_lists, k=5):
    """Reciprocal rank fusion.

    Each list gives a chunk 1 / (RRF_K + its position), and the points are added.
    Only positions are used, because a cosine similarity (0 to 1) and a BM25
    score (no upper limit) cannot be added together fairly.
    """
    points, chunks = {}, {}
    for results in result_lists:
        for position, chunk in enumerate(results, start=1):
            points[chunk["id"]] = points.get(chunk["id"], 0) + 1 / (RRF_K + position)
            chunks[chunk["id"]] = chunk
    best = sorted(points, key=points.get, reverse=True)[:k]
    return [{**chunks[id_], "score": round(points[id_], 5)} for id_ in best]


def hybrid_search(collection, keyword, question, k=5, embed=embed_question):
    """The k best chunks after joining both searches."""
    return join_results(
        vector_search(collection, question, CANDIDATES, embed),
        keyword.search(question, CANDIDATES),
        k=k,
    )


def main():
    collection = open_index()
    for result in hybrid_search(collection, KeywordSearch(collection), " ".join(sys.argv[1:])):
        print(f"{result['score']:.4f}  {result['title']} | {result['heading']}")


if __name__ == "__main__":
    main()
