"""Contact-form notifications through the Resend HTTP API (https://resend.com/docs/api-reference/emails/send-email).

HTTP instead of SMTP because Render's free plan blocks outbound SMTP ports.
"""
import logging

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)
RESEND_URL = "https://api.resend.com/emails"


def _one_line(value: str, limit: int = 80) -> str:
    return " ".join(value.split())[:limit]


def send_contact_email(recipient: str, name: str, sender_email: str, message: str,
                       transport: httpx.BaseTransport | None = None) -> None:
    """Email a new contact message to the owner. Never raises: failures are logged."""
    settings = get_settings()
    if not settings.resend_api_key or not recipient:
        return
    reply_to = _one_line(sender_email, 320)
    payload = {
        "from": settings.resend_from,
        "to": [recipient],
        "subject": f"Portfolio message from {_one_line(name)}",
        "reply_to": reply_to,
        "text": f"Name: {_one_line(name)}\nEmail: {reply_to}\n\n{message}",
    }
    try:
        with httpx.Client(timeout=15.0, transport=transport) as client:
            response = client.post(RESEND_URL, json=payload, headers={"Authorization": f"Bearer {settings.resend_api_key}"})
        if response.status_code >= 400:
            logger.error("Resend rejected the contact notification (HTTP %s): %s", response.status_code, response.text[:300])
    except httpx.HTTPError as error:
        logger.error("Could not reach Resend: %s", type(error).__name__)
