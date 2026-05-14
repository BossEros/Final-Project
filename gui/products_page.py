import tkinter as tk
from tkinter import messagebox, ttk

from gui.app_constants import CONTENT_BG


class ProductsPageMixin:
    def _build_products_page(self):
        page = ttk.Frame(self.page_container, padding=24)
        self.pages["products"] = page

        # Top: compact product actions
        top = ttk.Frame(page)
        top.pack(fill="x", pady=(0, 16))

        actions = ttk.Labelframe(top, text="  Product Actions  ", padding=16)
        actions.pack(fill="x")

        self.product_name_var = tk.StringVar()
        self.product_price_var = tk.StringVar()
        self.product_quantity_var = tk.StringVar()

        ttk.Button(
            actions,
            text="Add Product",
            command=self.show_add_product_dialog,
            style="ProductAdd.TButton",
            width=16,
        ).pack(side="left", padx=(0, 8))
        self.update_product_button = ttk.Button(
            actions,
            text="Update Product",
            command=self.show_update_product_dialog,
            style="ProductUpdate.TButton",
            width=16,
            state="disabled",
        )
        self.update_product_button.pack(side="left", padx=(0, 8))
        self.delete_product_button = ttk.Button(
            actions,
            text="Delete Product",
            command=self.delete_product,
            style="ProductDelete.TButton",
            width=16,
            state="disabled",
        )
        self.delete_product_button.pack(side="left")

        # Search
        search_row = ttk.Frame(page)
        search_row.pack(fill="x", pady=(0, 8))
        ttk.Label(search_row, text="Search:", font=("Segoe UI", 9)).pack(side="left")
        search_entry = ttk.Entry(search_row, textvariable=self.search_var, width=30)
        search_entry.pack(side="left", padx=(8, 0))
        search_entry.bind("<KeyRelease>", self._filter_products)

        # Products table
        table_frame = ttk.Frame(page)
        table_frame.pack(fill="both", expand=True)

        self.products_tree = ttk.Treeview(
            table_frame,
            columns=("name", "price", "qty", "sold"),
            show="headings", height=14)
        self.products_tree.heading("name", text="Product Name")
        self.products_tree.heading("price", text="Price (₱)")
        self.products_tree.heading("qty", text="On Hand")
        self.products_tree.heading("sold", text="Sold")
        self.products_tree.column("name", width=320)
        self.products_tree.column("price", width=100, anchor="e")
        self.products_tree.column("qty", width=90, anchor="center")
        self.products_tree.column("sold", width=80, anchor="center")

        psb = ttk.Scrollbar(table_frame, orient="vertical",
                            command=self.products_tree.yview)
        self.products_tree.configure(yscrollcommand=psb.set)
        self.products_tree.pack(side="left", fill="both", expand=True)
        psb.pack(side="right", fill="y")
        self.products_tree.bind("<<TreeviewSelect>>", self.populate_product_form)


    # ═══════════════════════════════════════════════════════════════════════
    # ORDERS PAGE
    # ═══════════════════════════════════════════════════════════════════════

    def show_add_product_dialog(self):
        self.product_name_var.set("")
        self.product_price_var.set("")
        self.product_quantity_var.set("")
        self.show_product_form_dialog("Add Product", "Save Product", self.add_product)

    def show_update_product_dialog(self):
        if not self.selected_product_id:
            self.show_error("Select a product from the table first.")
            return
        try:
            product = self.inventory_service.get_product(self.selected_product_id)
        except ValueError as error:
            self.show_error(error)
            return
        self.product_name_var.set(product.name)
        self.product_price_var.set(f"{product.price:.2f}")
        self.product_quantity_var.set(str(product.quantity_on_hand))
        self.show_product_form_dialog("Update Product", "Update Product", self.update_product)

    def show_product_form_dialog(self, title, submit_text, submit_command):
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        dialog.configure(background=CONTENT_BG)

        content = ttk.Frame(dialog, padding=24)
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=1)

        ttk.Label(content, text="Product Name", font=("Segoe UI", 9, "bold")).grid(
            row=0, column=0, sticky="w"
        )
        name_entry = ttk.Entry(content, textvariable=self.product_name_var, font=("Segoe UI", 10))
        name_entry.grid(row=1, column=0, sticky="ew", pady=(4, 14))

        amount_row = ttk.Frame(content)
        amount_row.grid(row=2, column=0, sticky="ew")
        amount_row.columnconfigure(0, weight=1)
        amount_row.columnconfigure(1, weight=1)

        price_column = ttk.Frame(amount_row)
        price_column.grid(row=0, column=0, sticky="ew", padx=(0, 12))
        ttk.Label(price_column, text="Price (₱)", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        ttk.Entry(price_column, textvariable=self.product_price_var, font=("Segoe UI", 10)).pack(
            fill="x", pady=(4, 0)
        )

        quantity_column = ttk.Frame(amount_row)
        quantity_column.grid(row=0, column=1, sticky="ew")
        ttk.Label(quantity_column, text="Qty on Hand", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        ttk.Entry(
            quantity_column,
            textvariable=self.product_quantity_var,
            font=("Segoe UI", 10),
        ).pack(fill="x", pady=(4, 0))

        button_row = ttk.Frame(content)
        button_row.grid(row=3, column=0, sticky="e", pady=(22, 0))
        ttk.Button(button_row, text="Cancel", command=dialog.destroy, width=12).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(
            button_row,
            text=submit_text,
            command=lambda: submit_command(dialog),
            style="Success.TButton",
            width=16,
        ).pack(side="left")

        dialog.bind("<Return>", lambda _event: submit_command(dialog))
        dialog.bind("<Escape>", lambda _event: dialog.destroy())
        self._center_window(dialog, 440, 250)
        name_entry.focus_set()
        dialog.wait_window()

    def add_product(self, dialog=None):
        try:
            product = self.inventory_service.add_product(
                self.product_name_var.get(),
                self.product_price_var.get(),
                self.product_quantity_var.get(),
            )
        except ValueError as error:
            self.show_error(error)
            return
        if dialog is not None:
            dialog.destroy()
        self.clear_product_form()
        self.refresh_all_views()
        self.show_product_success_dialog(
            "Product added",
            f"{product.name} was added successfully.",
            {
                "Product": product.name,
                "Price": f"PHP {product.price:,.2f}",
                "Qty on Hand": product.quantity_on_hand,
            },
        )
        self._toast("Product Added", "Product saved successfully.", "success")
        self._set_status("Product added successfully")

    def update_product(self, dialog=None):
        if not self.selected_product_id:
            self.show_error("Select a product from the table first.")
            return
        try:
            product = self.inventory_service.update_product(
                self.selected_product_id,
                self.product_name_var.get(),
                self.product_price_var.get(),
                self.product_quantity_var.get(),
            )
        except ValueError as error:
            self.show_error(error)
            return
        if dialog is not None:
            dialog.destroy()
        self.clear_product_form()
        self.refresh_all_views()
        self.show_product_success_dialog(
            "Product updated",
            f"{product.name} was updated successfully.",
            {
                "Product": product.name,
                "Price": f"PHP {product.price:,.2f}",
                "Qty on Hand": product.quantity_on_hand,
            },
        )
        self._toast("Updated", "Product updated.", "info")
        self._set_status("Product updated")

    def delete_product(self):
        if not self.selected_product_id:
            self.show_error("Select a product from the table first.")
            return
        if not messagebox.askyesno("Confirm", "Delete this product?"):
            return
        try:
            product = self.inventory_service.get_product(self.selected_product_id)
            self.inventory_service.delete_product(self.selected_product_id)
        except ValueError as error:
            self.show_error(error)
            return
        self.clear_product_form()
        self.refresh_all_views()
        self.show_product_success_dialog(
            "Product deleted",
            f"{product.name} was deleted successfully.",
            {"Product": product.name},
        )
        self._toast("Deleted", "Product removed.", "warning")
        self._set_status("Product deleted")

    def populate_product_form(self, _event):
        pid = self._get_selected_tree_item_id(self.products_tree)
        if not pid:
            return
        try:
            product = self.inventory_service.get_product(pid)
        except ValueError as error:
            self.show_error(error)
            return
        self.selected_product_id = product.product_id
        self.product_name_var.set(product.name)
        self.product_price_var.set(f"{product.price:.2f}")
        self.product_quantity_var.set(str(product.quantity_on_hand))
        self.set_product_action_buttons_enabled(True)

    def clear_product_form(self):
        self.selected_product_id = None
        self.product_name_var.set("")
        self.product_price_var.set("")
        self.product_quantity_var.set("")
        if self.products_tree.selection():
            self.products_tree.selection_remove(self.products_tree.selection())
        self.set_product_action_buttons_enabled(False)

    def set_product_action_buttons_enabled(self, enabled):
        if not hasattr(self, "update_product_button"):
            return
        state = "normal" if enabled else "disabled"
        self.update_product_button.configure(state=state)
        self.delete_product_button.configure(state=state)

    def _filter_products(self, _event=None):
        self.clear_product_form()
        term = self.search_var.get().strip().lower()
        self._clear_tree(self.products_tree)
        for product in self.inventory_service.list_products():
            if term and term not in product.name.lower():
                continue
            self.products_tree.insert("", "end", iid=product.product_id, values=(
                product.name, f"{product.price:.2f}",
                product.quantity_on_hand, product.quantity_sold))


    # ═══════════════════════════════════════════════════════════════════════
    # ORDER / CART ACTIONS
    # ═══════════════════════════════════════════════════════════════════════

    def refresh_products(self):
        self._clear_tree(self.products_tree)
        for product in self.inventory_service.list_products():
            self.products_tree.insert("", "end", iid=product.product_id, values=(
                product.name, f"{product.price:.2f}",
                product.quantity_on_hand, product.quantity_sold))

    def refresh_product_choices(self):
        self.product_choice_ids_by_label.clear()
        labels = []
        for product in self.inventory_service.list_products():
            label = f"{product.name}  (Stock: {product.quantity_on_hand}, ₱{product.price:.2f})"
            labels.append(label)
            self.product_choice_ids_by_label[label] = product.product_id
        self.order_product_combo["values"] = labels
        if labels and self.order_product_var.get() not in labels:
            self.order_product_var.set(labels[0])
        elif not labels:
            self.order_product_var.set("")
