import pytest
import news_fetcher


def test_fetch_news_raises_without_api_key(monkeypatch):
    monkeypatch.setattr(news_fetcher, "NEWS_API_KEY", None)

    with pytest.raises(ValueError, match="NEWS_API_KEY"):
        news_fetcher.fetch_news()


def test_fetch_news_returns_articles(monkeypatch):
    monkeypatch.setattr(news_fetcher, "NEWS_API_KEY", "test-key")

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"articles": [{"title": "Story 1"}]}

    monkeypatch.setattr(news_fetcher.requests, "get", lambda *a, **kw: FakeResponse())

    articles = news_fetcher.fetch_news(page_size=10)
    assert articles == [{"title": "Story 1"}]