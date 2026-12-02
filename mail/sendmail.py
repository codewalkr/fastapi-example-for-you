import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr

from fastapi import HTTPException, status

from config.settings import settings

def send_email_or_500(subject: str, body: str, recipients: list[str],
                      reply_to: list[str] | None = None) -> None:
    # In development, print the email instead of sending it
    if settings.CONF_MAIL_DEV_MODE:
        print(f"--- Email (dev mode, not sent) ---\n"
              f"To: {', '.join(recipients)}\nSubject: {subject}\n\n{body}\n"
              f"----------------------------------")
        return

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = formataddr((settings.CONF_MAIL_FROM_NAME, settings.CONF_MAIL_FROM))
    message["To"] = ", ".join(recipients)
    if reply_to:
        message["Reply-To"] = ", ".join(reply_to)
    message.set_content(body)

    try:
        tls = ssl.create_default_context()
        if settings.CONF_MAIL_PORT == 465:
            # Port 465: the connection is encrypted from the start
            smtp = smtplib.SMTP_SSL(settings.CONF_MAIL_SERVER, settings.CONF_MAIL_PORT, context=tls, timeout=10)
        else:
            # Port 587 (or 25): connect, then upgrade to TLS with STARTTLS
            smtp = smtplib.SMTP(settings.CONF_MAIL_SERVER, settings.CONF_MAIL_PORT, timeout=10)
            if settings.CONF_MAIL_STARTTLS:
                smtp.starttls(context=tls)
        with smtp:
            if settings.CONF_MAIL_USERNAME:
                smtp.login(settings.CONF_MAIL_USERNAME, settings.CONF_MAIL_PASSWORD)
            smtp.send_message(message)
    except (smtplib.SMTPException, OSError):
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="Sorry, the email could not be sent.")
