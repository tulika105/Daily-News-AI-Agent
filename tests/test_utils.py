from utils import clean_and_select_articles


def test_clean_and_select_articles_filters_and_deduplicates():
    raw = [
        {"title": "Valid 1", "description": "Desc 1", "url": "https://example.com/1"},
        {"title": "Valid 1", "description": "Dup", "url": "https://example.com/dup"},
        {"title": "", "description": "No title", "url": "https://example.com/2"},
        {"title": "No desc", "description": None, "url": "https://example.com/3"},
        {"title": "Valid 2", "description": "Desc 2", "url": "https://example.com/4"},
    ]

    result = clean_and_select_articles(raw, limit=5)

    assert len(result) == 2
    assert [a["title"] for a in result] == ["Valid 1", "Valid 2"]


def test_clean_and_select_articles_respects_limit():
    raw = [
        {"title": f"Title {i}", "description": f"Desc {i}", "url": f"https://example.com/{i}"}
        for i in range(10)
    ]

    result = clean_and_select_articles(raw, limit=3)

    assert len(result) == 3