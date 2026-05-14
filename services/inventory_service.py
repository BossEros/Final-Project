from interfaces.file_service_interface import FileServiceInterface
from interfaces.inventory_repository_interface import InventoryRepositoryInterface
from models import Product
from services.service_helpers import (
    generate_id,
    validate_money,
    validate_required_text,
    validate_whole_number,
)


class InventoryService:
    def __init__(
        self,
        inventory_repository: InventoryRepositoryInterface,
        file_service: FileServiceInterface,
    ):
        self.inventory_repository = inventory_repository
        self.file_service = file_service

    def add_product(self, name, price, quantity_on_hand):
        product = Product(
            product_id=generate_id("PRD"),
            name=validate_required_text(name, "Product name"),
            price=validate_money(price, "Product price"),
            quantity_on_hand=validate_whole_number(
                quantity_on_hand,
                "Quantity on hand",
            ),
        )

        self.inventory_repository.save_product(product)
        self.inventory_repository.connection.commit()
        self.backup_inventory()
        return product

    def update_product(self, product_id, name, price, quantity_on_hand):
        product = self.get_product(product_id)
        updated_product = Product(
            product_id=product.product_id,
            name=validate_required_text(name, "Product name"),
            price=validate_money(price, "Product price"),
            quantity_on_hand=validate_whole_number(
                quantity_on_hand,
                "Quantity on hand",
            ),
            quantity_sold=product.quantity_sold,
            is_active=product.is_active,
        )

        self.inventory_repository.update_product(updated_product)
        self.inventory_repository.connection.commit()
        self.backup_inventory()
        return updated_product

    def delete_product(self, product_id):
        self.get_product(product_id)
        self.inventory_repository.delete_product(product_id)
        self.inventory_repository.connection.commit()
        self.backup_inventory()

    def get_product(self, product_id):
        product = self.inventory_repository.get_product(product_id)

        if product is None or not product.is_active:
            raise ValueError("Product does not exist.")

        return product

    def list_products(self, include_inactive=False):
        return self.inventory_repository.list_products(include_inactive)

    def backup_inventory(self):
        return self.file_service.save_inventory_backup(self.list_products())
