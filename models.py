from abc import ABC, abstractmethod
from dataclasses import dataclass


class BusinessRecord(ABC):
    @property
    @abstractmethod
    def record_id(self):
        raise NotImplementedError

    @abstractmethod
    def display_label(self):
        raise NotImplementedError


@dataclass
class Product(BusinessRecord):
    product_id: str
    name: str
    price: float
    quantity_on_hand: int
    quantity_sold: int = 0
    is_active: bool = True

    @property
    def record_id(self):
        return self.product_id

    def display_label(self):
        return f"{self.name} - {self.price:.2f}"


@dataclass
class Customer(BusinessRecord):
    name: str
    email: str
    customer_id: str = ""

    @property
    def record_id(self):
        return self.customer_id

    def display_label(self):
        return f"{self.name} <{self.email}>"


@dataclass
class Order(BusinessRecord):
    order_id: str
    customer_id: str
    customer_name: str
    customer_email: str
    ordered_at: str
    total_amount: float

    @property
    def record_id(self):
        return self.order_id

    def display_label(self):
        return f"{self.order_id} - {self.customer_name}"


@dataclass
class OrderItem:
    order_id: str
    product_id: str
    product_name: str
    quantity: int
    unit_price: float
    line_total: float


@dataclass
class EmailLog:
    email_log_id: str
    order_id: str
    customer_email: str
    status: str
    message: str
    sent_at: str
