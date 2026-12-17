from assistant.documents import MAX_PASSAGE_CHARACTERS, read_page

PAGE = """
<body><nav><p>Menu</p></nav><main>
  <h1></h1><h3>This area is closed</h3><p>A banner that is hidden on the real page</p>
  <h1>Hiking safety</h1>
  <p>Choose&nbsp;a walk   that suits you.</p>
  <h2>What to pack</h2>
  <ul><li>Water</li><li><p>A first aid kit</p></li></ul>
  <h3>Related news</h3><p>A new pier has opened.</p>
</main></body>
"""


def test_keeps_the_text_and_drops_menus_banners_and_news():
    assert read_page(PAGE) == {
        "title": "Hiking safety",
        "passages": [
            {"heading": "", "text": "Choose a walk that suits you."},
            {"heading": "What to pack", "text": "Water\nA first aid kit"},
        ],
    }


def test_long_sections_are_split_between_lines():
    line = "x" * 400
    page = f"<main><h1>Title</h1>{f'<p>{line}</p>' * 5}</main>"

    passages = read_page(page)["passages"]

    assert [passage["text"].count(line) for passage in passages] == [2, 2, 1]
    assert all(len(passage["text"]) <= MAX_PASSAGE_CHARACTERS for passage in passages)
