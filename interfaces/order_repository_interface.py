from abc import ABC, abstractmethod


class OrderRepositoryInterface(ABC):
    @abstractmethod
    def save_order(self, order, order_items):
        raise NotImplementedError

    @abstractmethod
    def list_orders(self):
        raise NotImplementedError

    @abstractmethod
    def list_order_items(self, order_id):
        raise NotImplementedError

    @abstractmethod
    def count_orders(self):
        raise NotImplementedError

    @abstractmethod
    def get_total_sales(self):
        raise NotImplementedError
