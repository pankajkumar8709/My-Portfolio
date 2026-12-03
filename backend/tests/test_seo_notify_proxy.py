import json
from typing import Any

import httpx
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


def resend_transport(sent: list[httpx.Request], status: int = 200) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(request)
        return httpx.Response(status, json={"id": "email-1"} if status < 400 else {"message": "bad"})
    return httpx.MockTransport(handler)


def test_contact_email_skipped_without_resend_key(monkeypatch: pytest.MonkeyPatch) -> None:
    patch_settings(monkeypatch, notify)
    sent: list[httpx.Request] = []
    notify.send_contact_email("me@example.com", "Ann", "ann@example.com", "Hello there friend", transport=resend_transport(sent))
    assert sent == []


def test_contact_email_goes_to_resend_and_strips_newlines(monkeypatch: pytest.MonkeyPatch) -> None:
    patch_settings(monkeypatch, notify, resend_api_key="re_test", resend_from="Portfolio <onboarding@resend.dev>")
    sent: list[httpx.Request] = []
    notify.send_contact_email("me@example.com", "Ann\nBcc: evil@example.com", "ann@example.com\nX: y", "Hello\nthere",
                              transport=resend_transport(sent))
    request = sent[0]
    assert str(request.url) == "https://api.resend.com/emails"
    assert request.headers["authorization"] == "Bearer re_test"
    body = json.loads(request.content)
    assert body["to"] == ["me@example.com"]
    assert body["from"] == "Portfolio <onboarding@resend.dev>"
    assert "\n" not in body["subject"] and "\n" not in body["reply_to"]
    assert "bcc" not in body
    assert body["text"].endswith("Hello\nthere")  # the message body keeps its line breaks


@pytest.mark.parametrize("status", [401, 422, 500])
def test_contact_email_rejection_does_not_raise(monkeypatch: pytest.MonkeyPatch, status: int) -> None:
    patch_settings(monkeypatch, notify, resend_api_key="re_test")
    notify.send_contact_email("me@example.com", "Ann", "ann@example.com", "Hello there friend", transport=resend_transport([], status))


def test_contact_email_network_failure_does_not_raise(monkeypatch: pytest.MonkeyPatch) -> None:
    patch_settings(monkeypatch, notify, resend_api_key="re_test")

    def boom(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down", request=request)

    notify.send_contact_email("me@example.com", "Ann", "ann@example.com", "Hello there friend", transport=httpx.MockTransport(boom))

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
