from abc import ABC, abstractmethod


class EmailLogRepositoryInterface(ABC):
    @abstractmethod
    def save_email_log(self, email_log):
        raise NotImplementedError

    @abstractmethod
    def get_latest_status_for_order(self, order_id):
        raise NotImplementedError

    @abstractmethod
    def list_email_logs(self):
        raise NotImplementedError
