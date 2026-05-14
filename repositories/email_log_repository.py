from interfaces.email_log_repository_interface import EmailLogRepositoryInterface
from repositories.repository_mappers import email_log_from_row


class EmailLogRepository(EmailLogRepositoryInterface):
    def __init__(self, connection):
        self.connection = connection

    def save_email_log(self, email_log):
        self.connection.execute(
            """
            INSERT INTO email_logs (
                email_log_id,
                order_id,
                customer_email,
                status,
                message,
                sent_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                email_log.email_log_id,
                email_log.order_id,
                email_log.customer_email,
                email_log.status,
                email_log.message,
                email_log.sent_at,
            ),
        )

    def get_latest_status_for_order(self, order_id):
        row = self.connection.execute(
            """
            SELECT email_log_id, order_id, customer_email, status, message, sent_at
            FROM email_logs
            WHERE order_id = ?
            ORDER BY sent_at DESC
            LIMIT 1
            """,
            (order_id,),
        ).fetchone()

        if row is None:
            return "not sent"

        return row["status"]

    def list_email_logs(self):
        rows = self.connection.execute(
            """
            SELECT email_log_id, order_id, customer_email, status, message, sent_at
            FROM email_logs
            ORDER BY sent_at DESC
            """
        ).fetchall()
        return [email_log_from_row(row) for row in rows]
