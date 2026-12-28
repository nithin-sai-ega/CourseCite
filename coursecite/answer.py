"""Answer a question with links to the pages it came from, or say it was not found.

Run from the project folder:  python -m coursecite.answer "What do I need before CS344?"

    question -> search -> enough evidence?
                            yes -> answer -> check the source numbers -> show
                            no, first time -> reword the question -> search again
                            no, second time -> "I couldn't find that"
"""

import re
import sys
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from coursecite.search import open_index, vector_search

# Below this similarity, the best chunk is about something else. On the practice
# questions the lowest score was 0.66. Off-topic questions were mostly under 0.54.
MIN_SCORE = 0.58

# How many chunks the model gets. With 5 or 10, the practice question about machine
# learning courses missed two that were a little further down the list.
TOP_K = 15

NOT_FOUND = (
    "I couldn't find that in the Rutgers CS pages I have. "
    "For open seats and class times, check the Schedule of Classes. "
    "For advice about your own degree, ask a CS advisor."
)

# CS111 and CS112 are being replaced, but many course pages still name them.
# When a result does, these parts of the new sequence page are added to it.
OLD_COURSES = re.compile(r"\bCS11[12]\b")
REPLACEMENT_HEADINGS = ["Pre-Requisites", "For CS faculty and Partner programs", "For prospective CS majors"]


class State(TypedDict, total=False):
    question: str  # what the user typed
    query: str  # what is searched for, which may be reworded
    reworded: bool
    sources: list[dict]
    answer: str
    found: bool


def add_replacement_rules(collection, sources):
    """Add the CS111/CS112 replacement rules if a source mentions either course."""
    if not any(OLD_COURSES.search(source["text"]) for source in sources):
        return sources
    stored = collection.get(where={"heading": {"$in": REPLACEMENT_HEADINGS}})
    have = {source["id"] for source in sources}
    extra = [
        {"id": id_, "text": text, **metadata}
        for id_, text, metadata in zip(stored["ids"], stored["documents"], stored["metadatas"])
        if id_ not in have
    ]
    return sources + extra


def cited_numbers(answer):
    """Every source number in the answer. Understands [1], [1][2] and [1, 2]."""
    return {int(number) for group in re.findall(r"\[([\d,\s]+)\]", answer) for number in re.findall(r"\d+", group)}


def citations_are_valid(answer, sources):
    """True if there is at least one source number, and every number is a real source."""
    numbers = cited_numbers(answer)
    return bool(numbers) and all(1 <= number <= len(sources) for number in numbers)


def build_graph(collection, model, search=vector_search, k=TOP_K):
    """Connect the steps. The model and search are passed in, so tests can use fake ones."""

    def search_step(state):
        return {"sources": search(collection, state.get("query") or state["question"], k)}

    def answer_step(state):
        sources = add_replacement_rules(collection, state["sources"])
        reply = model.answer(state["question"], sources)
        return {"sources": sources, "answer": reply.answer, "found": reply.found}

    def reword_step(state):
        return {"query": model.reword(state["question"]), "reworded": True}

    def refuse_step(state):
        return {"answer": NOT_FOUND, "found": False, "sources": []}

    def try_again_or_refuse(state):
        return "refuse" if state.get("reworded") else "reword"

    def after_search(state):
        enough = state["sources"] and state["sources"][0]["score"] >= MIN_SCORE
        return "answer" if enough else try_again_or_refuse(state)

    def after_answer(state):
        if not state["found"]:
            return try_again_or_refuse(state)
        # An answer without valid source numbers cannot be trusted, so it is not shown.
        return END if citations_are_valid(state["answer"], state["sources"]) else "refuse"

    graph = StateGraph(State)
    graph.add_node("search", search_step)
    graph.add_node("answer", answer_step)
    graph.add_node("reword", reword_step)
    graph.add_node("refuse", refuse_step)
    graph.add_edge(START, "search")
    graph.add_conditional_edges("search", after_search, ["answer", "reword", "refuse"])
    graph.add_conditional_edges("answer", after_answer, [END, "reword", "refuse"])
    graph.add_edge("reword", "search")
    graph.add_edge("refuse", END)
    return graph.compile()


def show(result):
    """The answer as text, followed by the sources it uses."""
    lines = [result["answer"]]
    if result["found"]:
        lines.append("")
        for number in sorted(cited_numbers(result["answer"])):
            source = result["sources"][number - 1]
            heading = f", {source['heading']}" if source["heading"] else ""
            lines.append(f"[{number}] {source['title']}{heading}\n    {source['url']}")
    return "\n".join(lines)


def main():
    from coursecite.model import Claude

    question = " ".join(sys.argv[1:])
    if not question:
        sys.exit('Add a question, for example: python -m coursecite.answer "What do I need before CS344?"')
    print(show(build_graph(open_index(), Claude()).invoke({"question": question})))


if __name__ == "__main__":
    main()
