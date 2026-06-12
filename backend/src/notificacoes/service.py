"""
Radar Reputacional — Notification Service
"""

import logging

import httpx

from src.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


async def enviar_notificacao_alerta(alerta_payload: dict) -> None:
    """
    Sends alert notifications through optional channels.
    """
    await _enviar_webhook(alerta_payload)
    await _enviar_telegram(alerta_payload)


async def _enviar_webhook(alerta_payload: dict) -> None:
    if not settings.alerta_webhook_url:
        return
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            await client.post(settings.alerta_webhook_url, json=alerta_payload)
    except Exception as exc:
        logger.warning("Falha ao enviar webhook de alerta: %s", exc)


async def _enviar_telegram(alerta_payload: dict) -> None:
    if not settings.telegram_bot_token or not settings.telegram_chat_id:
        return

    titulo = alerta_payload.get("titulo", "Alerta reputacional")
    descricao = alerta_payload.get("descricao", "")
    severidade = alerta_payload.get("severidade", "medio")
    pessoa_id = alerta_payload.get("pessoa_id", "-")

    texto = (
        f"🚨 Alerta Tô de Olho\n"
        f"Pessoa: {pessoa_id}\n"
        f"Severidade: {severidade}\n"
        f"Título: {titulo}\n"
        f"Descrição: {descricao}"
    )

    endpoint = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            await client.post(
                endpoint,
                json={
                    "chat_id": settings.telegram_chat_id,
                    "text": texto,
                },
            )
    except Exception as exc:
        logger.warning("Falha ao enviar notificação Telegram: %s", exc)
