from interfaces.email_log_repository_interface import EmailLogRepositoryInterface
from interfaces.file_service_interface import FileServiceInterface
from interfaces.inventory_repository_interface import InventoryRepositoryInterface
from interfaces.order_repository_interface import OrderRepositoryInterface


class ReportService:
    PRODUCT_REPORT_FIELDS = [
        "product_id",
        "product_name",
        "price",
        "quantity_on_hand",
        "quantity_sold",
        "inventory_value",
    ]
    PRODUCT_REPORT_LABELS = [
        "Product ID",
        "Product",
        "Price",
        "On Hand",
        "Sold",
        "Inventory Value",
    ]
    ORDER_REPORT_FIELDS = [
        "order_id",
        "customer_name",
        "customer_email",
        "ordered_at",
        "items_ordered",
        "email_status",
        "total_amount",
    ]
    ORDER_REPORT_LABELS = [
        "Order ID",
        "Customer",
        "Email",
        "Ordered At",
        "Items Ordered",
        "Email Status",
        "Total",
    ]

    def __init__(
        self,
        inventory_repository: InventoryRepositoryInterface,
        order_repository: OrderRepositoryInterface,
        email_log_repository: EmailLogRepositoryInterface,
        file_service: FileServiceInterface,
    ):
        self.inventory_repository = inventory_repository
        self.order_repository = order_repository
        self.email_log_repository = email_log_repository
        self.file_service = file_service

    def get_products_report(self):
        report_rows = []

        for product in self.inventory_repository.list_products():
            report_rows.append(
                {
                    "product_id": product.product_id,
                    "product_name": product.name,
                    "price": product.price,
                    "quantity_on_hand": product.quantity_on_hand,
                    "quantity_sold": product.quantity_sold,
                    "inventory_value": round(product.price * product.quantity_on_hand, 2),
                }
            )

        return report_rows

    def get_product_chart_data(self, limit=6):
        report_rows = self.get_products_report()
        sorted_rows = sorted(
            report_rows,
            key=lambda row: (row["quantity_sold"], row["quantity_on_hand"]),
            reverse=True,
        )
        return sorted_rows[:limit]

    def get_orders_report(self):
        report_rows = []

        for order in self.order_repository.list_orders():
            order_items = self.order_repository.list_order_items(order.order_id)
            report_rows.append(
                {
                    "order_id": order.order_id,
                    "customer_name": order.customer_name,
                    "customer_email": order.customer_email,
                    "ordered_at": order.ordered_at,
                    "items_ordered": self._format_order_items(order_items),
                    "email_status": self.email_log_repository.get_latest_status_for_order(
                        order.order_id
                    ),
                    "total_amount": order.total_amount,
                }
            )

        return report_rows

    @staticmethod
    def _format_order_items(order_items):
        if not order_items:
            return "No items"

        return ", ".join(
            f"{order_item.product_name} x{order_item.quantity}"
            for order_item in order_items
        )

    def export_products_report(self, export_path="products_report.csv"):
        return self.file_service.export_csv(
            export_path,
            self.get_products_report(),
            self.PRODUCT_REPORT_FIELDS,
        )

    def export_orders_report(self, export_path="orders_report.csv"):
        return self.file_service.export_csv(
            export_path,
            self.get_orders_report(),
            self.ORDER_REPORT_FIELDS,
        )

    def export_products_pdf_report(self, export_path="products_report.pdf"):
        return self.file_service.export_pdf(
            export_path,
            "Products Inventory Report",
            self.get_products_report(),
            self.PRODUCT_REPORT_FIELDS,
            self.PRODUCT_REPORT_LABELS,
        )

    def export_orders_pdf_report(self, export_path="orders_report.pdf"):
        return self.file_service.export_pdf(
            export_path,
            "Orders Report",
            self.get_orders_report(),
            self.ORDER_REPORT_FIELDS,
            self.ORDER_REPORT_LABELS,
        )
