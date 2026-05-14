from interfaces.customer_repository_interface import CustomerRepositoryInterface
from repositories.repository_mappers import customer_from_row


class CustomerRepository(CustomerRepositoryInterface):
    def __init__(self, connection):
        self.connection = connection

    def save_customer(self, customer):
        self.connection.execute(
            """
            INSERT INTO customers (customer_id, name, email)
            VALUES (?, ?, ?)
            """,
            (customer.customer_id, customer.name, customer.email),
        )

    def update_customer(self, customer):
        self.connection.execute(
            """
            UPDATE customers
            SET name = ?
            WHERE customer_id = ?
            """,
            (customer.name, customer.customer_id),
        )

    def get_customer_by_email(self, email):
        row = self.connection.execute(
            """
            SELECT customer_id, name, email
            FROM customers
            WHERE email = ?
            """,
            (email,),
        ).fetchone()
        return customer_from_row(row)
