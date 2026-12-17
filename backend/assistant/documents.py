"""Downloads official advice pages and cuts them into passages.

The list of pages is fixed. The assistant can only read what is on it.
"""

import re

import requests
from bs4 import BeautifulSoup
from django.db import transaction

from .embeddings import embed_passages
from .models import Document, Passage

PUBLISHER = "Parks Victoria"
# The text is CC BY 4.0. Images are not, so we only keep text.
# See https://www.parks.vic.gov.au/legal
LICENCE = "CC BY 4.0"

SITE = "https://www.parks.vic.gov.au"
TIPS = f"{SITE}/get-into-nature/safety-in-nature/visitor-safety-tips-in-parks"
HIKING = f"{SITE}/things-to-do/hiking-and-bushwalking/choose-the-right-hike"
PAGES = [
    f"{SITE}/projects/southwest-victoria/Mount-Buangor-National-Park-fire-recovery",
    f"{HIKING}/top-tips-for-enjoying-a-safe-hike",
    f"{HIKING}/how-walking-tracks-are-rated",
    f"{TIPS}/be-bushfire-aware",
    f"{TIPS}/storms-and-floods",
    f"{TIPS}/campfire-safety",
]

# Long sections are split, so a source points at a few lines and not a whole page.
MAX_PASSAGE_CHARACTERS = 900

HEADINGS = ["h1", "h2", "h3", "h4"]
END_OF_PAGE = {"Related news", "Back To Top"}


def fetch_page(url):
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    page = read_page(response.content)
    if not page["passages"]:
        raise RuntimeError(f"No text found at {url}. The page layout may have changed.")
    return {"url": url, **page}


def read_page(html):
    """Turn a web page into a title and a list of passages."""
    main = BeautifulSoup(html, "html.parser").find("main")
    for tag in main(["script", "style", "nav", "svg", "form"]):
        tag.decompose()

    title = next(
        text for text in (clean(tag.get_text(" ")) for tag in main("h1")) if text
    )
    started = False
    heading = ""
    lines = []
    sections = []
    for tag in main.find_all([*HEADINGS, "p", "li"]):
        text = clean(tag.get_text(" "))
        if text in END_OF_PAGE:
            break
        if tag.name == "h1" and text == title:
            started = True  # everything before the title is menus and banners
            continue
        # A list item can hold a paragraph. Keep the outer one only.
        if not started or not text or tag.find_parent("li"):
            continue
        if tag.name in HEADINGS:
            sections.append((heading, lines))
            heading, lines = text, []
        else:
            lines.append(text)
    sections.append((heading, lines))

    return {
        "title": title,
        "passages": [
            {"heading": heading, "text": text}
            for heading, lines in sections
            for text in split(lines)
        ],
    }


def clean(text):
    return re.sub(r"\s+", " ", text).strip()


def split(lines):
    """Join lines into passages, without cutting a line in half."""
    passage = ""
    for line in lines:
        if passage and len(passage) + len(line) > MAX_PASSAGE_CHARACTERS:
            yield passage
            passage = ""
        passage = f"{passage}\n{line}".strip()
    if passage:
        yield passage


@transaction.atomic
def load_documents(pages, fetched_at):
    Document.objects.all().delete()
    for page in pages:
        document = Document.objects.create(
            url=page["url"],
            title=page["title"],
            publisher=PUBLISHER,
            licence=LICENCE,
            fetched_at=fetched_at,
        )
        # Include the titles, because a passage alone may not say what it is about.
        embeddings = embed_passages(
            f"{page['title']}: {passage['heading']}\n{passage['text']}"
            for passage in page["passages"]
        )
        Passage.objects.bulk_create(
            Passage(document=document, position=position, embedding=embedding, **passage)
            for position, (passage, embedding) in enumerate(
                zip(page["passages"], embeddings, strict=True)
            )
        )
