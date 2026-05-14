import tkinter as tk
from tkinter import ttk

from gui.app_constants import STATUS_COLORS
from models import Customer


class OrdersPageMixin:
    def _build_orders_page(self):
        page = ttk.Frame(self.page_container, padding=24)
        self.pages["orders"] = page

        # Checkout flow: customer details, add item, then review cart.
        order_flow = ttk.Frame(page)
        order_flow.pack(fill="both", expand=True)

        # ─── Left column: Customer + Product selection ─────────────────
        # Customer section
        cust_frame = ttk.Labelframe(order_flow, text="  Customer Details  ", padding=14)
        cust_frame.pack(fill="x", pady=(0, 12))

        self.customer_name_var = tk.StringVar()
        self.customer_email_var = tk.StringVar()

        customer_fields = ttk.Frame(cust_frame)
        customer_fields.pack(fill="x")
        customer_fields.columnconfigure(0, weight=1)
        customer_fields.columnconfigure(1, weight=1)

        ttk.Label(customer_fields, text="Name", font=("Segoe UI", 9, "bold")).grid(
            row=0, column=0, sticky="w", padx=(0, 12)
        )
        ttk.Label(customer_fields, text="Email", font=("Segoe UI", 9, "bold")).grid(
            row=0, column=1, sticky="w"
        )

        ttk.Entry(customer_fields, textvariable=self.customer_name_var,
                  font=("Segoe UI", 10)).grid(
            row=1, column=0, sticky="ew", padx=(0, 12), pady=(4, 0)
        )
        ttk.Entry(customer_fields, textvariable=self.customer_email_var,
                  font=("Segoe UI", 10)).grid(
            row=1, column=1, sticky="ew", pady=(4, 0)
        )

        # Product selection
        prod_frame = ttk.Labelframe(order_flow, text="  Add Product to Cart  ", padding=14)
        prod_frame.pack(fill="x", pady=(0, 12))

        self.order_product_var = tk.StringVar()
        self.order_quantity_var = tk.StringVar(value="1")

        add_item_row = ttk.Frame(prod_frame)
        add_item_row.pack(fill="x")
        add_item_row.columnconfigure(1, weight=1)

        ttk.Label(add_item_row, text="Product", font=("Segoe UI", 9, "bold")).grid(
            row=0, column=0, sticky="w", padx=(0, 8)
        )
        self.order_product_combo = ttk.Combobox(
            add_item_row, textvariable=self.order_product_var,
            state="readonly", font=("Segoe UI", 9))
        self.order_product_combo.grid(row=0, column=1, sticky="ew", padx=(0, 16))
        self.order_product_combo.bind("<<ComboboxSelected>>",
                                      lambda _e: self.order_product_combo.selection_clear())

        ttk.Label(add_item_row, text="Quantity", font=("Segoe UI", 9, "bold")).grid(
            row=0, column=2, sticky="w", padx=(0, 8)
        )
        ttk.Entry(
            add_item_row,
            textvariable=self.order_quantity_var,
            width=10,
            font=("Segoe UI", 10),
        ).grid(row=0, column=3, sticky="w", padx=(0, 16))

        ttk.Button(
            add_item_row,
            text="Add to Cart",
            command=self.add_selected_product_to_cart,
            style="Success.TButton",
            width=14,
        ).grid(row=0, column=4, sticky="e")

        # ─── Right column: Cart ────────────────────────────────────────
        cart_frame = ttk.Labelframe(order_flow, text="  Order Cart  ", padding=12)
        cart_frame.pack(fill="both", expand=True)

        cart_table = ttk.Frame(cart_frame)
        cart_table.pack(fill="both", expand=True)

        self.cart_tree = ttk.Treeview(
            cart_table,
            columns=("name", "qty", "price", "total"),
            show="headings", height=8)
        self.cart_tree.heading("name", text="Product")
        self.cart_tree.heading("qty", text="Qty")
        self.cart_tree.heading("price", text="Unit Price")
        self.cart_tree.heading("total", text="Subtotal")
        self.cart_tree.column("name", width=460, minwidth=320, stretch=True)
        self.cart_tree.column("qty", width=60, minwidth=60, anchor="center", stretch=False)
        self.cart_tree.column("price", width=100, minwidth=90, anchor="e", stretch=False)
        self.cart_tree.column("total", width=110, minwidth=100, anchor="e", stretch=False)

        csb = ttk.Scrollbar(cart_table, orient="vertical",
                            command=self.cart_tree.yview)
        hsb = ttk.Scrollbar(cart_frame, orient="horizontal",
                            command=self.cart_tree.xview)
        self.cart_tree.configure(yscrollcommand=csb.set, xscrollcommand=hsb.set)
        self.cart_tree.pack(side="left", fill="both", expand=True)
        csb.pack(side="right", fill="y")
        hsb.pack(fill="x", pady=(4, 0))

        # Cart footer — prominent total
        footer = ttk.Frame(cart_frame)
        footer.pack(fill="x", pady=(12, 0))

        self.cart_total_var = tk.StringVar(value="₱ 0.00")

        # Total display (large, prominent)
        total_frame = ttk.Frame(footer)
        total_frame.pack(side="left")
        ttk.Label(total_frame, text="Total:",
                  font=("Segoe UI", 11)).pack(side="left")
        ttk.Label(total_frame, textvariable=self.cart_total_var,
                  font=("Segoe UI", 18, "bold"),
                  foreground=STATUS_COLORS["success"]).pack(side="left", padx=(8, 0))

        # Cart actions
        action_frame = ttk.Frame(footer)
        action_frame.pack(side="right")
        for label, command_name, button_style in self.get_cart_action_button_specs():
            ttk.Button(
                action_frame,
                text=label,
                command=getattr(self, command_name),
                style=button_style,
                width=14,
            ).pack(side="left", padx=(0, 8) if label != "Checkout" else 0)


    # ═══════════════════════════════════════════════════════════════════════
    # REPORTS PAGE
    # ═══════════════════════════════════════════════════════════════════════

    @staticmethod
    def get_cart_action_button_specs():
        return (
            ("Remove Item", "remove_selected_cart_item", "Danger.TButton"),
            ("Clear Cart", "clear_cart", "Danger.TButton"),
            ("Checkout", "checkout_order", "Success.TButton"),
        )

    def add_selected_product_to_cart(self):
        product_label = self.order_product_var.get()
        product_id = self.product_choice_ids_by_label.get(product_label)
        if not product_id:
            self.show_error("Please select a product.")
            return
        try:
            quantity = int(self.order_quantity_var.get())
        except ValueError:
            self.show_error("Quantity must be a whole number.")
            return
        if quantity <= 0:
            self.show_error("Quantity must be greater than 0.")
            return
        self.cart_quantities_by_product_id[product_id] = (
            self.cart_quantities_by_product_id.get(product_id, 0) + quantity
        )
        self.order_quantity_var.set("1")
        self.refresh_cart()
        self._set_status(f"Added {quantity} item(s) to cart")

    def remove_selected_cart_item(self):
        pid = self._get_selected_tree_item_id(self.cart_tree)
        if not pid:
            self.show_error("Select a cart item to remove.")
            return
        self.cart_quantities_by_product_id.pop(pid, None)
        self.refresh_cart()

    def clear_cart(self):
        if not self.cart_quantities_by_product_id:
            self.show_error("The cart is already empty.")
            return
        self.cart_quantities_by_product_id.clear()
        self.refresh_cart()
        self._set_status("Cart cleared")

    def checkout_order(self):
        customer = Customer(
            self.customer_name_var.get(),
            self.customer_email_var.get(),
        )
        self._set_status("Processing order...")
        self.root.update_idletasks()

        try:
            order = self.order_service.checkout(customer, self.cart_quantities_by_product_id)
        except ValueError as error:
            self.show_error(error)
            self._set_status("")
            return

        self.cart_quantities_by_product_id.clear()
        self.customer_name_var.set("")
        self.customer_email_var.set("")
        self.refresh_all_views()
        self.show_checkout_success_dialog(order)
        self._set_status(f"Order #{order.order_id} saved - PHP {order.total_amount:,.2f}")

    # ═══════════════════════════════════════════════════════════════════════
    # DATA REFRESH
    # ═══════════════════════════════════════════════════════════════════════

    def refresh_cart(self):
        self._clear_tree(self.cart_tree)
        total = 0
        for pid, qty in self.cart_quantities_by_product_id.items():
            try:
                product = self.inventory_service.get_product(pid)
            except ValueError:
                continue
            line = round(product.price * qty, 2)
            total += line
            self.cart_tree.insert("", "end", iid=product.product_id, values=(
                product.name, qty, f"{product.price:.2f}", f"{line:.2f}"))
        self.cart_total_var.set(f"₱ {total:,.2f}")
