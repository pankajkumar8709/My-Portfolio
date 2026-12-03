import smtplib
from typing import Any, ClassVar, Self

import pytest
from starlette.requests import Request

from app.core import ratelimit
from app.core.config import Settings
from app.models import Profile
from app.services import notify
from app.services.seo import PageMeta, inject_head, render_head


def make_request(headers: dict[str, str], host: str = "10.0.0.1") -> Request:
    raw = [(key.lower().encode(), value.encode()) for key, value in headers.items()]
    return Request({"type": "http", "headers": raw, "client": (host, 1234), "method": "GET", "path": "/"})


def patch_settings(monkeypatch: pytest.MonkeyPatch, module: Any, **values: Any) -> None:
    monkeypatch.setattr(module, "get_settings", lambda: Settings(_env_file=None, **values))


def test_client_ip_ignores_forwarded_header_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    patch_settings(monkeypatch, ratelimit)
    assert ratelimit.client_ip(make_request({"X-Forwarded-For": "1.2.3.4"})) == "10.0.0.1"


def test_client_ip_uses_trusted_proxy_hop(monkeypatch: pytest.MonkeyPatch) -> None:
    patch_settings(monkeypatch, ratelimit, trusted_proxy_count=1)
    request = make_request({"X-Forwarded-For": "6.6.6.6, 1.2.3.4"})
    assert ratelimit.client_ip(request) == "1.2.3.4"


def test_client_ip_falls_back_when_header_too_short(monkeypatch: pytest.MonkeyPatch) -> None:
    patch_settings(monkeypatch, ratelimit, trusted_proxy_count=2)
    assert ratelimit.client_ip(make_request({"X-Forwarded-For": "1.2.3.4"})) == "10.0.0.1"


class FakeSMTP:
    sent: ClassVar[list[Any]] = []

    def __init__(self, host: str, port: int, timeout: int) -> None:
        self.host = host

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def starttls(self) -> None:
        return None

    def login(self, user: str, password: str) -> None:
        return None

    def send_message(self, message: Any) -> None:
        FakeSMTP.sent.append(message)


def test_contact_email_skipped_without_smtp_host(monkeypatch: pytest.MonkeyPatch) -> None:
    patch_settings(monkeypatch, notify)
    FakeSMTP.sent.clear()
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    notify.send_contact_email("me@example.com", "Ann", "ann@example.com", "Hello there friend")
    assert FakeSMTP.sent == []


def test_contact_email_sent_and_strips_header_newlines(monkeypatch: pytest.MonkeyPatch) -> None:
    patch_settings(monkeypatch, notify, smtp_host="smtp.example.com", smtp_user="u", smtp_password="p")
    FakeSMTP.sent.clear()
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    notify.send_contact_email("me@example.com", "Ann\nBcc: evil@example.com", "ann@example.com", "Hello there friend")
    message = FakeSMTP.sent[0]
    assert message["To"] == "me@example.com"
    assert "\n" not in message["Subject"]
    assert message["Bcc"] is None


def test_contact_email_failure_does_not_raise(monkeypatch: pytest.MonkeyPatch) -> None:
    patch_settings(monkeypatch, notify, smtp_host="smtp.example.com")

    def boom(*args: object, **kwargs: object) -> None:
        raise OSError("down")

    monkeypatch.setattr(smtplib, "SMTP", boom)
    notify.send_contact_email("me@example.com", "Ann", "ann@example.com", "Hello there friend")


def make_profile() -> Profile:
    return Profile(
        id=1, full_name="Ann <Dev>", headline="Dev", subheadline="x", typed_titles=[], about_md="", email="a@b.co",
        location="Here", github_url="https://github.com/ann", linkedin_url="https://linkedin.com/in/ann",
        photo_path=None, resume_path=None, open_to_work=True, meta_title="Ann | Dev", meta_description="Hi",
    )


def test_render_head_escapes_and_includes_share_tags() -> None:
    meta = PageMeta('Ann "Dev"', "A <b>bio</b>", "/", "/og-image.png")
    head = render_head(meta, make_profile(), "https://example.com")
    assert '<link rel="canonical" href="https://example.com/" />' in head
    assert 'property="og:image" content="https://example.com/og-image.png"' in head
    assert "&lt;b&gt;" in head and "<b>" not in head
    assert "application/ld+json" in head


def test_render_head_noindex_has_no_share_tags() -> None:
    head = render_head(PageMeta("Admin", "", "/admin", "/og-image.png", noindex=True), make_profile(), "https://example.com")
    assert "noindex" in head and "og:title" not in head


def test_inject_head_replaces_title_and_description() -> None:
    html = '<head><title>Old</title><meta name="description" content="old" /></head>'
    result = inject_head(html, "<title>New</title>")
    assert "Old" not in result and "old" not in result and result.count("<title>") == 1
