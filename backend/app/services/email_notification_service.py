import logging
import smtplib
from email.message import EmailMessage
from email.mime.application import MIMEApplication

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailNotificationService:
    """Service für das Versenden von E-Mail-Benachrichtigungen."""

    def send_notification(self, to_email: str, subject: str, body: str) -> bool:
        """
        Sendet eine E-Mail-Benachrichtigung.

        - Liest SMTP-Konfiguration aus app.core.config.settings.
        - Wenn SMTP nicht konfiguriert (smtp_user leer): gibt False zurück.
        - Sonst: verbindet zu SMTP_HOST:SMTP_PORT, startet TLS,
          loggt sich ein, sendet E-Mail.
        - Gibt True bei Erfolg, False bei Fehler zurück.
        """
        if not settings.smtp_user or not settings.smtp_user.strip():
            logger.warning("SMTP nicht konfiguriert: Kein smtp_user gesetzt.")
            return False

        try:
            smtp_host = settings.smtp_host or ""
            smtp_port = settings.smtp_port or 587
            smtp_user = settings.smtp_user
            smtp_password = settings.smtp_password or ""
            smtp_from = settings.smtp_from or smtp_user

            if not smtp_host:
                logger.warning("SMTP nicht konfiguriert: Kein smtp_host gesetzt.")
                return False

            message = EmailMessage()
            message["From"] = smtp_from
            message["To"] = to_email
            message["Subject"] = subject
            message.set_content(body)

            with smtplib.SMTP(smtp_host, smtp_port) as server:
                server.ehlo()
                server.starttls()
                server.login(smtp_user, smtp_password)
                server.send_message(message)

            return True
        except Exception as exc:
            logger.exception("SMTP-E-Mail konnte nicht gesendet werden: %s", exc)
            return False

    def send_agent_finished(
        self,
        to_email: str,
        document_name: str,
        document_id: str,
        comparisons_ok: int,
        comparisons_gelb: int,
        comparisons_rot: int,
        pdf_bytes: bytes | None = None,
    ) -> bool:
        """
        Sendet eine E-Mail, wenn der Agent fertig ist.

        Betreff: f"VOB-Check: {document_name} verarbeitet"
        Body: f"Der Agent hat {document_name} verarbeitet.\n\n"
              f"Ergebnisse:\n"
              f"- {comparisons_ok + comparisons_gelb + comparisons_rot} Positionen geprüft\n"
              f"- {comparisons_ok} OK\n"
              f"- {comparisons_gelb} Gelb (prüfen)\n"
              f"- {comparisons_rot} Rot (Verstoß)\n\n"

              f"Zur App: http://127.0.0.1:3000/documents/{document_id}/comparisons\n\n"
              f"VOB-Check"
        """
        subject = f"VOB-Check: {document_name} verarbeitet"
        body = (
            f"Der Agent hat {document_name} verarbeitet.\n\n"
            "Ergebnisse:\n"
            f"- {comparisons_ok + comparisons_gelb + comparisons_rot} Positionen geprüft\n"
            f"- {comparisons_ok} OK\n"
            f"- {comparisons_gelb} Gelb (prüfen)\n"
            f"- {comparisons_rot} Rot (Verstoß)\n\n"
            f"Zur App: http://127.0.0.1:3000/documents/{document_id}/comparisons\n\n"
            "VOB-Check"
        )

        try:
            from email.mime.multipart import MIMEMultipart
            from email.mime.text import MIMEText
            from email.mime.application import MIMEApplication

            smtp_host = settings.smtp_host or ""
            smtp_port = settings.smtp_port or 587
            smtp_user = settings.smtp_user
            smtp_password = settings.smtp_password or ""
            smtp_from = settings.smtp_from or smtp_user

            if not settings.smtp_user or not settings.smtp_user.strip():
                logger.warning("SMTP nicht konfiguriert: Kein smtp_user gesetzt.")
                return False

            if not smtp_host:
                logger.warning("SMTP nicht konfiguriert: Kein smtp_host gesetzt.")
                return False

            message = MIMEMultipart()
            message["From"] = smtp_from
            message["To"] = to_email
            message["Subject"] = subject

            message.attach(MIMEText(body, "plain"))

            if pdf_bytes is not None:
                attachment = MIMEApplication(pdf_bytes, _subtype="pdf")
                attachment.add_header(
                    "Content-Disposition",
                    "attachment",
                    filename=f"pruefbericht_{document_id[:8]}.pdf",
                )
                message.attach(attachment)

            with smtplib.SMTP(smtp_host, smtp_port) as server:
                server.ehlo()
                server.starttls()
                server.login(smtp_user, smtp_password)
                server.send_message(message)

            return True
        except Exception as exc:
            logger.exception("SMTP-E-Mail konnte nicht gesendet werden: %s", exc)
            return False


# Singleton
email_notification_service = EmailNotificationService()
