"""Clean the saved pages and split them into chunks.

Run from the project folder:  python -m coursecite.chunk

Course pages are lists of labelled fields, so they are split by field group.
Degree and rules pages are normal articles, so they are split by heading.
Every chunk starts with its page title and heading, so it makes sense alone.
"""

import json
import re

from bs4 import BeautifulSoup

from coursecite.download import PAGES, ROOT, SOURCES, page_path

CHUNKS = ROOT / "data" / "chunks.jsonl"

# The embedding model reads up to 512 tokens, which is roughly 380 words.
# 220 leaves room for the title, and for course codes, which use many tokens.
MAX_WORDS = 220

# Which course page fields go in which chunk. Fields that are not listed here
# (learning goals, instructors, syllabus links, office hours) are left out.
COURSE_SECTIONS = {
    "Overview": ["Credits", "Semester(s) Offered", "SAS Core Curriculum Fulfillment", "Description", "Notes"],
    "Prerequisites": [
        "Prerequisite Information",
        "Course Links",
        "This course is a Pre-requisite for the Following Courses",
    ],
    "Topics and work": ["Topics", "Expected Work", "Exams"],
}

NO_PREREQUISITES = "This page does not list any prerequisites."
GRADE_RULE = 'A grade below a "C" in a prerequisite course'
# Some pages repeat the shared learning goals inside other fields.
SHARED_GOALS = "prepared to contribute to a rapidly changing field"

BLOCK_TAGS = ["p", "li", "ul", "ol", "div", "br", "h1", "h2", "h3", "h4", "h5", "h6", "tr"]
HEADING_TAGS = ["h2", "h3", "h4", "h5", "h6"]


def tidy(text):
    """Use one short form for course codes, and clean up spaces and long links."""
    text = re.sub(r"01:198:(\d{3})", r"CS\1", text)
    text = re.sub(r"\bCS (\d{3})\b", r"CS\1", text)
    text = re.sub(r"https?://\S{60,}", "(link on the page)", text)
    text = re.sub(r"\s+", " ", text)
    return re.sub(r" ([,.;])", r"\1", text).strip()


def lines_of(element):
    """The text of an element, with one line for each paragraph or list item."""
    for tag in element.find_all(BLOCK_TAGS):
        tag.insert_before("\n")
        tag.insert_after("\n")
    lines = (tidy(line) for line in re.split(r"\n\s*\n|\n", element.get_text()))
    return [line for line in lines if line]


def split_long(lines, max_words=MAX_WORDS):
    """Group lines into parts of at most max_words, cutting only between sentences."""
    pieces = []
    for line in lines:
        if len(line.split()) > max_words:
            pieces.extend(re.split(r"(?<=[.!?]) (?=[A-Z])", line))
        else:
            pieces.append(line)

    parts, current, count = [], [], 0
    for piece in pieces:
        words = len(piece.split())
        if current and count + words > max_words:
            parts.append("\n".join(current))
            current, count = [], 0
        current.append(piece)
        count += words
    if current:
        parts.append("\n".join(current))
    return parts


def read_fields(article):
    """The labelled fields of a course page, as {label: [lines]}."""
    fields = {}
    for entry in article.select(".field-entry"):
        label = entry.select_one(".field-label").get_text(strip=True).rstrip(":")
        fields[label] = lines_of(entry.select_one(".field-value"))
    return fields


def instructor_names(fields):
    """Last names from the instructor fields, so they can be removed elsewhere."""
    text = " ".join(fields.get("Instructor", []))
    return {name.split()[-1] for name in text.split(",") if name.strip()} - {"STAFF"}


def course_sections(article):
    """Yield (heading, lines) for a course page."""
    fields = read_fields(article)
    names = instructor_names(fields)

    def keep(line):
        return not any(re.search(rf"\b{re.escape(name)}\b", line) for name in names)

    for heading, labels in COURSE_SECTIONS.items():
        lines = []
        for label in labels:
            value = [line for line in fields.get(label, []) if keep(line)]
            if any(SHARED_GOALS in line for line in value):
                value = []
            if label == "Prerequisite Information" and not any(GRADE_RULE not in line for line in value):
                # Say so clearly. A missing field must not look like "none needed".
                value.insert(0, NO_PREREQUISITES)
            if value:
                lines.append(f"{label}: {value[0]}")
                lines.extend(value[1:])
        if lines:
            yield heading, lines


def article_sections(article):
    """Yield (heading, lines) for a degree or rules page, split at each heading."""
    for heading in article.find_all(HEADING_TAGS):
        text = tidy(heading.get_text())
        # Mark headings so they can be found again in the plain text.
        heading.string = f"@@{text}" if text else ""
    heading, lines = "", []
    for line in lines_of(article):
        if line.startswith("@@"):
            if lines:
                yield heading, lines
            heading, lines = line[2:], []
        else:
            lines.append(line)
    if lines:
        yield heading, lines


def chunk_page(html, source):
    """Turn one saved page into a list of chunks."""
    soup = BeautifulSoup(html, "html.parser")
    # "CS344 - Design...", "CS444-Topics..." and "CS461 Machine..." all become "CS344: ..."
    title = re.sub(r"^(CS\d{3})\s*-?\s*", r"\1: ", tidy(soup.title.get_text()))
    article = soup.select_one(".com-content-article")
    for tag in article(["script", "style", "h1"]):
        tag.decompose()

    sections = course_sections if source["type"] == "course" else article_sections
    name = source["url"].rstrip("/").split("/")[-1]
    chunks = []
    for heading, lines in sections(article):
        for part in split_long(lines):
            chunks.append(
                {
                    "id": f"{name}#{len(chunks) + 1}",
                    "url": source["url"],
                    "type": source["type"],
                    "title": title,
                    "heading": heading,
                    "text": "\n".join(filter(None, [title, heading, part])),
                }
            )
    return chunks


def main():
    chunks = []
    for source in json.loads(SOURCES.read_text(encoding="utf-8")):
        chunks.extend(chunk_page(page_path(source["url"], PAGES).read_bytes(), source))
    with CHUNKS.open("w", encoding="utf-8") as file:
        for chunk in chunks:
            file.write(json.dumps(chunk, ensure_ascii=False) + "\n")
    longest = max(len(chunk["text"].split()) for chunk in chunks)
    print(f"{len(chunks)} chunks saved to {CHUNKS.relative_to(ROOT)}, longest {longest} words")


if __name__ == "__main__":
    main()
