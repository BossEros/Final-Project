import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from database import create_connection, initialize_database
from interfaces.customer_repository_interface import CustomerRepositoryInterface
from interfaces.email_log_repository_interface import EmailLogRepositoryInterface
from interfaces.email_service_interface import EmailService
from interfaces.file_service_interface import FileServiceInterface
from interfaces.inventory_repository_interface import InventoryRepositoryInterface
from interfaces.order_repository_interface import OrderRepositoryInterface
from models import Customer
from repositories.customer_repository import CustomerRepository
from repositories.email_log_repository import EmailLogRepository
from repositories.inventory_repository import InventoryRepository
from repositories.order_repository import OrderRepository
from sample_data import seed_sample_store_products
from services.dashboard_service import DashboardService
from services.email_service import SmtpEmailService
from services.environment_service import load_environment_file
from services.file_service import FileService
from services.inventory_service import InventoryService
from services.order_service import OrderService
from services.report_service import ReportService
from app import ProductInventoryApp


class RecordingEmailService(EmailService):
    def __init__(self):
        self.sent_messages = []

    def send_order_receipt(self, customer_email, subject, body, html_body=None):
        self.sent_messages.append(
            {
                "customer_email": customer_email,
                "subject": subject,
                "body": body,
                "html_body": html_body,
            }
        )
        return True, "Email sent"


class FailingEmailService(EmailService):
    def send_order_receipt(self, customer_email, subject, body, html_body=None):
        return False, "SMTP credentials missing"


