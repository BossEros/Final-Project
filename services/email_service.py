import os
import smtplib
from email.message import EmailMessage
from email.utils import formataddr

from interfaces.email_service_interface import EmailService


class SmtpEmailService(EmailService):
    def __init__(self, environment=None):
        self.environment = environment or os.environ

    def _get_environment_value(self, *variable_names):
        for variable_name in variable_names:
            value = self.environment.get(variable_name, "").strip()
            if value:
                return value
        return ""

    def send_order_receipt(self, customer_email, subject, body, html_body=None):
        smtp_host = self._get_environment_value("SMTP_HOST")
        smtp_port = self._get_environment_value("SMTP_PORT")
        smtp_username = self._get_environment_value("SMTP_USERNAME", "SMTP_USER")
        smtp_password = self._get_environment_value("SMTP_PASSWORD")
        from_email = self._get_environment_value(
            "SMTP_FROM_EMAIL",
            "EMAIL_FROM",
            "SMTP_USERNAME",
            "SMTP_USER",
        )
        from_name = self._get_environment_value("EMAIL_FROM_NAME")

        missing_fields = [
            field_name
            for field_name, field_value in {
                "SMTP_HOST": smtp_host,
                "SMTP_PORT": smtp_port,
                "SMTP_USERNAME or SMTP_USER": smtp_username,
                "SMTP_PASSWORD": smtp_password,
                "SMTP_FROM_EMAIL or EMAIL_FROM": from_email,
            }.items()
            if not field_value
        ]

        if missing_fields:
            return False, "Missing SMTP settings: " + ", ".join(missing_fields)

        try:
            port = int(smtp_port)
        except ValueError:
            return False, "SMTP_PORT must be a whole number"

        message = EmailMessage()
        message["From"] = formataddr((from_name, from_email)) if from_name else from_email
        message["To"] = customer_email
        message["Subject"] = subject
        message.set_content(body)
        if html_body:
            message.add_alternative(html_body, subtype="html")

        try:
            if port == 465:
                with smtplib.SMTP_SSL(smtp_host, port, timeout=15) as smtp_server:
                    smtp_server.login(smtp_username, smtp_password)
                    smtp_server.send_message(message)
            else:
                with smtplib.SMTP(smtp_host, port, timeout=15) as smtp_server:
                    smtp_server.starttls()
                    smtp_server.login(smtp_username, smtp_password)
                    smtp_server.send_message(message)
        except Exception as error:
            return False, str(error)

        return True, "Email sent"
