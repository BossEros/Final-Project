from models import Customer, EmailLog, Order, OrderItem, Product


def product_from_row(row):
    if row is None:
        return None

    return Product(
        product_id=row["product_id"],
        name=row["name"],
        price=row["price"],
        quantity_on_hand=row["quantity_on_hand"],
        quantity_sold=row["quantity_sold"],
        is_active=bool(row["is_active"]),
    )


def customer_from_row(row):
    if row is None:
        return None

    return Customer(
        customer_id=row["customer_id"],
        name=row["name"],
        email=row["email"],
    )


def order_from_row(row):
    if row is None:
        return None

    return Order(
        order_id=row["order_id"],
        customer_id=row["customer_id"] or "",
        customer_name=row["customer_name"],
        customer_email=row["customer_email"],
        ordered_at=row["ordered_at"],
        total_amount=row["total_amount"],
    )


def order_item_from_row(row):
    return OrderItem(
        order_id=row["order_id"],
        product_id=row["product_id"],
        product_name=row["product_name"],
        quantity=row["quantity"],
        unit_price=row["unit_price"],
        line_total=row["line_total"],
    )


def email_log_from_row(row):
    return EmailLog(
        email_log_id=row["email_log_id"],
        order_id=row["order_id"],
        customer_email=row["customer_email"],
        status=row["status"],
        message=row["message"],
        sent_at=row["sent_at"],
    )
