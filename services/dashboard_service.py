from interfaces.inventory_repository_interface import InventoryRepositoryInterface
from interfaces.order_repository_interface import OrderRepositoryInterface


class DashboardService:
    def __init__(
        self,
        inventory_repository: InventoryRepositoryInterface,
        order_repository: OrderRepositoryInterface,
        low_stock_quantity=5,
    ):
        self.inventory_repository = inventory_repository
        self.order_repository = order_repository
        self.low_stock_quantity = low_stock_quantity

    def get_metrics(self):
        return {
            "active_products": self.inventory_repository.count_active_products(),
            "total_orders": self.order_repository.count_orders(),
            "total_sales": round(self.order_repository.get_total_sales(), 2),
            "low_stock_products": self.inventory_repository.count_low_stock_products(
                self.low_stock_quantity
            ),
        }

    def get_top_sellers(self, limit=7):
        top_seller_rows = [
            self._build_top_seller_row(product)
            for product in self.inventory_repository.list_products()
            if product.quantity_sold > 0
        ]
        top_seller_rows.sort(
            key=lambda row: (
                -row["quantity_sold"],
                row["quantity_on_hand"],
                row["product_name"].lower(),
            )
        )
        return top_seller_rows[:limit]

    def _build_top_seller_row(self, product):
        return {
            "product_name": product.name,
            "quantity_on_hand": product.quantity_on_hand,
            "quantity_sold": product.quantity_sold,
        }
