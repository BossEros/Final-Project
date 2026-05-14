import tkinter as tk
from tkinter import messagebox, ttk

from gui.app_constants import CONTENT_BG


class DialogHelpersMixin:
    STATUS_MESSAGE_VISIBLE_MS = 3500

    def show_error(self, error):
        messagebox.showerror("Error", str(error))

    def show_export_success_dialog(self, export_label, path):
        dialog = tk.Toplevel(self.root)
        dialog.title("Export Successful")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        dialog.configure(background=CONTENT_BG)

        content = ttk.Frame(dialog, padding=28)
        content.pack(fill="both", expand=True)

        ttk.Label(
            content,
            text="Export successful",
            font=("Segoe UI", 17, "bold"),
        ).pack(anchor="center")
        ttk.Label(
            content,
            text=f"{export_label} was saved successfully.",
            style="Muted.TLabel",
            font=("Segoe UI", 10),
        ).pack(anchor="center", pady=(6, 18))

        details = ttk.Frame(content)
        details.pack(fill="x", pady=(0, 22))
        self._pack_dialog_detail(details, "File", path)

        ttk.Button(
            content,
            text="OK",
            command=dialog.destroy,
            style="Success.TButton",
            width=16,
        ).pack(anchor="center")

        dialog.bind("<Return>", lambda _event: dialog.destroy())
        dialog.bind("<Escape>", lambda _event: dialog.destroy())
        self._center_window(dialog, 460, 250)
        dialog.focus_set()
        dialog.wait_window()

    def show_product_success_dialog(self, title, message, details):
        dialog = tk.Toplevel(self.root)
        dialog.title(title.title())
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        dialog.configure(background=CONTENT_BG)

        content = ttk.Frame(dialog, padding=28)
        content.pack(fill="both", expand=True)

        ttk.Label(
            content,
            text=title,
            font=("Segoe UI", 17, "bold"),
        ).pack(anchor="center")
        ttk.Label(
            content,
            text=message,
            style="Muted.TLabel",
            font=("Segoe UI", 10),
        ).pack(anchor="center", pady=(6, 18))

        details_frame = ttk.Frame(content)
        details_frame.pack(fill="x", pady=(0, 22))
        for detail_label, detail_value in details.items():
            self._pack_dialog_detail(details_frame, detail_label, detail_value)

        ttk.Button(
            content,
            text="OK",
            command=dialog.destroy,
            style="Success.TButton",
            width=16,
        ).pack(anchor="center")

        dialog.bind("<Return>", lambda _event: dialog.destroy())
        dialog.bind("<Escape>", lambda _event: dialog.destroy())
        self._center_window(dialog, 440, 270)
        dialog.focus_set()
        dialog.wait_window()

    def show_checkout_success_dialog(self, order):
        dialog = tk.Toplevel(self.root)
        dialog.title("Checkout Successful")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)
        dialog.configure(background=CONTENT_BG)

        content = ttk.Frame(dialog, padding=28)
        content.pack(fill="both", expand=True)

        ttk.Label(
            content,
            text="Checkout successful",
            font=("Segoe UI", 17, "bold"),
        ).pack(anchor="center")
        ttk.Label(
            content,
            text="The order was saved and inventory was updated.",
            style="Muted.TLabel",
            font=("Segoe UI", 10),
        ).pack(anchor="center", pady=(6, 18))

        details = ttk.Frame(content)
        details.pack(fill="x", pady=(0, 22))
        self._pack_dialog_detail(details, "Order #", order.order_id)
        self._pack_dialog_detail(details, "Customer", order.customer_name)
        self._pack_dialog_detail(details, "Total", f"PHP {order.total_amount:,.2f}")

        ttk.Button(
            content,
            text="OK",
            command=dialog.destroy,
            style="Success.TButton",
            width=16,
        ).pack(anchor="center")

        dialog.bind("<Return>", lambda _event: dialog.destroy())
        dialog.bind("<Escape>", lambda _event: dialog.destroy())
        self._center_window(dialog, 420, 280)
        dialog.focus_set()
        dialog.wait_window()

    def _pack_dialog_detail(self, parent, label, value):
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=3)
        ttk.Label(
            row,
            text=label,
            style="Muted.TLabel",
            width=11,
            anchor="w",
        ).pack(side="left")
        ttk.Label(
            row,
            text=str(value),
            font=("Segoe UI", 10, "bold"),
            wraplength=260,
            justify="left",
        ).pack(side="left", fill="x", expand=True)

    def _center_window(self, window, width, height):
        self.root.update_idletasks()
        root_x = self.root.winfo_rootx()
        root_y = self.root.winfo_rooty()
        root_width = self.root.winfo_width()
        root_height = self.root.winfo_height()
        x = root_x + (root_width - width) // 2
        y = root_y + (root_height - height) // 2
        window.geometry(f"{width}x{height}+{x}+{y}")

    def _set_status(self, text):
        self._cancel_pending_status_clear()
        self.current_status_message = text
        self.status_label.configure(text=text)
        if text:
            self.status_message_clear_after_id = self.root.after(
                self.STATUS_MESSAGE_VISIBLE_MS,
                self._clear_status_if_current,
                text,
            )

    def _cancel_pending_status_clear(self):
        pending_clear_after_id = getattr(self, "status_message_clear_after_id", None)
        if pending_clear_after_id is None:
            return
        try:
            self.root.after_cancel(pending_clear_after_id)
        except tk.TclError:
            pass
        self.status_message_clear_after_id = None

    def _clear_status_if_current(self, expected_status_message):
        if getattr(self, "current_status_message", "") != expected_status_message:
            return
        self.current_status_message = ""
        self.status_message_clear_after_id = None
        self.status_label.configure(text="")

    def _get_selected_tree_item_id(self, tree):
        sel = tree.selection()
        return sel[0] if sel else None

    def _clear_tree(self, tree):
        for item in tree.get_children():
            tree.delete(item)


# ═══════════════════════════════════════════════════════════════════════════
# APPLICATION FACTORY
# ═══════════════════════════════════════════════════════════════════════════
