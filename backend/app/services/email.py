"""SMTP email delivery helper for password reset OTP codes (Gmail App Password compatible)."""

import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr

from app.core.config import Settings

logger = logging.getLogger(__name__)


class EmailDeliveryError(Exception):
    """Raised when an outgoing email cannot be sent via SMTP."""


def is_smtp_configured(settings: Settings) -> bool:
    """Return True when minimum SMTP credentials are configured."""
    return bool(
        settings.smtp_host.strip()
        and settings.smtp_user.strip()
        and settings.smtp_password.strip()
    )


def _build_reset_message(
    to_email: str,
    code: str,
    expire_minutes: int,
    settings: Settings,
    language: str,
) -> EmailMessage:
    msg = EmailMessage()
    from_name = settings.smtp_from_name.strip() or "DigiLEx Support"
    msg["From"] = formataddr((from_name, settings.smtp_user.strip()))
    msg["To"] = to_email

    if language == "te":
        msg["Subject"] = "DigiLEx పాస్‌వర్డ్ రీసెట్ కోడ్"
        body = (
            "నమస్కారం,\n\n"
            f"మీ DigiLEx పాస్‌వర్డ్ రీసెట్ కోడ్: {code}\n\n"
            f"ఈ కోడ్ {expire_minutes} నిమిషాల్లో గడువు ముగుస్తుంది.\n"
            "మీరు ఈ అభ్యర్థన చేయకపోతే, ఈ ఇమెయిల్‌ను విస్మరించండి.\n\n"
            "— DigiLEx\n\n"
            f"Your DigiLEx password reset code is: {code} "
            f"(expires in {expire_minutes} minutes)."
        )
    else:
        msg["Subject"] = "Your DigiLEx password reset code"
        body = (
            "Hello,\n\n"
            f"Your DigiLEx password reset code is: {code}\n\n"
            f"This code expires in {expire_minutes} minutes.\n"
            "If you did not request a password reset, you can safely ignore this email.\n\n"
            "— DigiLEx"
        )

    msg.set_content(body)
    return msg


def send_password_reset_code(
    *,
    to_email: str,
    code: str,
    expire_minutes: int,
    settings: Settings,
    language: str = "en",
) -> None:
    """Send a 6-digit password reset code over SMTP using STARTTLS (or SSL on port 465).

    Never logs recipient addresses, OTP codes, message bodies, or SMTP credentials.
    """
    if not is_smtp_configured(settings):
        raise EmailDeliveryError("SMTP is not configured")

    message = _build_reset_message(
        to_email=to_email,
        code=code,
        expire_minutes=expire_minutes,
        settings=settings,
        language=language,
    )
    host = settings.smtp_host.strip()
    port = settings.smtp_port
    timeout = settings.smtp_timeout_seconds
    tls_context = ssl.create_default_context()

    try:
        if port == 465:
            with smtplib.SMTP_SSL(host, port, timeout=timeout, context=tls_context) as smtp:
                smtp.login(settings.smtp_user.strip(), settings.smtp_password)
                smtp.send_message(message)
        else:
            with smtplib.SMTP(host, port, timeout=timeout) as smtp:
                smtp.ehlo()
                smtp.starttls(context=tls_context)
                smtp.ehlo()
                smtp.login(settings.smtp_user.strip(), settings.smtp_password)
                smtp.send_message(message)
    except (smtplib.SMTPException, OSError) as exc:
        logger.warning("smtp_send_failed error_type=%s", type(exc).__name__)
        raise EmailDeliveryError("Failed to send password reset email") from exc
