import json

import httpx

from coursecite.download import DELAY_SECONDS, SOURCES, download_all, page_path

SOURCE_LIST = [
    {"type": "course", "url": "https://example.test/one"},
    {"type": "course", "url": "https://example.test/two"},
    {"type": "course", "url": "https://example.test/three"},
]


def fake_client(requests, status=200, headers=None):
    """A client that answers from memory, so tests never touch the real site."""

    def answer(request):
        requests.append(str(request.url))
        return httpx.Response(status, headers=headers, text="<h1>made-up page</h1>")

    return httpx.Client(transport=httpx.MockTransport(answer))


def test_waits_between_requests(tmp_path):
    requests, waits = [], []
    download_all(SOURCE_LIST, fake_client(requests), tmp_path, waits.append)
    assert len(requests) == 3
    assert waits == [DELAY_SECONDS, DELAY_SECONDS]
    assert DELAY_SECONDS >= 1


def test_saved_pages_are_not_requested_again(tmp_path):
    requests = []
    client = fake_client(requests)
    download_all(SOURCE_LIST, client, tmp_path, lambda seconds: None)
    saved, skipped, failed = download_all(SOURCE_LIST, client, tmp_path, lambda seconds: None)
    assert len(requests) == 3
    assert (len(saved), len(skipped), len(failed)) == (0, 3, 0)


def test_errors_and_redirects_are_not_saved(tmp_path):
    for status, headers in [(404, None), (302, {"location": "https://example.test/login"})]:
        client = fake_client([], status, headers)
        saved, _, failed = download_all(SOURCE_LIST, client, tmp_path, lambda seconds: None)
        assert (len(saved), len(failed)) == (0, 3)
        assert list(tmp_path.iterdir()) == []


def test_source_list_is_public_pages_with_unique_file_names():
    sources = json.loads(SOURCES.read_text(encoding="utf-8"))
    start = "https://www.cs.rutgers.edu/academics/undergraduate/"
    assert all(source["url"].startswith(start) for source in sources)
    assert len({page_path(source["url"]) for source in sources}) == len(sources)
