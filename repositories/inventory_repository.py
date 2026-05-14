from interfaces.inventory_repository_interface import InventoryRepositoryInterface
from repositories.repository_mappers import product_from_row


class InventoryRepository(InventoryRepositoryInterface):
    def __init__(self, connection):
        self.connection = connection

    def save_product(self, product):
        self.connection.execute(
            """
            INSERT INTO products (
                product_id,
                name,
                price,
                quantity_on_hand,
                quantity_sold,
                is_active
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                product.product_id,
                product.name,
                product.price,
                product.quantity_on_hand,
                product.quantity_sold,
                int(product.is_active),
            ),
        )

    def update_product(self, product):
        self.connection.execute(
            """
            UPDATE products
            SET name = ?,
                price = ?,
                quantity_on_hand = ?,
                quantity_sold = ?,
                is_active = ?
            WHERE product_id = ?
            """,
            (
                product.name,
                product.price,
                product.quantity_on_hand,
                product.quantity_sold,
                int(product.is_active),
                product.product_id,
            ),
        )

    def get_product(self, product_id):
        row = self.connection.execute(
            """
            SELECT product_id, name, price, quantity_on_hand, quantity_sold, is_active
            FROM products
            WHERE product_id = ?
            """,
            (product_id,),
        ).fetchone()
        return product_from_row(row)

    def list_products(self, include_inactive=False):
        where_clause = "" if include_inactive else "WHERE is_active = 1"
        rows = self.connection.execute(
            f"""
            SELECT product_id, name, price, quantity_on_hand, quantity_sold, is_active
            FROM products
            {where_clause}
            ORDER BY name
            """
        ).fetchall()
        return [product_from_row(row) for row in rows]

    def has_order_items(self, product_id):
        row = self.connection.execute(
            """
            SELECT COUNT(*) AS order_item_count
            FROM order_items
            WHERE product_id = ?
            """,
            (product_id,),
        ).fetchone()
        return row["order_item_count"] > 0

    def delete_product(self, product_id):
        if self.has_order_items(product_id):
            self.connection.execute(
                "UPDATE products SET is_active = 0 WHERE product_id = ?",
                (product_id,),
            )
            return

        self.connection.execute(
            "DELETE FROM products WHERE product_id = ?",
            (product_id,),
        )

    def record_sale(self, product_id, quantity):
        self.connection.execute(
            """
            UPDATE products
            SET quantity_on_hand = quantity_on_hand - ?,
                quantity_sold = quantity_sold + ?
            WHERE product_id = ?
            """,
            (quantity, quantity, product_id),
        )

    def count_active_products(self):
        row = self.connection.execute(
            """
            SELECT COUNT(*) AS active_product_count
            FROM products
            WHERE is_active = 1
            """
        ).fetchone()
        return row["active_product_count"]

    def count_low_stock_products(self, low_stock_quantity):
        row = self.connection.execute(
            """
            SELECT COUNT(*) AS low_stock_product_count
            FROM products
            WHERE is_active = 1
              AND quantity_on_hand <= ?
            """,
            (low_stock_quantity,),
        ).fetchone()
        return row["low_stock_product_count"]
