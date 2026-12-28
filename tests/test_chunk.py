from coursecite.chunk import MAX_WORDS, NO_PREREQUISITES, chunk_page, split_long, tidy

COURSE = {"type": "course", "url": "https://example.test/course-details/made-up"}
RULES = {"type": "rules", "url": "https://example.test/made-up-rules"}


def course_page(title="01:198:999 - Made-up Course", **fields):
    """A small page with the same structure as a real course page."""
    entries = "".join(
        f'<li class="field-entry"><span class="field-label">{label.replace("_", " ")}: </span>'
        f'<span class="field-value">{value}</span></li>'
        for label, value in fields.items()
    )
    return f"""<html><head><title>{title}</title></head><body>
        <nav>Site menu</nav>
        <div class="com-content-article"><h1>Course Details</h1><ul>{entries}</ul></div>
        <footer>Site footer</footer></body></html>"""


def rules_page(body):
    return f"""<html><head><title>Made-up Rules</title></head>
        <body><div class="com-content-article"><h1>Rules</h1>{body}</div></body></html>"""


def by_heading(chunks):
    return {chunk["heading"]: chunk["text"] for chunk in chunks}


def test_course_page_is_split_by_field_group():
    html = course_page(Credits="4", Description="<p>About robots.</p>", Prerequisite_Information="<p>01:198:112.</p>")
    chunks = by_heading(chunk_page(html, COURSE))
    assert list(chunks) == ["Overview", "Prerequisites"]
    assert "Credits: 4" in chunks["Overview"]
    assert "Prerequisite Information: CS112." in chunks["Prerequisites"]
    assert all(text.startswith("CS999: Made-up Course\n") for text in chunks.values())


def test_missing_and_blank_prerequisites_are_stated():
    blank = '<p>- A grade below a "C" in a prerequisite course will not satisfy that prerequisite requirement.</p>'
    for html in [course_page(Credits="4"), course_page(Credits="4", Prerequisite_Information=blank)]:
        assert NO_PREREQUISITES in by_heading(chunk_page(html, COURSE))["Prerequisites"]


def test_menus_instructors_and_learning_goals_are_removed():
    html = course_page(
        Instructor="Ada Example",
        Description="<p>About robots.</p><p>Taught by Prof. Example.</p>",
        Notes="Majors will be prepared to contribute to a rapidly changing field by studying.",
        Learning_Goals="Learn things.",
    )
    text = " ".join(chunk["text"] for chunk in chunk_page(html, COURSE))
    assert "About robots." in text
    for removed in ["Example", "rapidly changing", "Learn things", "Site menu", "Site footer"]:
        assert removed not in text


def test_very_short_course_page():
    chunks = chunk_page(course_page(Credits="3", Notes="No longer offered."), COURSE)
    assert "No longer offered." in by_heading(chunks)["Overview"]


def test_rules_page_is_split_by_heading():
    html = rules_page("<p>Start.</p><h2>First</h2><ul><li>One<ul><li>Two</li></ul></li></ul><h3> </h3><h3>Second</h3><p>Three</p>")
    chunks = by_heading(chunk_page(html, RULES))
    assert chunks == {
        "": "Made-up Rules\nStart.",
        "First": "Made-up Rules\nFirst\nOne\nTwo",
        "Second": "Made-up Rules\nSecond\nThree",
    }


def test_long_text_is_split_between_sentences():
    sentence = "This sentence has exactly seven words here. "
    parts = split_long([(sentence * 60).strip()])
    assert len(parts) > 1
    assert all(len(part.split()) <= MAX_WORDS and part.endswith(".") for part in parts)


def test_ids_are_unique_and_link_to_the_page():
    chunks = chunk_page(rules_page("<h2>A</h2><p>x</p><h2>B</h2><p>y</p>"), RULES)
    assert [chunk["id"] for chunk in chunks] == ["made-up-rules#1", "made-up-rules#2"]
    assert {chunk["url"] for chunk in chunks} == {RULES["url"]}


def test_course_codes_use_one_form():
    assert tidy("01:198:112 or CS 122 , and 01:640:152") == "CS112 or CS122, and 01:640:152"
