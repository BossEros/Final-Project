from abc import ABC, abstractmethod


class CustomerRepositoryInterface(ABC):
    @abstractmethod
    def save_customer(self, customer):
        raise NotImplementedError

    @abstractmethod
    def update_customer(self, customer):
        raise NotImplementedError

    @abstractmethod
    def get_customer_by_email(self, email):
        raise NotImplementedError
