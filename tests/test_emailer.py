import pytest
import emailer


def test_send_email_raises_without_credentials(monkeypatch):
    monkeypatch.setattr(emailer, "EMAIL", None)
    monkeypatch.setattr(emailer, "EMAIL_APP_PASSWORD", None)

    with pytest.raises(ValueError, match="Email credentials"):
        emailer.send_email("Subject", "<p>Body</p>")


def test_send_email_logs_in_and_sends(monkeypatch):
    monkeypatch.setattr(emailer, "EMAIL", "me@example.com")
    monkeypatch.setattr(emailer, "EMAIL_APP_PASSWORD", "app-pass")

    calls = {}

    class FakeSMTP:
        def __init__(self, host, port):
            calls["host"] = host
            calls["port"] = port

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def login(self, user, password):
            calls["login"] = (user, password)

        def send_message(self, msg):
            calls["subject"] = msg["Subject"]
            calls["to"] = msg["To"]

    monkeypatch.setattr(emailer.smtplib, "SMTP_SSL", FakeSMTP)

    emailer.send_email("Top News", "<p>Hello</p>")

    assert calls["host"] == "smtp.gmail.com"
    assert calls["port"] == 465
    assert calls["login"] == ("me@example.com", "app-pass")
    assert calls["subject"] == "Top News"
    assert calls["to"] == "me@example.com"