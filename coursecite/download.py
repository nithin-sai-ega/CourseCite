"""Save each page in sources.json to data/pages/, once.

Run from the project folder:  python -m coursecite.download
"""

import json
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "sources.json"
PAGES = ROOT / "data" / "pages"
DELAY_SECONDS = 1.5


def page_path(url, folder=PAGES):
    """The last part of the address is the file name: .../b-s-degree -> b-s-degree.html"""
    return folder / (url.rstrip("/").split("/")[-1] + ".html")


def download_all(sources, client, folder=PAGES, sleep=time.sleep):
    """Download the pages that are not saved yet. Returns (saved, skipped, failed)."""
    folder.mkdir(parents=True, exist_ok=True)
    saved, skipped, failed = [], [], []
    asked_before = False

    for source in sources:
        url = source["url"]
        path = page_path(url, folder)
        if path.exists():
            skipped.append(url)
            continue

        if asked_before:
            sleep(DELAY_SECONDS)
        asked_before = True

        try:
            response = client.get(url)
            # Redirects are errors too: a moved page may lead to a login or
            # a different page, so a person should look at it.
            response.raise_for_status()
        except httpx.HTTPError as error:
            print(f"FAILED  {url}\n        {error}")
            failed.append(url)
            continue

        # Write to a temporary name first. If the program stops halfway, a
        # half-written file is never mistaken for a finished page.
        temporary = path.with_suffix(".part")
        temporary.write_bytes(response.content)
        temporary.replace(path)
        print(f"saved   {path.name}")
        saved.append(url)

    return saved, skipped, failed


def main():
    sources = json.loads(SOURCES.read_text(encoding="utf-8"))
    with httpx.Client(timeout=20) as client:
        saved, skipped, failed = download_all(sources, client)
    print(f"\n{len(saved)} saved, {len(skipped)} already saved, {len(failed)} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
