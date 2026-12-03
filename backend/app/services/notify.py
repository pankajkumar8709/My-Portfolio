import logging
import smtplib
from email.message import EmailMessage

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def _one_line(value: str, limit: int = 80) -> str:
    return " ".join(value.split())[:limit]


def send_contact_email(recipient: str, name: str, sender_email: str, message: str) -> None:
    """Email a new contact message to the owner. Never raises: failures are logged."""
    settings = get_settings()
    if not settings.smtp_host or not recipient:
        return
    mail = EmailMessage()
    mail["Subject"] = f"Portfolio message from {_one_line(name)}"
    mail["From"] = settings.smtp_from or settings.smtp_user or recipient
    mail["To"] = recipient
    mail["Reply-To"] = _one_line(sender_email, 320)
    mail.set_content(f"Name: {_one_line(name)}\nEmail: {_one_line(sender_email, 320)}\n\n{message}")
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
            if settings.smtp_starttls:
                smtp.starttls()
            if settings.smtp_user:
                smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(mail)
    except (OSError, smtplib.SMTPException, ValueError):
        logger.exception("Could not send contact notification email")
