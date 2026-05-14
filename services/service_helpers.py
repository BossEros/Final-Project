import re
import uuid


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PERSON_NAME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z .'\-]+$")


def generate_id(prefix):
    return f"{prefix}-{uuid.uuid4().hex[:8].upper()}"


def validate_required_text(value, field_name):
    if not value or not value.strip():
        raise ValueError(f"{field_name} is required.")
    return value.strip()


def validate_person_name(value, field_name):
    clean_value = validate_required_text(value, field_name)

    if len(clean_value) < 2:
        raise ValueError(f"{field_name} must be at least 2 characters.")

    if not PERSON_NAME_PATTERN.match(clean_value):
        raise ValueError(
            f"{field_name} must contain only letters, spaces, hyphens, "
            f"apostrophes, or periods."
        )

    return clean_value


def validate_email(email):
    clean_email = validate_required_text(email, "Customer email")

    if not EMAIL_PATTERN.match(clean_email):
        raise ValueError("Customer email must be valid.")

    return clean_email


def validate_money(value, field_name):
    try:
        money_value = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field_name} must be a number.")

    if money_value < 0:
        raise ValueError(f"{field_name} cannot be negative.")

    return round(money_value, 2)


def validate_whole_number(value, field_name):
    try:
        whole_number = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field_name} must be a whole number.")

    if whole_number < 0:
        raise ValueError(f"{field_name} cannot be negative.")

    return whole_number


def validate_positive_quantity(value, field_name):
    quantity = validate_whole_number(value, field_name)

    if quantity == 0:
        raise ValueError(f"{field_name} must be greater than 0.")

    return quantity
