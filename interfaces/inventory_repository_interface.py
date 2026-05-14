from abc import ABC, abstractmethod


class InventoryRepositoryInterface(ABC):
    @abstractmethod
    def save_product(self, product):
        raise NotImplementedError

    @abstractmethod
    def update_product(self, product):
        raise NotImplementedError

    @abstractmethod
    def get_product(self, product_id):
        raise NotImplementedError

    @abstractmethod
    def list_products(self, include_inactive=False):
        raise NotImplementedError

    @abstractmethod
    def has_order_items(self, product_id):
        raise NotImplementedError

    @abstractmethod
    def delete_product(self, product_id):
        raise NotImplementedError

    @abstractmethod
    def record_sale(self, product_id, quantity):
        raise NotImplementedError

    @abstractmethod
    def count_active_products(self):
        raise NotImplementedError

    @abstractmethod
    def count_low_stock_products(self, low_stock_quantity):
        raise NotImplementedError
