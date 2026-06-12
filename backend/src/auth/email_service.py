"""Envio de e-mails transacionais (SMTP ou log em desenvolvimento)."""

import logging
import smtplib
from email.message import EmailMessage

from src.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


def send_password_reset_email(to_email: str, reset_url: str) -> None:
    subject = "Recuperação de senha — Tô de Olho"
    body = (
        f"Você solicitou a redefinição de senha.\n\n"
        f"Acesse o link abaixo (válido por {settings.password_reset_expire_minutes} minutos):\n"
        f"{reset_url}\n\n"
        f"Se não foi você, ignore este e-mail."
    )

    if not settings.smtp_host:
        logger.info("[DEV] Password reset link for %s: %s", to_email, reset_url)
        return

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.smtp_from_email
    msg["To"] = to_email
    msg.set_content(body)

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
        if settings.smtp_use_tls:
            server.starttls()
        if settings.smtp_user:
            server.login(settings.smtp_user, settings.smtp_password)
        server.send_message(msg)

    logger.info("Password reset email sent to %s", to_email)
