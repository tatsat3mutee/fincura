"""Email through Resend. Without RESEND_API_KEY nothing is sent and send() returns False."""
import asyncio
import html
import logging
import os

import resend

logger = logging.getLogger("fincura.mail")

FROM_EMAIL = os.environ.get("FROM_EMAIL", "noreply@fincura.app")
resend.api_key = os.environ.get("RESEND_API_KEY", "")


async def send(to: str, subject: str, name: str, body: str, link: str, button: str, foot: str) -> bool:
    if not resend.api_key:
        logger.warning("RESEND_API_KEY not set, email not sent: %s", subject)
        return False
    # The name is typed by whoever signs up, so it must never be read as HTML
    message = {
        "from": FROM_EMAIL, "to": to, "subject": subject,
        "html": (
            f"<p>Hi {html.escape(name)},</p><p>{html.escape(body)}</p>"
            f'<p><a href="{html.escape(link)}">{html.escape(button)}</a></p><p>{html.escape(foot)}</p>'
        ),
    }
    try:
        await asyncio.to_thread(resend.Emails.send, message)
        return True
    except Exception:
        logger.exception("Email failed: %s", subject)
        return False
