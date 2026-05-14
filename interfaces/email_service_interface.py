from abc import ABC, abstractmethod


class EmailService(ABC):
    @abstractmethod
    def send_order_receipt(self, customer_email, subject, body, html_body=None):
        raise NotImplementedError
