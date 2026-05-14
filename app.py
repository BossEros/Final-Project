from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

from database import create_connection, initialize_database
from gui.app_constants import (
    CONTENT_BG,
    ICON_FONT_FAMILY,
    SIDEBAR_ACTIVE_BG,
    SIDEBAR_BG,
    SIDEBAR_FG,
    SIDEBAR_HOVER_BG,
    SIDEBAR_ICONS,
    SIDEBAR_MUTED_FG,
    STATUS_COLORS,
    TEXT_MUTED,
    TEXT_PRIMARY,
)
from gui.dashboard_page import DashboardPageMixin
from gui.dialog_helpers import DialogHelpersMixin
from gui.orders_page import OrdersPageMixin
from gui.products_page import ProductsPageMixin
from gui.reports_page import ReportsPageMixin
from repositories.customer_repository import CustomerRepository
from repositories.email_log_repository import EmailLogRepository
from repositories.inventory_repository import InventoryRepository
from repositories.order_repository import OrderRepository
from services.dashboard_service import DashboardService
from services.email_service import SmtpEmailService
from services.file_service import FileService
from services.inventory_service import InventoryService
from services.order_service import OrderService
from services.report_service import ReportService


class ProductInventoryApp(
    DashboardPageMixin,
    ProductsPageMixin,
    OrdersPageMixin,
    ReportsPageMixin,
    DialogHelpersMixin,
):
    def __init__(self, root, inventory_service, order_service, report_service,
                 dashboard_service, connection):
        self.root = root
        self.inventory_service = inventory_service
        self.order_service = order_service
        self.report_service = report_service
        self.dashboard_service = dashboard_service
        self.connection = connection
        self.selected_product_id = None
        self.cart_quantities_by_product_id = {}
        self.product_choice_ids_by_label = {}
        self.current_user = "Cashier"
        self.search_var = tk.StringVar()
        self.products_report_search_var = tk.StringVar()
        self.orders_report_search_var = tk.StringVar()
        self.current_page = None
        self.current_status_message = ""
        self.status_message_clear_after_id = None

        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self._configure_styles()

        self.container = tk.Frame(root, bg=SIDEBAR_BG)
        self.container.pack(fill="both", expand=True)
        # Ensure root window background matches sidebar so no light strip shows
        root.configure(background=SIDEBAR_BG)
        self._build_login_view()

    def close(self):
        self.connection.close()
        self.root.destroy()

    def _configure_styles(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        default_font = ("Segoe UI", 10)
        heading_font = ("Segoe UI", 10, "bold")

        style.configure(".", font=default_font, background=CONTENT_BG, foreground=TEXT_PRIMARY)
        style.configure("TFrame", background=CONTENT_BG)
        style.configure("Content.TFrame", background=CONTENT_BG)
        style.configure("TLabel", background=CONTENT_BG, foreground=TEXT_PRIMARY)
        style.configure("Muted.TLabel", background=CONTENT_BG, foreground=TEXT_MUTED)
        style.configure("TButton", padding=(10, 5))
        style.configure("Primary.TButton", foreground="#ffffff", background=STATUS_COLORS["primary"])
        style.map("Primary.TButton", background=[("active", "#1d4ed8")])
        style.configure("Success.TButton", foreground="#ffffff", background=STATUS_COLORS["success"])
        style.map("Success.TButton", background=[("active", "#15803d")])
        style.configure("Danger.TButton", foreground="#ffffff", background=STATUS_COLORS["danger"])
        style.map("Danger.TButton", background=[("active", "#be123c")])
        style.configure("ProductAdd.TButton", foreground="#ffffff", background="#2f6f4e")
        style.map(
            "ProductAdd.TButton",
            foreground=[("disabled", "#6b7280"), ("!disabled", "#ffffff")],
            background=[("disabled", "#e5e7eb"), ("active", "#285f43"), ("!disabled", "#2f6f4e")],
        )
        style.configure("ProductUpdate.TButton", foreground="#1f2937", background="#f3c969")
        style.map(
            "ProductUpdate.TButton",
            foreground=[("disabled", "#6b7280"), ("!disabled", "#1f2937")],
            background=[("disabled", "#e5e7eb"), ("active", "#eab54f"), ("!disabled", "#f3c969")],
        )
        style.configure("ProductDelete.TButton", foreground="#ffffff", background="#b91c1c")
        style.map(
            "ProductDelete.TButton",
            foreground=[("disabled", "#6b7280"), ("!disabled", "#ffffff")],
            background=[("disabled", "#e5e7eb"), ("active", "#991b1b"), ("!disabled", "#b91c1c")],
        )
        style.configure("TEntry", fieldbackground="#ffffff")
        style.configure("TCombobox", fieldbackground="#ffffff")
        style.configure("TLabelframe", background=CONTENT_BG, bordercolor="#cbd5e1")
        style.configure(
            "TLabelframe.Label",
            background=CONTENT_BG,
            foreground=TEXT_PRIMARY,
            font=heading_font,
        )
        style.configure(
            "Treeview",
            background="#ffffff",
            fieldbackground="#ffffff",
            foreground=TEXT_PRIMARY,
            rowheight=24,
        )
        style.configure(
            "Treeview.Heading",
            background="#f1f5f9",
            foreground=TEXT_PRIMARY,
            font=heading_font,
        )

    def _toast(self, title, message, _status="success"):
        if hasattr(self, "status_label"):
            first_line = str(message).splitlines()[0]
            self._set_status(f"{title}: {first_line}")


    # ═══════════════════════════════════════════════════════════════════════
    # LOGIN VIEW
    # ═══════════════════════════════════════════════════════════════════════
    def _build_login_view(self):
        self.login_frame = tk.Frame(self.container, bg=CONTENT_BG)
        self.login_frame.pack(fill="both", expand=True)

        # ─── Left panel: dark branded section ──────────────────────────
        left_panel = tk.Frame(self.login_frame, bg=SIDEBAR_BG, width=420)
        left_panel.pack(side="left", fill="both")
        left_panel.pack_propagate(False)

        # Vertically center branding content
        brand_spacer_top = tk.Frame(left_panel, bg=SIDEBAR_BG)
        brand_spacer_top.pack(fill="both", expand=True)

        brand_content = tk.Frame(left_panel, bg=SIDEBAR_BG)
        brand_content.pack(padx=48)

        tk.Label(
            brand_content,
            text=SIDEBAR_ICONS["brand"],
            font=(ICON_FONT_FAMILY, 42),
            bg=SIDEBAR_BG,
            fg="#ffffff",
        ).pack(anchor="w")
        tk.Label(
            brand_content,
            text="Happy Paws",
            font=("Segoe UI", 28, "bold"),
            bg=SIDEBAR_BG,
            fg="#ffffff",
        ).pack(anchor="w", pady=(12, 4))
        tk.Label(
            brand_content,
            text="Pet Shop",
            font=("Segoe UI", 28),
            bg=SIDEBAR_BG,
            fg="#d1fae5",
        ).pack(anchor="w")
        tk.Label(
            brand_content,
            text="Point of Sale & Inventory System",
            font=("Segoe UI", 10),
            bg=SIDEBAR_BG,
            fg=SIDEBAR_MUTED_FG,
        ).pack(anchor="w", pady=(16, 0))

        # Decorative separator
        tk.Frame(brand_content, bg=STATUS_COLORS["success"], height=3, width=60).pack(
            anchor="w", pady=(24, 16)
        )

        tk.Label(
            brand_content,
            text="Manage products, process orders,\nand track inventory with ease.",
            font=("Segoe UI", 9),
            bg=SIDEBAR_BG,
            fg=SIDEBAR_MUTED_FG,
            justify="left",
        ).pack(anchor="w")

        brand_spacer_bottom = tk.Frame(left_panel, bg=SIDEBAR_BG)
        brand_spacer_bottom.pack(fill="both", expand=True)

        # Version footer
        tk.Label(
            left_panel,
            text="v1.0.0",
            font=("Segoe UI", 8),
            bg=SIDEBAR_BG,
            fg=SIDEBAR_MUTED_FG,
        ).pack(side="bottom", pady=(0, 16))

        # ─── Right panel: login form ──────────────────────────────────
        right_panel = tk.Frame(self.login_frame, bg=CONTENT_BG)
        right_panel.pack(side="left", fill="both", expand=True)

        # Center the form vertically and horizontally
        form_wrapper = tk.Frame(right_panel, bg=CONTENT_BG)
        form_wrapper.place(relx=0.5, rely=0.45, anchor="center")

        # Welcome text
        tk.Label(
            form_wrapper,
            text="Welcome back",
            font=("Segoe UI", 22, "bold"),
            bg=CONTENT_BG,
            fg=TEXT_PRIMARY,
        ).pack(anchor="w")
        tk.Label(
            form_wrapper,
            text="Sign in to continue to your dashboard",
            font=("Segoe UI", 10),
            bg=CONTENT_BG,
            fg=TEXT_MUTED,
        ).pack(anchor="w", pady=(4, 32))

        self.username_var = tk.StringVar(value="admin")
        self.password_var = tk.StringVar()

        # Username field
        tk.Label(
            form_wrapper,
            text="Username",
            font=("Segoe UI", 9, "bold"),
            bg=CONTENT_BG,
            fg=TEXT_PRIMARY,
        ).pack(anchor="w")
        username_entry = ttk.Entry(
            form_wrapper, textvariable=self.username_var,
            width=36, font=("Segoe UI", 11),
        )
        username_entry.pack(fill="x", pady=(6, 20), ipady=4)

        # Password field
        tk.Label(
            form_wrapper,
            text="Password",
            font=("Segoe UI", 9, "bold"),
            bg=CONTENT_BG,
            fg=TEXT_PRIMARY,
        ).pack(anchor="w")
        pw = ttk.Entry(
            form_wrapper, textvariable=self.password_var,
            show="\u2022", width=36, font=("Segoe UI", 11),
        )
        pw.pack(fill="x", pady=(6, 28), ipady=4)
        pw.bind("<Return>", lambda _e: self.login())

        # Sign In button
        ttk.Button(
            form_wrapper, text="Sign In", command=self.login,
            style="Success.TButton", width=36,
        ).pack(fill="x", ipady=6)

        # Hint
        tk.Label(
            form_wrapper,
            text="Demo credentials:  admin / admin123",
            font=("Segoe UI", 9),
            bg=CONTENT_BG,
            fg="#94a3b8",
        ).pack(pady=(20, 0))

    def login(self):
        username = self.username_var.get().strip()
        password = self.password_var.get().strip()
        if username != "admin" or password != "admin123":
            messagebox.showerror("Login Failed", "Invalid username or password.")
            return
        self.current_user = username
        self._transition_to_main()

    def _transition_to_main(self):
        """Fade out login, build main, fade in."""
        self._fade_out(self._show_main_view)

    def _fade_out(self, callback, alpha=1.0):
        if alpha > 0.05:
            self.root.attributes("-alpha", alpha)
            self.root.after(25, self._fade_out, callback, alpha - 0.1)
        else:
            self.root.attributes("-alpha", 0.0)
            callback()
            self._fade_in()

    def _fade_in(self, alpha=0.0):
        if alpha < 1.0:
            self.root.attributes("-alpha", alpha)
            self.root.after(20, self._fade_in, min(alpha + 0.1, 1.0))
        else:
            self.root.attributes("-alpha", 1.0)

    def _show_main_view(self):
        self.login_frame.destroy()
        self._build_main_view()
        self.show_page("dashboard")
        self.refresh_all_views()


    # ═══════════════════════════════════════════════════════════════════════
    # MAIN LAYOUT — Sidebar + Content Area
    # ═══════════════════════════════════════════════════════════════════════
    def _build_main_view(self):
        self.main_frame = tk.Frame(self.container, bg=SIDEBAR_BG)
        self.main_frame.pack(fill="both", expand=True)

        # ─── Sidebar ───────────────────────────────────────────────────
        # Use a tk.Frame (not ttk) so we control the background fully
        self.sidebar = tk.Frame(self.main_frame, bg=SIDEBAR_BG, width=210)
        self.sidebar.pack(side="left", fill="both")
        self.sidebar.pack_propagate(False)

        # Sidebar header
        header = tk.Frame(self.sidebar, bg=SIDEBAR_BG)
        header.pack(fill="x", padx=18, pady=(20, 28))
        tk.Label(
            header,
            text=SIDEBAR_ICONS["brand"],
            font=(ICON_FONT_FAMILY, 18),
            bg=SIDEBAR_BG,
            fg=SIDEBAR_FG,
        ).pack(side="left", padx=(0, 10))
        tk.Label(
            header,
            text="Happy Paws",
            font=("Segoe UI", 14, "bold"),
            bg=SIDEBAR_BG,
            fg="#ffffff",
        ).pack(side="left")

        # Separator line
        tk.Frame(self.sidebar, bg=SIDEBAR_ACTIVE_BG, height=1).pack(fill="x", padx=16, pady=(0, 12))

        # Navigation buttons
        self.nav_buttons = {}
        nav_items = [
            ("dashboard", SIDEBAR_ICONS["dashboard"], "Dashboard"),
            ("products", SIDEBAR_ICONS["products"], "Products"),
            ("orders", SIDEBAR_ICONS["orders"], "New Order"),
            ("reports", SIDEBAR_ICONS["reports"], "Reports"),
        ]
        for page_id, icon, label in nav_items:
            self.nav_buttons[page_id] = self._create_sidebar_nav_item(page_id, icon, label)

        # Spacer
        tk.Frame(self.sidebar, bg=SIDEBAR_BG).pack(fill="both", expand=True)

        # Logout at bottom
        logout_btn = self._create_sidebar_nav_item(
            "logout",
            SIDEBAR_ICONS["logout"],
            "Sign Out",
            command=self.logout,
            foreground=SIDEBAR_MUTED_FG,
        )
        logout_btn.pack_forget()
        logout_btn.pack(fill="x", side="bottom", pady=(0, 12), padx=14)

        # ─── Content area ──────────────────────────────────────────────
        self.content_area = ttk.Frame(self.main_frame, padding=0)
        self.content_area.pack(side="left", fill="both", expand=True)

        # Force white background on content area
        style = ttk.Style()
        style.configure("White.TFrame", background="#ffffff")
        self.content_area.configure(style="White.TFrame")

        # Content header
        self.content_header = ttk.Frame(self.content_area, padding=(24, 16))
        self.content_header.pack(fill="x")
        self.page_title_var = tk.StringVar(value="Dashboard")
        ttk.Label(self.content_header, textvariable=self.page_title_var,
                  font=("Segoe UI", 16, "bold")).pack(side="left")
        self.status_label = ttk.Label(self.content_header, text="",
                                      font=("Segoe UI", 9), foreground="#64748b")
        self.status_label.pack(side="right")

        ttk.Separator(self.content_area).pack(fill="x")

        # Page container (pages stacked, only one visible)
        self.page_container = ttk.Frame(self.content_area)
        self.page_container.pack(fill="both", expand=True)

        self.pages = {}
        self._build_dashboard_page()
        self._build_products_page()
        self._build_orders_page()
        self._build_reports_page()

    def _create_sidebar_nav_item(
        self,
        page_id,
        icon,
        label,
        command=None,
        foreground=SIDEBAR_FG,
    ):
        nav_item = tk.Frame(self.sidebar, bg=SIDEBAR_BG, cursor="hand2")
        nav_item.pack(fill="x", padx=14)
        nav_item._default_foreground = foreground
        nav_item._sidebar_children = []

        icon_label = tk.Label(
            nav_item,
            text=icon,
            font=(ICON_FONT_FAMILY, 13),
            bg=SIDEBAR_BG,
            fg=foreground,
            width=2,
            anchor="center",
            cursor="hand2",
        )
        icon_label.pack(side="left", padx=(14, 10), pady=12)

        text_label = tk.Label(
            nav_item,
            text=label,
            font=("Segoe UI", 10, "bold"),
            bg=SIDEBAR_BG,
            fg=foreground,
            anchor="w",
            cursor="hand2",
        )
        text_label.pack(side="left", fill="x", expand=True, pady=12)

        nav_item._sidebar_children.extend([icon_label, text_label])
        click_command = command or (lambda selected_page_id=page_id: self.show_page(selected_page_id))

        for widget in [nav_item, icon_label, text_label]:
            widget.bind("<Button-1>", lambda _event, action=click_command: action())
            widget.bind("<Enter>", lambda _event, item=nav_item: self._nav_hover(item, True))
            widget.bind("<Leave>", lambda _event, item=nav_item: self._nav_hover(item, False))

        return nav_item

    def _configure_nav_item(self, nav_item, background, foreground, is_active=False):
        nav_item.configure(bg=background)
        for child in nav_item._sidebar_children:
            child.configure(bg=background, fg=foreground)
        nav_item._sidebar_children[1].configure(
            font=("Segoe UI", 10, "bold" if is_active else "normal")
        )

    def _nav_hover(self, nav_item, entering):
        if nav_item.cget("bg") == SIDEBAR_ACTIVE_BG:
            return
        foreground = getattr(nav_item, "_default_foreground", SIDEBAR_FG)
        self._configure_nav_item(
            nav_item,
            SIDEBAR_HOVER_BG if entering else SIDEBAR_BG,
            foreground,
        )

    def show_page(self, page_id):
        """Switch visible page and highlight sidebar."""
        for frame in self.pages.values():
            frame.pack_forget()
        self.pages[page_id].pack(fill="both", expand=True)
        # Update sidebar — active gets slightly lighter bg, others stay uniform
        for pid, btn in self.nav_buttons.items():
            if pid == page_id:
                self._configure_nav_item(btn, SIDEBAR_ACTIVE_BG, "#ffffff", is_active=True)
            else:
                self._configure_nav_item(btn, SIDEBAR_BG, SIDEBAR_FG)
        titles = {"dashboard": "Dashboard", "products": "Products",
                  "orders": "New Order", "reports": "Reports"}
        self.page_title_var.set(titles.get(page_id, ""))
        self.current_page = page_id

    def logout(self):
        self.main_frame.destroy()
        self.cart_quantities_by_product_id.clear()
        self.password_var.set("")
        self._fade_out(self._show_login_after_logout)

    def _show_login_after_logout(self):
        self._build_login_view()
        self._fade_in()


    # ═══════════════════════════════════════════════════════════════════════
    # DASHBOARD PAGE
    # ═══════════════════════════════════════════════════════════════════════
    def refresh_all_views(self):
        self.refresh_dashboard()
        self.refresh_products()
        self.refresh_product_choices()
        self.refresh_cart()
        self.refresh_reports()

def create_application(root):
    project_directory = Path(__file__).parent
    connection = create_connection(project_directory / "inventory.db")
    initialize_database(connection)

    inventory_repository = InventoryRepository(connection)
    customer_repository = CustomerRepository(connection)
    order_repository = OrderRepository(connection)
    email_log_repository = EmailLogRepository(connection)
    file_service = FileService(project_directory)
    email_service = SmtpEmailService()

    inventory_service = InventoryService(inventory_repository, file_service)
    order_service = OrderService(
        inventory_repository, customer_repository, order_repository,
        email_log_repository, email_service, file_service)
    report_service = ReportService(
        inventory_repository, order_repository, email_log_repository, file_service)
    dashboard_service = DashboardService(inventory_repository, order_repository)

    return ProductInventoryApp(
        root, inventory_service, order_service, report_service,
        dashboard_service, connection)
