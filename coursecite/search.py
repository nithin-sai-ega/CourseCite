"""Find the chunks that best match a question.

Build the index:  python -m coursecite.search
Try a question:   python -m coursecite.search "What do I need before CS344?"
"""

import json
import sys
from functools import cache

import chromadb

from coursecite.chunk import CHUNKS
from coursecite.download import ROOT

INDEX = ROOT / "data" / "index"
COLLECTION = "chunks"
MODEL = "BAAI/bge-small-en-v1.5"
# The model card recommends this for short questions, and nothing for passages.
QUESTION_PROMPT = "Represent this sentence for searching relevant passages: "


@cache
def load_model():
    # Imported here because it is slow, and the tests do not need it.
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(MODEL)


def embed_passages(texts):
    return load_model().encode(texts, normalize_embeddings=True).tolist()


def embed_question(question):
    return load_model().encode(question, prompt=QUESTION_PROMPT, normalize_embeddings=True).tolist()


def load_chunks(path=CHUNKS):
    with path.open(encoding="utf-8") as file:
        return [json.loads(line) for line in file]


def build_index(client, chunks, embed=embed_passages):
    """Embed every chunk and store it. Starts again each time, so no old chunks stay behind."""
    if COLLECTION in [collection.name for collection in client.list_collections()]:
        client.delete_collection(COLLECTION)
    collection = client.create_collection(
        COLLECTION,
        configuration={"hnsw": {"space": "cosine"}},
        embedding_function=None,  # we make the embeddings ourselves
    )
    collection.add(
        ids=[chunk["id"] for chunk in chunks],
        embeddings=embed([chunk["text"] for chunk in chunks]),
        documents=[chunk["text"] for chunk in chunks],
        metadatas=[{key: chunk[key] for key in ("url", "type", "title", "heading")} for chunk in chunks],
    )
    return collection


def open_index():
    client = chromadb.PersistentClient(path=str(INDEX))
    return client.get_collection(COLLECTION, embedding_function=None)


def vector_search(collection, question, k=5, embed=embed_question):
    """The k chunks whose meaning is closest to the question, best first."""
    found = collection.query(query_embeddings=[embed(question)], n_results=k)
    return [
        # Cosine distance is 1 - similarity, so turn it back into similarity.
        {"id": id_, "text": text, "score": round(1 - distance, 4), **metadata}
        for id_, text, distance, metadata in zip(
            found["ids"][0], found["documents"][0], found["distances"][0], found["metadatas"][0]
        )
    ]


def main():
    if len(sys.argv) == 1:
        collection = build_index(chromadb.PersistentClient(path=str(INDEX)), load_chunks())
        print(f"{collection.count()} chunks indexed in {INDEX.relative_to(ROOT)}")
        return
    for result in vector_search(open_index(), " ".join(sys.argv[1:])):
        print(f"{result['score']:.3f}  {result['title']} | {result['heading']}")


if __name__ == "__main__":
    main()
