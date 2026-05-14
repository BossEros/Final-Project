import webbrowser
from pathlib import Path
from tkinter import filedialog, ttk

from gui.app_constants import REPORT_EXPORT_BUTTON_LABELS_BY_TAB


class ReportsPageMixin:
    def _build_reports_page(self):
        page = ttk.Frame(self.page_container, padding=24)
        self.pages["reports"] = page
        # Export toolbar
        toolbar = ttk.Frame(page)
        toolbar.pack(fill="x", pady=(0, 12))

        ttk.Button(toolbar, text="Refresh", command=self.refresh_reports).pack(
            side="left"
        )

        export_controls = ttk.Frame(toolbar)
        export_controls.pack(side="right", anchor="e")

        report_export_actions = (
            ("Export CSV", self.export_selected_report_csv),
            ("Export PDF", self.export_selected_report_pdf),
        )
        for label, command in report_export_actions:
            button = ttk.Button(export_controls, text=label, command=command)
            button.pack(side="left", padx=(0, 6))

        # Report tabs
        report_nb = ttk.Notebook(page)
        self.report_notebook = report_nb
        report_nb.pack(fill="both", expand=True)

        # Products report
        pr_frame = ttk.Frame(report_nb, padding=8)
        report_nb.add(pr_frame, text="  Products Inventory  ")

        products_report_search_row = ttk.Frame(pr_frame)
        products_report_search_row.pack(fill="x", pady=(0, 8))
        ttk.Label(products_report_search_row, text="Search:", font=("Segoe UI", 9)).pack(side="left")
        products_report_search_entry = ttk.Entry(
            products_report_search_row,
            textvariable=self.products_report_search_var,
            width=30,
        )
        products_report_search_entry.pack(side="left", padx=(8, 0))
        products_report_search_entry.bind("<KeyRelease>", self.filter_reports)

        pr_table = ttk.Frame(pr_frame)
        pr_table.pack(fill="both", expand=True)
        self.products_report_tree = ttk.Treeview(
            pr_table,
            columns=("name", "price", "qty", "sold", "value"),
            show="headings")
        self.products_report_tree.heading("name", text="Product")
        self.products_report_tree.heading("price", text="Price (₱)")
        self.products_report_tree.heading("qty", text="On Hand")
        self.products_report_tree.heading("sold", text="Sold")
        self.products_report_tree.heading("value", text="Inventory Value (₱)")
        self.products_report_tree.column("name", width=260)
        self.products_report_tree.column("price", width=90, anchor="e")
        self.products_report_tree.column("qty", width=80, anchor="center")
        self.products_report_tree.column("sold", width=70, anchor="center")
        self.products_report_tree.column("value", width=130, anchor="e")

        prs = ttk.Scrollbar(pr_table, orient="vertical",
                            command=self.products_report_tree.yview)
        self.products_report_tree.configure(yscrollcommand=prs.set)
        self.products_report_tree.pack(side="left", fill="both", expand=True)
        prs.pack(side="right", fill="y")

        # Orders report
        or_frame = ttk.Frame(report_nb, padding=8)
        report_nb.add(or_frame, text="  Orders History  ")

        orders_report_search_row = ttk.Frame(or_frame)
        orders_report_search_row.pack(fill="x", pady=(0, 8))
        ttk.Label(orders_report_search_row, text="Search:", font=("Segoe UI", 9)).pack(side="left")
        orders_report_search_entry = ttk.Entry(
            orders_report_search_row,
            textvariable=self.orders_report_search_var,
            width=30,
        )
        orders_report_search_entry.pack(side="left", padx=(8, 0))
        orders_report_search_entry.bind("<KeyRelease>", self.filter_reports)

        or_table = ttk.Frame(or_frame)
        or_table.pack(fill="both", expand=True)
        self.orders_report_tree = ttk.Treeview(
            or_table,
            columns=("id", "customer", "email", "date", "items", "email_status", "total"),
            show="headings")
        self.orders_report_tree.heading("id", text="Order #")
        self.orders_report_tree.heading("customer", text="Customer")
        self.orders_report_tree.heading("email", text="Email")
        self.orders_report_tree.heading("date", text="Date")
        self.orders_report_tree.heading("items", text="Items Ordered")
        self.orders_report_tree.heading("email_status", text="Email Status")
        self.orders_report_tree.heading("total", text="Total (₱)")
        self.orders_report_tree.column("id", width=100)
        self.orders_report_tree.column("customer", width=140)
        self.orders_report_tree.column("email", width=170)
        self.orders_report_tree.column("date", width=130)
        self.orders_report_tree.column("items", width=280)
        self.orders_report_tree.column("email_status", width=100, anchor="center")
        self.orders_report_tree.column("total", width=100, anchor="e")

        ors = ttk.Scrollbar(or_table, orient="vertical",
                            command=self.orders_report_tree.yview)
        self.orders_report_tree.configure(yscrollcommand=ors.set)
        self.orders_report_tree.pack(side="left", fill="both", expand=True)
        ors.pack(side="right", fill="y")

    @staticmethod
    def get_report_export_button_labels(report_tab_title):
        normalized_report_tab_title = report_tab_title.strip()
        return REPORT_EXPORT_BUTTON_LABELS_BY_TAB.get(
            normalized_report_tab_title,
            REPORT_EXPORT_BUTTON_LABELS_BY_TAB["Products Inventory"],
        )

    @staticmethod
    def report_row_matches_search(report_row, search_term):
        normalized_search_term = str(search_term).strip().lower()
        if not normalized_search_term:
            return True
        return any(
            normalized_search_term in str(value).lower()
            for value in report_row.values()
        )

    # ═══════════════════════════════════════════════════════════════════════
    # PRODUCT ACTIONS
    # ═══════════════════════════════════════════════════════════════════════

    def refresh_reports(self):
        self._clear_tree(self.products_report_tree)
        self._clear_tree(self.orders_report_tree)
        products_report_search_term = self.products_report_search_var.get()
        orders_report_search_term = self.orders_report_search_var.get()
        for row in self.report_service.get_products_report():
            if not self.report_row_matches_search(row, products_report_search_term):
                continue
            self.products_report_tree.insert("", "end", values=(
                row["product_name"], f'{row["price"]:.2f}',
                row["quantity_on_hand"], row["quantity_sold"],
                f'{row["inventory_value"]:.2f}'))
        for row in self.report_service.get_orders_report():
            if not self.report_row_matches_search(row, orders_report_search_term):
                continue
            self.orders_report_tree.insert("", "end", values=(
                row["order_id"], row["customer_name"],
                row["customer_email"], row["ordered_at"],
                row["items_ordered"],
                row["email_status"], f'{row["total_amount"]:.2f}'))

    def filter_reports(self, _event=None):
        self.refresh_reports()


    # ═══════════════════════════════════════════════════════════════════════
    # EXPORT ACTIONS
    # ═══════════════════════════════════════════════════════════════════════
    def export_selected_report_csv(self):
        if self.get_selected_report_tab_title() == "Orders History":
            self.export_orders_report()
            return
        self.export_products_report()

    def export_selected_report_pdf(self):
        if self.get_selected_report_tab_title() == "Orders History":
            self.export_orders_pdf_report()
            return
        self.export_products_pdf_report()

    def export_products_report(self):
        export_path = self.ask_report_export_path("products_report.csv", ".csv")
        if export_path is None:
            self._set_status("Export canceled")
            return
        path = self.report_service.export_products_report(export_path)
        self.complete_report_export("Export CSV", path)

    def export_orders_report(self):
        export_path = self.ask_report_export_path("orders_report.csv", ".csv")
        if export_path is None:
            self._set_status("Export canceled")
            return
        path = self.report_service.export_orders_report(export_path)
        self.complete_report_export("Export CSV", path)

    def export_products_pdf_report(self):
        export_path = self.ask_report_export_path("products_report.pdf", ".pdf")
        if export_path is None:
            self._set_status("Export canceled")
            return
        try:
            path = self.report_service.export_products_pdf_report(export_path)
        except RuntimeError as error:
            self.show_error(error)
            return
        self.complete_report_export("Export PDF", path, should_open_file=True)

    def export_orders_pdf_report(self):
        export_path = self.ask_report_export_path("orders_report.pdf", ".pdf")
        if export_path is None:
            self._set_status("Export canceled")
            return
        try:
            path = self.report_service.export_orders_pdf_report(export_path)
        except RuntimeError as error:
            self.show_error(error)
            return
        self.complete_report_export("Export PDF", path, should_open_file=True)

    def complete_report_export(self, export_label, path, should_open_file=False):
        if should_open_file:
            self.open_exported_file(path)
        self.show_export_success_dialog(export_label, path)
        self._set_status(f"Exported: {path}")

    def ask_report_export_path(self, default_file_name, file_extension):
        file_type_label = "PDF files" if file_extension == ".pdf" else "CSV files"
        selected_path = filedialog.asksaveasfilename(
            title="Choose where to save the report",
            defaultextension=file_extension,
            initialfile=default_file_name,
            filetypes=((file_type_label, f"*{file_extension}"), ("All files", "*.*")),
        )
        if not selected_path:
            return None
        return Path(selected_path)

    def open_exported_file(self, path):
        webbrowser.open(Path(path).resolve().as_uri())

    def get_selected_report_tab_title(self):
        selected_report_tab_id = self.report_notebook.select()
        return self.report_notebook.tab(selected_report_tab_id, "text").strip()

    # ═══════════════════════════════════════════════════════════════════════
    # HELPERS
    # ═══════════════════════════════════════════════════════════════════════