class ValueStub:
    def __init__(self):
        self.value = ""

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class InventoryOrderServiceTest(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.workspace_path = Path(self.temporary_directory.name)
        self.connection = create_connection(":memory:")
        initialize_database(self.connection)

        self.inventory_repository = InventoryRepository(self.connection)
        self.customer_repository = CustomerRepository(self.connection)
        self.order_repository = OrderRepository(self.connection)
        self.email_log_repository = EmailLogRepository(self.connection)
        self.file_service = FileService(self.workspace_path)
        self.email_service = RecordingEmailService()

        self.inventory_service = InventoryService(
            self.inventory_repository,
            self.file_service,
        )
        self.order_service = OrderService(
            self.inventory_repository,
            self.customer_repository,
            self.order_repository,
            self.email_log_repository,
            self.email_service,
            self.file_service,
        )
        self.report_service = ReportService(
            self.inventory_repository,
            self.order_repository,
            self.email_log_repository,
            self.file_service,
        )
        self.dashboard_service = DashboardService(
            self.inventory_repository,
            self.order_repository,
        )

    def tearDown(self):
        self.connection.close()
        self.temporary_directory.cleanup()

    def test_product_crud_validates_inputs_and_updates_inventory_backup(self):
        with self.assertRaises(ValueError):
            self.inventory_service.add_product("", 25.0, 3)

        product = self.inventory_service.add_product("Dog Treats", 145.0, 10)

        self.assertEqual(product.name, "Dog Treats")
        self.assertEqual(product.price, 145.0)
        self.assertEqual(product.quantity_on_hand, 10)

        updated_product = self.inventory_service.update_product(
            product.product_id,
            "Premium Dog Treats",
            175.0,
            12,
        )

        self.assertEqual(updated_product.name, "Premium Dog Treats")
        self.assertEqual(updated_product.quantity_on_hand, 12)

        backup_path = self.workspace_path / "inventory_backup.json"
        backup_data = json.loads(backup_path.read_text(encoding="utf-8"))

        self.assertEqual(backup_data[0]["name"], "Premium Dog Treats")
        self.assertEqual(backup_data[0]["quantity_on_hand"], 12)

    def test_checkout_saves_order_deducts_inventory_and_logs_sent_email(self):
        first_product = self.inventory_service.add_product("Dog Treats", 25.0, 10)
        second_product = self.inventory_service.add_product("Waste Bag Roll", 5.0, 20)
        customer = Customer("Maria Santos", "maria@example.com")

        order = self.order_service.checkout(
            customer,
            {
                first_product.product_id: 2,
                second_product.product_id: 3,
            },
        )

        updated_first_product = self.inventory_service.get_product(first_product.product_id)
        updated_second_product = self.inventory_service.get_product(second_product.product_id)
        saved_order_items = self.order_repository.list_order_items(order.order_id)
        email_logs = self.email_log_repository.list_email_logs()

        self.assertEqual(order.customer_name, "Maria Santos")
        self.assertEqual(order.customer_email, "maria@example.com")
        self.assertEqual(order.total_amount, 65.0)
        self.assertEqual(updated_first_product.quantity_on_hand, 8)
        self.assertEqual(updated_first_product.quantity_sold, 2)
        self.assertEqual(updated_second_product.quantity_on_hand, 17)
        self.assertEqual(updated_second_product.quantity_sold, 3)
        self.assertEqual(len(saved_order_items), 2)
        self.assertEqual(self.email_service.sent_messages[0]["customer_email"], "maria@example.com")
        self.assertEqual(
            self.email_service.sent_messages[0]["subject"],
            f"HappyPaws Pet Shop Order Receipt #{order.order_id}",
        )
        formatted_order_date = self.order_service._format_customer_friendly_order_date(
            order.ordered_at
        )
        self.assertIn("Hi Maria Santos,", self.email_service.sent_messages[0]["body"])
        self.assertIn(
            f"Order Date: {formatted_order_date}",
            self.email_service.sent_messages[0]["body"],
        )
        self.assertNotIn(
            f"Order Date: {order.ordered_at}",
            self.email_service.sent_messages[0]["body"],
        )
        self.assertIn("Total Amount: PHP 65.00", self.email_service.sent_messages[0]["body"])
        self.assertIn("<table", self.email_service.sent_messages[0]["html_body"])
        self.assertIn(
            f"<strong>Order Date:</strong> {formatted_order_date}",
            self.email_service.sent_messages[0]["html_body"],
        )
        self.assertIn("Dog Treats", self.email_service.sent_messages[0]["html_body"])
        self.assertEqual(email_logs[0].status, "sent")

        saved_customer = self.customer_repository.get_customer_by_email("maria@example.com")
        saved_order = self.order_repository.list_orders()[0]

        self.assertEqual(saved_customer.name, "Maria Santos")
        self.assertEqual(saved_order.customer_id, saved_customer.customer_id)

    def test_checkout_rejects_quantity_that_exceeds_available_stock(self):
        product = self.inventory_service.add_product("Dog Treats", 25.0, 2)
        customer = Customer("Maria Santos", "maria@example.com")

        with self.assertRaises(ValueError):
            self.order_service.checkout(customer, {product.product_id: 3})

        unchanged_product = self.inventory_service.get_product(product.product_id)

        self.assertEqual(unchanged_product.quantity_on_hand, 2)
        self.assertEqual(unchanged_product.quantity_sold, 0)

    def test_customer_friendly_order_date_formats_iso_timestamp_for_receipts(self):
        self.assertEqual(
            self.order_service._format_customer_friendly_order_date("2026-05-15T03:43:55"),
            "May 15, 2026 at 3:43 AM",
        )
        self.assertEqual(
            self.order_service._format_customer_friendly_order_date("not-a-date"),
            "not-a-date",
        )

    def test_reports_include_inventory_and_order_email_status_then_export_csv(self):
        product = self.inventory_service.add_product("Dog Treats", 25.0, 10)
        customer = Customer("Maria Santos", "maria@example.com")
        self.order_service.checkout(customer, {product.product_id: 2})

        inventory_report = self.report_service.get_products_report()
        orders_report = self.report_service.get_orders_report()
        products_report_path = self.report_service.export_products_report()
        orders_report_path = self.report_service.export_orders_report()

        self.assertEqual(inventory_report[0]["product_name"], "Dog Treats")
        self.assertEqual(inventory_report[0]["quantity_on_hand"], 8)
        self.assertEqual(inventory_report[0]["quantity_sold"], 2)
        self.assertEqual(orders_report[0]["customer_name"], "Maria Santos")
        self.assertEqual(orders_report[0]["customer_email"], "maria@example.com")
        self.assertEqual(orders_report[0]["items_ordered"], "Dog Treats x2")
        self.assertEqual(orders_report[0]["email_status"], "sent")
        self.assertTrue(products_report_path.exists())
        self.assertTrue(orders_report_path.exists())

    def test_reports_export_pdf_files_with_pdf_header(self):
        product = self.inventory_service.add_product("Dog Treats", 25.0, 10)
        customer = Customer("Maria Santos", "maria@example.com")
        self.order_service.checkout(customer, {product.product_id: 2})

        products_pdf_path = self.report_service.export_products_pdf_report()
        orders_pdf_path = self.report_service.export_orders_pdf_report()

        self.assertTrue(products_pdf_path.exists())
        self.assertTrue(orders_pdf_path.exists())
        self.assertEqual(products_pdf_path.read_bytes()[:4], b"%PDF")
        self.assertEqual(orders_pdf_path.read_bytes()[:4], b"%PDF")

    def test_pdf_reports_include_professional_header_summary_and_footer(self):
        from pypdf import PdfReader

        product = self.inventory_service.add_product("Dog Treats", 25.0, 10)
        customer = Customer("Maria Santos", "maria@example.com")
        self.order_service.checkout(customer, {product.product_id: 2})

        orders_pdf_path = self.report_service.export_orders_pdf_report()
        extracted_text = "\n".join(
            page.extract_text() or ""
            for page in PdfReader(str(orders_pdf_path)).pages
        )

        self.assertIn("HappyPaws Pet Shop", extracted_text)
        self.assertIn("Orders Report", extracted_text)
        self.assertIn("Generated:", extracted_text)
        self.assertIn("Total records: 1", extracted_text)
        self.assertIn("Items Ordered", extracted_text)
        self.assertIn("Dog Treats x2", extracted_text)
        self.assertIn("PHP 50.00", extracted_text)
        self.assertIn("Page 1", extracted_text)

    def test_pdf_export_explains_missing_reportlab_dependency(self):
        def raise_missing_reportlab():
            raise RuntimeError(
                "ReportLab is required for PDF export. Run: python -m pip install -r requirements.txt"
            )

        self.file_service._load_reportlab_modules = raise_missing_reportlab

        with self.assertRaises(RuntimeError) as context:
            self.report_service.export_products_pdf_report()

        self.assertIn("python -m pip install -r requirements.txt", str(context.exception))

    def test_report_export_buttons_match_selected_report_tab(self):
        self.assertEqual(
            ProductInventoryApp.get_report_export_button_labels("  Products Inventory  "),
            ("Export CSV", "Export PDF"),
        )
        self.assertEqual(
            ProductInventoryApp.get_report_export_button_labels("  Orders History  "),
            ("Export CSV", "Export PDF"),
        )

    def test_report_exports_ask_destination_and_show_success_popup(self):
        export_scenarios = (
            ("Export CSV", "products.csv", "export_products_report", False),
            ("Export CSV", "orders.csv", "export_orders_report", False),
            ("Export PDF", "products.pdf", "export_products_pdf_report", True),
            ("Export PDF", "orders.pdf", "export_orders_pdf_report", True),
        )

        for export_label, exported_file_name, export_method_name, should_open_file in export_scenarios:
            with self.subTest(export_label=export_label):
                app = object.__new__(ProductInventoryApp)
                app.report_service = MagicMock()
                exported_path = self.workspace_path / exported_file_name
                app.ask_report_export_path = MagicMock(return_value=exported_path)
                service_method = getattr(app.report_service, export_method_name)
                service_method.return_value = exported_path
                app._set_status = MagicMock()
                app.show_export_success_dialog = MagicMock()
                app.open_exported_file = MagicMock()

                getattr(app, export_method_name)()

                service_method.assert_called_once_with(exported_path)
                app.show_export_success_dialog.assert_called_once_with(export_label, exported_path)
                app._set_status.assert_called_once_with(f"Exported: {exported_path}")
                if should_open_file:
                    app.open_exported_file.assert_called_once_with(exported_path)
                else:
                    app.open_exported_file.assert_not_called()

    def test_report_export_does_not_create_file_when_destination_is_canceled(self):
        app = object.__new__(ProductInventoryApp)
        app.report_service = MagicMock()
        app.ask_report_export_path = MagicMock(return_value=None)
        app._set_status = MagicMock()
        app.show_export_success_dialog = MagicMock()
        app.open_exported_file = MagicMock()

        app.export_products_report()

        app.report_service.export_products_report.assert_not_called()
        app.show_export_success_dialog.assert_not_called()
        app.open_exported_file.assert_not_called()
        app._set_status.assert_called_once_with("Export canceled")

    def test_report_row_search_matches_any_visible_report_value(self):
        product_report_row = {
            "product_name": "Dog Treats",
            "price": 25.0,
            "quantity_on_hand": 8,
            "quantity_sold": 2,
            "inventory_value": 200.0,
        }
        order_report_row = {
            "order_id": 1,
            "customer_name": "Maria Santos",
            "customer_email": "maria@example.com",
            "ordered_at": "2026-05-15",
            "items_ordered": "Dog Treats x2",
            "email_status": "sent",
            "total_amount": 50.0,
        }

        self.assertTrue(ProductInventoryApp.report_row_matches_search(product_report_row, "treat"))
        self.assertTrue(ProductInventoryApp.report_row_matches_search(product_report_row, "200"))
        self.assertTrue(ProductInventoryApp.report_row_matches_search(order_report_row, "maria@"))
        self.assertTrue(ProductInventoryApp.report_row_matches_search(order_report_row, "sent"))
        self.assertFalse(ProductInventoryApp.report_row_matches_search(product_report_row, "cat"))
        self.assertFalse(ProductInventoryApp.report_row_matches_search(order_report_row, "failed"))

    def test_update_product_dialog_requires_selected_product_and_prefills_fields(self):
        selected_product = self.inventory_service.add_product("Dog Treats", 25.0, 10)

        app = object.__new__(ProductInventoryApp)
        app.selected_product_id = None
        app.show_error = MagicMock()

        app.show_update_product_dialog()

        app.show_error.assert_called_once_with("Select a product from the table first.")

        app.selected_product_id = selected_product.product_id
        app.inventory_service = self.inventory_service
        app.product_name_var = ValueStub()
        app.product_price_var = ValueStub()
        app.product_quantity_var = ValueStub()
        app.show_product_form_dialog = MagicMock()

        app.show_update_product_dialog()

        self.assertEqual(app.product_name_var.get(), "Dog Treats")
        self.assertEqual(app.product_price_var.get(), "25.00")
        self.assertEqual(app.product_quantity_var.get(), "10")
        app.show_product_form_dialog.assert_called_once_with(
            "Update Product",
            "Update Product",
            app.update_product,
        )

    def test_product_actions_show_success_dialogs(self):
        product = self.inventory_service.add_product("Dog Treats", 25.0, 10)

        app = object.__new__(ProductInventoryApp)
        app.inventory_service = self.inventory_service
        app.product_name_var = ValueStub()
        app.product_price_var = ValueStub()
        app.product_quantity_var = ValueStub()
        app.clear_product_form = MagicMock()
        app.refresh_all_views = MagicMock()
        app.show_product_success_dialog = MagicMock()
        app._toast = MagicMock()
        app._set_status = MagicMock()

        app.product_name_var.set("Waste Bag Roll")
        app.product_price_var.set("5.00")
        app.product_quantity_var.set("20")
        app.add_product()

        app.show_product_success_dialog.assert_called_with(
            "Product added",
            "Waste Bag Roll was added successfully.",
            {"Product": "Waste Bag Roll", "Price": "PHP 5.00", "Qty on Hand": 20},
        )

        app.show_product_success_dialog.reset_mock()
        app.selected_product_id = product.product_id
        app.product_name_var.set("Premium Dog Treats")
        app.product_price_var.set("30.00")
        app.product_quantity_var.set("12")
        app.update_product()

        app.show_product_success_dialog.assert_called_with(
            "Product updated",
            "Premium Dog Treats was updated successfully.",
            {"Product": "Premium Dog Treats", "Price": "PHP 30.00", "Qty on Hand": 12},
        )

        app.show_product_success_dialog.reset_mock()
        app.selected_product_id = product.product_id

        with patch("gui.products_page.messagebox.askyesno", return_value=True):
            app.delete_product()

        app.show_product_success_dialog.assert_called_with(
            "Product deleted",
            "Premium Dog Treats was deleted successfully.",
            {"Product": "Premium Dog Treats"},
        )

    def test_product_chart_data_prioritizes_sold_products_then_inventory(self):
        first_product = self.inventory_service.add_product("Dog Treats", 25.0, 10)
        second_product = self.inventory_service.add_product("Waste Bag Roll", 5.0, 20)
        third_product = self.inventory_service.add_product("Dog Collar", 15.0, 8)
        customer = Customer("Maria Santos", "maria@example.com")
        self.order_service.checkout(
            customer,
            {
                first_product.product_id: 2,
                second_product.product_id: 3,
            },
        )

        chart_data = self.report_service.get_product_chart_data(limit=2)

        self.assertEqual(chart_data[0]["product_name"], "Waste Bag Roll")
        self.assertEqual(chart_data[0]["quantity_sold"], 3)
        self.assertEqual(chart_data[0]["quantity_on_hand"], 17)
        self.assertEqual(chart_data[1]["product_name"], "Dog Treats")
        self.assertEqual(len(chart_data), 2)

    def test_sample_store_data_uses_realistic_pet_shop_products_once(self):
        seed_sample_store_products(self.inventory_service)
        seed_sample_store_products(self.inventory_service)

        product_names = [
            product.name for product in self.inventory_service.list_products()
        ]

        self.assertEqual(
            product_names.count("Pedigree Adult Beef and Vegetables Dry Dog Food 1.5kg"),
            1,
        )
        self.assertIn("Pedigree Dentastix Large Dog Treats 112g", product_names)
        self.assertIn("Doggie's Choice Tick and Flea Dog Shampoo 1L", product_names)

    def test_sample_store_data_replaces_legacy_generic_products(self):
        legacy_product = self.inventory_service.add_product("Adult Dog Dry Food 5kg", 890.0, 24)

        seed_sample_store_products(self.inventory_service)

        product_names = [
            product.name for product in self.inventory_service.list_products()
        ]

        self.assertNotIn("Adult Dog Dry Food 5kg", product_names)
        self.assertIn(
            "Pedigree Adult Beef and Vegetables Dry Dog Food 1.5kg",
            product_names,
        )
        self.assertEqual(
            product_names.count("Pedigree Adult Beef and Vegetables Dry Dog Food 1.5kg"),
            1,
        )
        with self.assertRaises(ValueError):
            self.inventory_service.get_product(legacy_product.product_id)

    def test_dashboard_metrics_show_inventory_orders_sales_and_low_stock(self):
        low_stock_product = self.inventory_service.add_product("Waste Bag Roll", 5.0, 4)
        regular_product = self.inventory_service.add_product("Dog Treats", 25.0, 10)
        customer = Customer("Maria Santos", "maria@example.com")
        self.order_service.checkout(customer, {regular_product.product_id: 2})

        metrics = self.dashboard_service.get_metrics()

        self.assertEqual(metrics["active_products"], 2)
        self.assertEqual(metrics["total_orders"], 1)
        self.assertEqual(metrics["total_sales"], 50.0)
        self.assertEqual(metrics["low_stock_products"], 1)
        self.assertEqual(low_stock_product.display_label(), "Waste Bag Roll - 5.00")

    def test_top_sellers_prioritize_products_by_quantity_sold(self):
        top_product = self.inventory_service.add_product("Dental Chew Sticks", 25.0, 10)
        second_product = self.inventory_service.add_product("Waste Bag Roll", 5.0, 10)
        unsold_product = self.inventory_service.add_product("Dog Collar", 15.0, 5)
        customer = Customer("Maria Santos", "maria@example.com")
        self.order_service.checkout(
            customer,
            {
                top_product.product_id: 4,
                second_product.product_id: 2,
            },
        )

        top_sellers = self.dashboard_service.get_top_sellers(limit=2)

        self.assertEqual(
            [row["product_name"] for row in top_sellers],
            ["Dental Chew Sticks", "Waste Bag Roll"],
        )
        self.assertEqual(top_sellers[0]["quantity_sold"], 4)
        self.assertEqual(top_sellers[1]["quantity_sold"], 2)
        self.assertEqual(top_sellers[0]["quantity_on_hand"], 6)
        self.assertNotIn(
            unsold_product.name,
            [row["product_name"] for row in top_sellers],
        )

    def test_top_seller_tooltip_includes_full_product_name_and_counts(self):
        tooltip_text = ProductInventoryApp.get_top_seller_tooltip_text(
            {
                "product_name": "Pedigree Adult Beef and Vegetables Dry Dog Food 1.5kg",
                "quantity_sold": 8,
                "quantity_on_hand": 12,
            }
        )

        self.assertEqual(
            tooltip_text,
            "Pedigree Adult Beef and Vegetables Dry Dog Food 1.5kg\nSold: 8 | On hand: 12",
        )

    def test_cart_actions_include_single_item_removal(self):
        action_specs = ProductInventoryApp.get_cart_action_button_specs()

        self.assertIn(
            ("Remove Item", "remove_selected_cart_item", "Danger.TButton"),
            action_specs,
        )
        self.assertIn(("Clear Cart", "clear_cart", "Danger.TButton"), action_specs)
        self.assertIn(("Checkout", "checkout_order", "Success.TButton"), action_specs)

    def test_status_message_auto_clears_after_delay(self):
        app = object.__new__(ProductInventoryApp)
        app.root = MagicMock()
        app.root.after.return_value = "clear-status-after-id"
        app.status_label = MagicMock()

        app._set_status("Product added successfully")
        clear_callback = app.root.after.call_args.args[1]
        clear_callback_arg = app.root.after.call_args.args[2]
        clear_callback(clear_callback_arg)

        app.status_label.configure.assert_any_call(text="Product added successfully")
        app.status_label.configure.assert_any_call(text="")
        self.assertIsNone(app.status_message_clear_after_id)

    def test_old_status_timer_does_not_clear_newer_message(self):
        app = object.__new__(ProductInventoryApp)
        app.root = MagicMock()
        app.root.after.side_effect = ["first-after-id", "second-after-id"]
        app.status_label = MagicMock()

        app._set_status("Product added successfully")
        first_clear_callback = app.root.after.call_args.args[1]
        first_clear_callback_arg = app.root.after.call_args.args[2]
        app._set_status("Product updated")
        first_clear_callback(first_clear_callback_arg)

        app.root.after_cancel.assert_called_once_with("first-after-id")
        self.assertEqual(app.current_status_message, "Product updated")
        self.assertNotEqual(app.status_label.configure.call_args.kwargs["text"], "")

    def test_failed_email_is_logged_without_canceling_saved_order(self):
        product = self.inventory_service.add_product("Dog Treats", 25.0, 10)
        failing_order_service = OrderService(
            self.inventory_repository,
            self.customer_repository,
            self.order_repository,
            self.email_log_repository,
            FailingEmailService(),
            self.file_service,
        )

        order = failing_order_service.checkout(
            Customer("Maria Santos", "maria@example.com"),
            {product.product_id: 1},
        )
        email_logs = self.email_log_repository.list_email_logs()

        self.assertEqual(order.customer_email, "maria@example.com")
        self.assertEqual(email_logs[0].status, "failed")

    def test_smtp_email_service_implements_email_service_interface(self):
        self.assertTrue(issubclass(SmtpEmailService, EmailService))

    def test_smtp_email_service_accepts_common_smtp_aliases(self):
        environment = {
            "SMTP_HOST": "smtp.gmail.com",
            "SMTP_PORT": "587",
            "SMTP_USER": "sender@example.com",
            "SMTP_PASSWORD": "app-password",
            "EMAIL_FROM": "sender@example.com",
            "EMAIL_FROM_NAME": "HappyPaws",
        }
        smtp_context_manager = MagicMock()
        smtp_server = smtp_context_manager.__enter__.return_value

        with patch("services.email_service.smtplib.SMTP", return_value=smtp_context_manager):
            email_was_sent, email_message = SmtpEmailService(environment).send_order_receipt(
                "customer@example.com",
                "Order Receipt",
                "Thank you for your order.",
                "<p>Thank you for your order.</p>",
            )

        sent_message = smtp_server.send_message.call_args.args[0]

        self.assertTrue(email_was_sent)
        self.assertEqual(email_message, "Email sent")
        smtp_server.starttls.assert_called_once()
        smtp_server.login.assert_called_once_with("sender@example.com", "app-password")
        self.assertEqual(sent_message["From"], "HappyPaws <sender@example.com>")
        self.assertEqual(sent_message["To"], "customer@example.com")
        self.assertIn("text/plain", sent_message.as_string())
        self.assertIn("text/html", sent_message.as_string())

    def test_environment_file_loads_smtp_settings_without_overwriting_existing_values(self):
        environment_file_path = self.workspace_path / ".env"
        environment_file_path.write_text(
            "\n".join(
                [
                    "# SMTP settings",
                    "SMTP_HOST=smtp.gmail.com",
                    "SMTP_PORT=587",
                    "SMTP_USER=sender@example.com",
                    "SMTP_PASSWORD=app-password",
                    "EMAIL_FROM=sender@example.com",
                    'EMAIL_FROM_NAME="HappyPaws"',
                ]
            ),
            encoding="utf-8",
        )

        with patch.dict(os.environ, {"SMTP_PORT": "2525"}, clear=True):
            loaded_values = load_environment_file(environment_file_path)

            self.assertEqual(os.environ["SMTP_HOST"], "smtp.gmail.com")
            self.assertEqual(os.environ["SMTP_PORT"], "2525")
            self.assertEqual(os.environ["EMAIL_FROM_NAME"], "HappyPaws")
            self.assertEqual(loaded_values["SMTP_PORT"], "587")

    def test_repositories_and_file_service_implement_interfaces(self):
        self.assertTrue(issubclass(InventoryRepository, InventoryRepositoryInterface))
        self.assertTrue(issubclass(CustomerRepository, CustomerRepositoryInterface))
        self.assertTrue(issubclass(OrderRepository, OrderRepositoryInterface))
        self.assertTrue(issubclass(EmailLogRepository, EmailLogRepositoryInterface))
        self.assertTrue(issubclass(FileService, FileServiceInterface))


if __name__ == "__main__":
    unittest.main()
