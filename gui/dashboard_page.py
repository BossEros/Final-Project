import tkinter as tk
from tkinter import ttk

from gui.app_constants import STATUS_COLORS


class DashboardPageMixin:
    def _build_dashboard_page(self):
        page = ttk.Frame(self.page_container, padding=24)
        self.pages["dashboard"] = page

        metrics_row = ttk.Frame(page)
        metrics_row.pack(fill="x", pady=(0, 24))

        self.active_products_var = tk.StringVar(value="0")
        self.total_orders_var = tk.StringVar(value="0")
        self.total_sales_var = tk.StringVar(value="0.00")
        self.low_stock_var = tk.StringVar(value="0")

        metrics = [
            ("Pet Products", self.active_products_var, "primary"),
            ("Orders", self.total_orders_var, "success"),
            ("Total Sales (PHP)", self.total_sales_var, "info"),
            ("Low Stock", self.low_stock_var, "danger"),
        ]
        for column_index, (label, value_var, status_key) in enumerate(metrics):
            card = ttk.Labelframe(metrics_row, text=f"  {label}  ", padding=(20, 18))
            card.grid(
                row=0,
                column=column_index,
                sticky="nsew",
                padx=(0, 16) if column_index < 3 else 0,
            )
            metrics_row.columnconfigure(column_index, weight=1)
            ttk.Label(
                card,
                textvariable=value_var,
                font=("Segoe UI", 30, "bold"),
                foreground=STATUS_COLORS[status_key],
            ).pack(anchor="center", pady=(4, 2))

        top_sellers_frame = ttk.Labelframe(page, text="  Top Sellers  ", padding=10)
        top_sellers_frame.pack(fill="x", pady=(0, 20))

        self.top_sellers_canvas = tk.Canvas(
            top_sellers_frame,
            height=260,
            bg="white",
            highlightthickness=0,
        )
        self.top_sellers_canvas.pack(fill="x")
        self.top_sellers_canvas.bind(
            "<Configure>",
            lambda _event: self.draw_top_sellers_graph(),
        )
        self.top_seller_tooltip_item_ids = ()

        alerts_frame = ttk.Labelframe(page, text="  Low Stock Alerts  ", padding=10)
        alerts_frame.pack(fill="both", expand=True)

        tree_frame = ttk.Frame(alerts_frame)
        tree_frame.pack(fill="both", expand=True)
        self.stock_alerts_tree = ttk.Treeview(
            tree_frame,
            columns=("name", "qty", "sold"),
            show="headings",
            height=5,
        )
        self.stock_alerts_tree.heading("name", text="Product Name")
        self.stock_alerts_tree.heading("qty", text="On Hand")
        self.stock_alerts_tree.heading("sold", text="Sold")
        self.stock_alerts_tree.column("name", width=350)
        self.stock_alerts_tree.column("qty", width=100, anchor="center")
        self.stock_alerts_tree.column("sold", width=100, anchor="center")
        stock_alerts_scrollbar = ttk.Scrollbar(
            tree_frame,
            orient="vertical",
            command=self.stock_alerts_tree.yview,
        )
        self.stock_alerts_tree.configure(yscrollcommand=stock_alerts_scrollbar.set)
        self.stock_alerts_tree.pack(side="left", fill="both", expand=True)
        stock_alerts_scrollbar.pack(side="right", fill="y")

    def refresh_dashboard(self):
        metrics = self.dashboard_service.get_metrics()
        self.active_products_var.set(str(metrics["active_products"]))
        self.total_orders_var.set(str(metrics["total_orders"]))
        self.total_sales_var.set(f'{metrics["total_sales"]:,.2f}')
        self.low_stock_var.set(str(metrics["low_stock_products"]))
        self.refresh_top_sellers()
        self.refresh_stock_alerts()

    def refresh_top_sellers(self):
        self.draw_top_sellers_graph()

    def draw_top_sellers_graph(self):
        canvas = self.top_sellers_canvas
        canvas.delete("all")
        self.top_seller_tooltip_item_ids = ()
        top_sellers = self.dashboard_service.get_top_sellers(limit=7)
        width = max(canvas.winfo_width(), 720)
        height = max(canvas.winfo_height(), 260)

        if not top_sellers:
            canvas.create_text(
                width / 2,
                height / 2,
                text="No sales recorded yet",
                fill="#64748b",
                font=("Segoe UI", 10),
            )
            return

        left_margin = 50
        right_margin = 24
        top_margin = 34
        bottom_margin = 74
        graph_width = max(width - left_margin - right_margin, 240)
        graph_height = max(height - top_margin - bottom_margin, 120)
        baseline_y = top_margin + graph_height
        max_quantity_sold = max(row["quantity_sold"] for row in top_sellers)
        max_quantity_sold = max(max_quantity_sold, 1)

        canvas.create_text(
            left_margin,
            10,
            text="Products ranked by quantity sold",
            anchor="w",
            fill="#374151",
            font=("Segoe UI", 9, "bold"),
        )
        canvas.create_line(
            left_margin,
            baseline_y,
            width - right_margin,
            baseline_y,
            fill="#e5e7eb",
        )
        canvas.create_text(
            left_margin - 8,
            top_margin,
            text=str(max_quantity_sold),
            anchor="e",
            fill="#94a3b8",
            font=("Segoe UI", 8),
        )
        canvas.create_text(
            left_margin - 8,
            baseline_y,
            text="0",
            anchor="e",
            fill="#94a3b8",
            font=("Segoe UI", 8),
        )

        bar_slot_width = graph_width / len(top_sellers)
        bar_width = min(48, max(28, bar_slot_width * 0.42))
        for row_index, row in enumerate(top_sellers):
            bar_tag = f"top_seller_bar_{row_index}"
            slot_left = left_margin + (row_index * bar_slot_width)
            bar_center_x = slot_left + (bar_slot_width / 2)
            bar_left = bar_center_x - (bar_width / 2)
            bar_right = bar_center_x + (bar_width / 2)
            bar_height = (row["quantity_sold"] / max_quantity_sold) * graph_height
            bar_top = baseline_y - bar_height
            product_name = self._truncate_chart_label(row["product_name"], 16)

            canvas.create_rectangle(
                bar_left,
                bar_top,
                bar_right,
                baseline_y,
                fill=STATUS_COLORS["success"],
                outline="",
                tags=(bar_tag, "top_seller_bar"),
            )
            canvas.tag_bind(
                bar_tag,
                "<Enter>",
                lambda event, top_seller=row: self.show_top_seller_tooltip(event, top_seller),
            )
            canvas.tag_bind(
                bar_tag,
                "<Motion>",
                lambda event, top_seller=row: self.show_top_seller_tooltip(event, top_seller),
            )
            canvas.tag_bind(
                bar_tag,
                "<Leave>",
                lambda _event: self.hide_top_seller_tooltip(),
            )
            canvas.create_text(
                bar_center_x,
                bar_top - 8,
                text=str(row["quantity_sold"]),
                anchor="s",
                fill="#1f2937",
                font=("Segoe UI", 8, "bold"),
            )
            canvas.create_text(
                bar_center_x,
                baseline_y + 10,
                text=product_name,
                anchor="n",
                width=max(64, bar_slot_width - 8),
                fill="#334155",
                font=("Segoe UI", 8),
            )
            canvas.create_text(
                bar_center_x,
                baseline_y + 42,
                text=f'{row["quantity_on_hand"]} left',
                anchor="n",
                fill="#64748b",
                font=("Segoe UI", 7),
            )

    def show_top_seller_tooltip(self, event, top_seller):
        canvas = self.top_sellers_canvas
        self.hide_top_seller_tooltip()
        tooltip_text = self.get_top_seller_tooltip_text(top_seller)
        text_x = event.x + 12
        text_y = event.y - 12
        text_item_id = canvas.create_text(
            text_x,
            text_y,
            text=tooltip_text,
            anchor="nw",
            fill="#111827",
            font=("Segoe UI", 8),
            width=260,
            tags=("top_seller_tooltip",),
        )
        text_bounds = canvas.bbox(text_item_id)
        background_item_id = canvas.create_rectangle(
            text_bounds[0] - 8,
            text_bounds[1] - 6,
            text_bounds[2] + 8,
            text_bounds[3] + 6,
            fill="#f8fafc",
            outline="#cbd5e1",
            tags=("top_seller_tooltip",),
        )
        canvas.tag_raise(text_item_id, background_item_id)
        self.top_seller_tooltip_item_ids = (background_item_id, text_item_id)

    def hide_top_seller_tooltip(self):
        for item_id in self.top_seller_tooltip_item_ids:
            self.top_sellers_canvas.delete(item_id)
        self.top_seller_tooltip_item_ids = ()

    @staticmethod
    def get_top_seller_tooltip_text(top_seller):
        return (
            f'{top_seller["product_name"]}\n'
            f'Sold: {top_seller["quantity_sold"]} | '
            f'On hand: {top_seller["quantity_on_hand"]}'
        )

    @staticmethod
    def _truncate_chart_label(label, max_length):
        if len(label) <= max_length:
            return label
        return f"{label[:max_length - 3]}..."

    def refresh_stock_alerts(self):
        self._clear_tree(self.stock_alerts_tree)
        for product in self.inventory_service.list_products():
            if product.quantity_on_hand <= self.dashboard_service.low_stock_quantity:
                self.stock_alerts_tree.insert(
                    "",
                    "end",
                    values=(
                        product.name,
                        product.quantity_on_hand,
                        product.quantity_sold,
                    ),
                )
