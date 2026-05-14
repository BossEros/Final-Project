from interfaces.order_repository_interface import OrderRepositoryInterface
from repositories.repository_mappers import order_from_row, order_item_from_row


class OrderRepository(OrderRepositoryInterface):
    def __init__(self, connection):
        self.connection = connection

    def save_order(self, order, order_items):
        self.connection.execute(
            """
            INSERT INTO orders (
                order_id,
                customer_id,
                customer_name,
                customer_email,
                ordered_at,
                total_amount
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                order.order_id,
                order.customer_id,
                order.customer_name,
                order.customer_email,
                order.ordered_at,
                order.total_amount,
            ),
        )

        for order_item in order_items:
            self.connection.execute(
                """
                INSERT INTO order_items (
                    order_id,
                    product_id,
                    product_name,
                    quantity,
                    unit_price,
                    line_total
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    order_item.order_id,
                    order_item.product_id,
                    order_item.product_name,
                    order_item.quantity,
                    order_item.unit_price,
                    order_item.line_total,
                ),
            )

    def list_orders(self):
        rows = self.connection.execute(
            """
            SELECT order_id, customer_id, customer_name, customer_email, ordered_at, total_amount
            FROM orders
            ORDER BY ordered_at DESC
            """
        ).fetchall()
        return [order_from_row(row) for row in rows]

    def list_order_items(self, order_id):
        rows = self.connection.execute(
            """
            SELECT order_id, product_id, product_name, quantity, unit_price, line_total
            FROM order_items
            WHERE order_id = ?
            ORDER BY product_name
            """,
            (order_id,),
        ).fetchall()
        return [order_item_from_row(row) for row in rows]

    def count_orders(self):
        row = self.connection.execute(
            "SELECT COUNT(*) AS order_count FROM orders"
        ).fetchone()
        return row["order_count"]

    def get_total_sales(self):
        row = self.connection.execute(
            "SELECT COALESCE(SUM(total_amount), 0) AS total_sales FROM orders"
        ).fetchone()
        return row["total_sales"]
