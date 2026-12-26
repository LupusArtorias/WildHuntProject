"""Check the exact static site files exported from a Git commit or tree."""

import io
import subprocess
import sys
import tarfile
from html.parser import HTMLParser
from urllib.parse import unquote, urljoin, urlsplit

SITE = "https://release.invalid/project/"
HOMEPAGE = "index.html"
CREDITS = "attributions.html"
LEGACY_HOMEPAGE = "WildHuntProject/index.html"
RETIRED_PAGES = {
    "business.html", "challenge.html", "humanities.html", "medicine.html",
    "social-sciences.html", "stem.html",
}


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.ids = set()
        self.references = []
        self.redirects = []
        self.feed(html)

    def handle_starttag(self, tag, attributes):
        attributes = dict(attributes)
        if "id" in attributes:
            self.ids.add(attributes["id"])
        for attr in ("href", "src"):
            if attributes.get(attr):
                self.references.append((tag, attributes[attr]))
        if tag == "meta" and attributes.get("http-equiv", "").lower() == "refresh":
            _, _, target = attributes.get("content", "").partition("=")
            self.redirects.append(target.strip())


def check_release(tree):
    exported = subprocess.check_output(["git", "archive", "--format=tar", tree])
    with tarfile.open(fileobj=io.BytesIO(exported)) as archive:
        files = {member.name for member in archive if member.isfile()}
        pages = {
            name: Page(archive.extractfile(name).read().decode("utf-8"))
            for name in sorted(files)
            if name.endswith(".html")
        }

    problems = []
    for name in (HOMEPAGE, CREDITS, LEGACY_HOMEPAGE, "home.css", "images/wolf-portrait.jpeg"):
        if name not in files:
            problems.append(f"Missing release file: {name}")

    for name in sorted(files):
        if name in RETIRED_PAGES or name.startswith(("challenges/", "past/")):
            problems.append(f"Retired challenge file in release: {name}")

    expected_links = {
        HOMEPAGE: {("link", "home.css"), ("img", "images/wolf-portrait.jpeg")},
        CREDITS: {("a", "index.html")},
        LEGACY_HOMEPAGE: {("a", "../index.html")},
    }
    for name, references in expected_links.items():
        if name in pages:
            for _, reference in sorted(references.difference(pages[name].references)):
                problems.append(f"{name}: missing reference to {reference}")

    if LEGACY_HOMEPAGE in pages and pages[LEGACY_HOMEPAGE].redirects != ["../index.html"]:
        problems.append(f"{LEGACY_HOMEPAGE}: expected a redirect to ../index.html")

    for name, page in pages.items():
        for _, reference in page.references:
            target = urlsplit(urljoin(SITE + name, reference))
            if target.hostname != "release.invalid":
                continue
            if not target.path.startswith("/project/"):
                problems.append(f"{name}: {reference} breaks when hosted under a project path")
                continue
            path = unquote(target.path.removeprefix("/project/"))
            if not path or path.endswith("/"):
                path += HOMEPAGE
            if path not in files:
                problems.append(f"{name}: {reference} is missing from the release")
            elif target.fragment and path in pages and unquote(target.fragment) not in pages[path].ids:
                problems.append(f"{name}: {reference} points to a missing anchor")

    if problems:
        sys.exit("\n".join(problems))
    print(f"Release check passed for {tree}: {len(pages)} HTML pages, local links and assets, legacy redirect, and no retired challenge files.")


if __name__ == "__main__":
    check_release(sys.argv[1] if len(sys.argv) > 1 else "HEAD")
