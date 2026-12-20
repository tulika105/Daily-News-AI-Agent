from fastapi.testclient import TestClient
import app as app_module

client = TestClient(app_module.app)


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_run_agent_sends_email(monkeypatch):
    sent = {}

    monkeypatch.setattr(
        app_module,
        "fetch_news",
        lambda: [{"title": "Headline", "description": "Details", "url": "https://example.com"}],
    )
    monkeypatch.setattr(app_module, "summarize_article", lambda article: "Short summary.")
    monkeypatch.setattr(
        app_module,
        "send_email",
        lambda subject, body: sent.update({"subject": subject, "body": body}),
    )

    res = client.post("/run")

    assert res.status_code == 200
    assert res.json() == {"status": "sent", "articles_count": 1}
    assert sent["subject"] == "Top News"
    assert "Short summary." in sent["body"]


def test_run_agent_skips_when_no_valid_articles(monkeypatch):
    monkeypatch.setattr(app_module, "fetch_news", lambda: [])

    res = client.post("/run")

    assert res.status_code == 200
    assert res.json() == {"status": "skipped", "articles_count": 0}