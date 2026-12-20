from types import SimpleNamespace
import summarizer


def test_summarize_article_returns_stripped_summary(monkeypatch):
    captured = {}

    def fake_create(**kwargs):
        captured.update(kwargs)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="  Clean summary.  "))]
        )

    monkeypatch.setattr(summarizer.client.chat.completions, "create", fake_create)

    result = summarizer.summarize_article({"title": "Big Event", "description": "Something happened."})

    assert result == "Clean summary."
    assert captured["model"] == "openai/gpt-oss-120b"
    assert "Big Event" in captured["messages"][0]["content"]