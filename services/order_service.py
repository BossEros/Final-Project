from datetime import datetime
from html import escape

from interfaces.customer_repository_interface import CustomerRepositoryInterface
from interfaces.email_log_repository_interface import EmailLogRepositoryInterface
from interfaces.email_service_interface import EmailService
from interfaces.file_service_interface import FileServiceInterface
from interfaces.inventory_repository_interface import InventoryRepositoryInterface
from models import Customer, EmailLog, Order, OrderItem
from interfaces.order_repository_interface import OrderRepositoryInterface
from services.service_helpers import (
    generate_id,
    validate_email,
    validate_person_name,
    validate_positive_quantity,
    validate_required_text,
)


STORE_NAME = "HappyPaws Pet Shop"


class OrderService:
    def __init__(
        self,
        inventory_repository: InventoryRepositoryInterface,
        customer_repository: CustomerRepositoryInterface,
        order_repository: OrderRepositoryInterface,
        email_log_repository: EmailLogRepositoryInterface,
        email_service: EmailService,
        file_service: FileServiceInterface,
    ):
        self.inventory_repository = inventory_repository
        self.customer_repository = customer_repository
        self.order_repository = order_repository
        self.email_log_repository = email_log_repository
        self.email_service = email_service
        self.file_service = file_service

    def checkout(self, customer, cart_quantities_by_product_id):
        clean_customer = self._validate_customer(customer)
        clean_cart_quantities = self._validate_cart(cart_quantities_by_product_id)
        order_id = generate_id("ORD")
        order_items = self._build_order_items(clean_cart_quantities, order_id)
        total_amount = round(sum(item.line_total for item in order_items), 2)
        ordered_at = datetime.now().isoformat(timespec="seconds")

        with self.inventory_repository.connection:
            saved_customer = self._save_or_update_customer(clean_customer)
            order = Order(
                order_id=order_id,
                customer_id=saved_customer.customer_id,
                customer_name=saved_customer.name,
                customer_email=saved_customer.email,
                ordered_at=ordered_at,
                total_amount=total_amount,
            )
            self.order_repository.save_order(order, order_items)

            for order_item in order_items:
                self.inventory_repository.record_sale(
                    order_item.product_id,
                    order_item.quantity,
                )

        self.file_service.save_inventory_backup(self.inventory_repository.list_products())
        self._send_receipt_and_log_result(order, order_items)
        return order

    def _validate_customer(self, customer):
        if not isinstance(customer, Customer):
            raise ValueError("Customer details are required.")

        return Customer(
            name=validate_person_name(customer.name, "Customer name"),
            email=validate_email(customer.email),
        )

    def _save_or_update_customer(self, customer):
        existing_customer = self.customer_repository.get_customer_by_email(customer.email)

        if existing_customer is None:
            saved_customer = Customer(
                customer_id=generate_id("CUS"),
                name=customer.name,
                email=customer.email,
            )
            self.customer_repository.save_customer(saved_customer)
            return saved_customer

        saved_customer = Customer(
            customer_id=existing_customer.customer_id,
            name=customer.name,
            email=customer.email,
        )
        self.customer_repository.update_customer(saved_customer)
        return saved_customer

    def _validate_cart(self, cart_quantities_by_product_id):
        if not cart_quantities_by_product_id:
            raise ValueError("Order must contain at least one product.")

        clean_cart_quantities = {}

        for product_id, quantity in cart_quantities_by_product_id.items():
            clean_product_id = validate_required_text(product_id, "Product ID")
            clean_quantity = validate_positive_quantity(quantity, "Order quantity")
            clean_cart_quantities[clean_product_id] = clean_quantity

        return clean_cart_quantities

    def _build_order_items(self, clean_cart_quantities, order_id):
        order_items = []

        for product_id, quantity in clean_cart_quantities.items():
            product = self.inventory_repository.get_product(product_id)

            if product is None or not product.is_active:
                raise ValueError("Product does not exist.")

            if quantity > product.quantity_on_hand:
                raise ValueError(
                    f"Only {product.quantity_on_hand} stocks available for {product.name}."
                )

            line_total = round(product.price * quantity, 2)
            order_items.append(
                OrderItem(
                    order_id=order_id,
                    product_id=product.product_id,
                    product_name=product.name,
                    quantity=quantity,
                    unit_price=product.price,
                    line_total=line_total,
                )
            )

        return order_items

    def _send_receipt_and_log_result(self, order, order_items):
        subject = f"{STORE_NAME} Order Receipt #{order.order_id}"
        body = self._build_receipt_body(order, order_items)
        html_body = self._build_receipt_html_body(order, order_items)
        try:
            email_was_sent, email_message = self.email_service.send_order_receipt(
                order.customer_email,
                subject,
                body,
                html_body,
            )
        except Exception as error:
            email_was_sent = False
            email_message = str(error)
        status = "sent" if email_was_sent else "failed"
        email_log = EmailLog(
            email_log_id=generate_id("EML"),
            order_id=order.order_id,
            customer_email=order.customer_email,
            status=status,
            message=email_message,
            sent_at=datetime.now().isoformat(timespec="seconds"),
        )

        with self.inventory_repository.connection:
            self.email_log_repository.save_email_log(email_log)

    def _build_receipt_body(self, order, order_items):
        formatted_order_date = self._format_customer_friendly_order_date(order.ordered_at)
        lines = [
            f"Hi {order.customer_name},",
            "",
            f"Thank you for shopping at {STORE_NAME}. Here is your order receipt.",
            f"Order ID: {order.order_id}",
            f"Order Date: {formatted_order_date}",
            "",
            "Items:",
        ]

        for item in order_items:
            lines.append(
                f"- {item.product_name} x{item.quantity} @ PHP {item.unit_price:,.2f}"
                f" = PHP {item.line_total:,.2f}"
            )

        lines.extend(
            [
                "",
                f"Total Amount: PHP {order.total_amount:,.2f}",
                "",
                "Please keep this receipt for your records.",
                f"Thank you for choosing {STORE_NAME}.",
            ]
        )
        return "\n".join(lines)

    def _build_receipt_html_body(self, order, order_items):
        formatted_order_date = self._format_customer_friendly_order_date(order.ordered_at)
        rows = []
        for item in order_items:
            rows.append(
                "<tr>"
                f"<td style=\"padding: 10px; border-bottom: 1px solid #e5e7eb;\">{escape(item.product_name)}</td>"
                f"<td style=\"padding: 10px; border-bottom: 1px solid #e5e7eb; text-align: center;\">{item.quantity}</td>"
                f"<td style=\"padding: 10px; border-bottom: 1px solid #e5e7eb; text-align: right;\">PHP {item.unit_price:,.2f}</td>"
                f"<td style=\"padding: 10px; border-bottom: 1px solid #e5e7eb; text-align: right;\">PHP {item.line_total:,.2f}</td>"
                "</tr>"
            )

        return f"""
    <html>
      <body style="margin: 0; padding: 24px; font-family: Segoe UI, Arial, sans-serif; color: #1f2937; background: #f8fafc;">
        <div style="max-width: 680px; margin: 0 auto; background: #ffffff; border: 1px solid #e5e7eb; border-radius: 8px; overflow: hidden;">
          <div style="padding: 24px; background: #11211f; color: #ffffff;">
            <h2 style="margin: 0;">{STORE_NAME} Order Receipt</h2>
            <p style="margin: 8px 0 0; color: #d1fae5;">Thank you for your purchase.</p>
          </div>
          <div style="padding: 24px;">
            <p style="margin-top: 0;">Hi {escape(order.customer_name)},</p>
            <p>Here is your receipt. Please keep it for your records.</p>
            <p>
              <strong>Order ID:</strong> {order.order_id}<br>
              <strong>Order Date:</strong> {formatted_order_date}
            </p>
            <table cellspacing="0" cellpadding="0" style="border-collapse: collapse; width: 100%; margin-top: 16px;">
              <tr style="background-color: #f1f5f9;">
                <th align="left" style="padding: 10px; border-bottom: 1px solid #cbd5e1;">Product</th>
                <th align="center" style="padding: 10px; border-bottom: 1px solid #cbd5e1;">Qty</th>
                <th align="right" style="padding: 10px; border-bottom: 1px solid #cbd5e1;">Unit Price</th>
                <th align="right" style="padding: 10px; border-bottom: 1px solid #cbd5e1;">Subtotal</th>
              </tr>
              {''.join(rows)}
            </table>
            <p style="margin: 20px 0 0; font-size: 18px;"><strong>Total Amount:</strong> PHP {order.total_amount:,.2f}</p>
            <p style="margin-bottom: 0;">Thank you for choosing {STORE_NAME}.</p>
          </div>
        </div>
      </body>
    </html>
    """

    @staticmethod
    def _format_customer_friendly_order_date(ordered_at):
        try:
            order_date = datetime.fromisoformat(ordered_at)
        except ValueError:
            return ordered_at

        month_day_year = f"{order_date:%B} {order_date.day}, {order_date.year}"
        time_text = order_date.strftime("%I:%M %p").lstrip("0")
        return f"{month_day_year} at {time_text}"
