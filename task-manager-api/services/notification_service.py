"""Notificações com configuração injetada (sem credenciais no código)."""

import logging
import smtplib

from utils.time import utcnow

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, smtp_settings):
        self.smtp = smtp_settings
        self.notifications = []

    def send_email(self, to, subject, body):
        if not self.smtp.get("host") or not self.smtp.get("user") or not self.smtp.get("password"):
            logger.info("email.ignorado", extra={"motivo": "smtp não configurado"})
            return False
        try:
            server = smtplib.SMTP(self.smtp["host"], self.smtp["port"])
            server.starttls()
            server.login(self.smtp["user"], self.smtp["password"])
            server.sendmail(self.smtp["user"], to, f"Subject: {subject}\n\n{body}")
            server.quit()
            return True
        except Exception:
            logger.exception("email.falhou")
            return False

    def notify_task_assigned(self, user, task):
        if not user:
            return
        self.send_email(user.email, f"Nova task atribuída: {task.title}", f"Task {task.title} atribuída a {user.name}.")
        self.notifications.append({
            "type": "task_assigned",
            "user_id": user.id,
            "task_id": task.id,
            "timestamp": utcnow(),
        })
