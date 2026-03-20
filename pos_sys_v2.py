import csv
import json
import os
import uuid
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from escpos.printer import File


PRINTER_DEVICE = "/dev/usb/lp0"
ITEMS_FILE = "items.json"
CASHIERS_FILE = "cashiers.json"
TRANSACTIONS_FILE = "transactions.csv"
TRANSACTION_ITEMS_FILE = "transaction_items.csv"
RECEIPT_COUNTER_FILE = "receipt_counter.txt"


def ensure_files_exist():
    if not os.path.exists(ITEMS_FILE):
        with open(ITEMS_FILE, "w", encoding="utf-8") as f:
            json.dump([], f, indent=2)

    if not os.path.exists(CASHIERS_FILE):
        with open(CASHIERS_FILE, "w", encoding="utf-8") as f:
            json.dump([], f, indent=2)

    if not os.path.exists(TRANSACTIONS_FILE):
        with open(TRANSACTIONS_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "receipt_number",
                "transaction_id",
                "timestamp",
                "cashier",
                "payment_method",
                "total_amount"
            ])

    if not os.path.exists(TRANSACTION_ITEMS_FILE):
        with open(TRANSACTION_ITEMS_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "receipt_number",
                "transaction_id",
                "timestamp",
                "cashier",
                "category",
                "product",
                "variant",
                "note",
                "unit_price",
                "quantity",
                "line_total"
            ])

    if not os.path.exists(RECEIPT_COUNTER_FILE):
        with open(RECEIPT_COUNTER_FILE, "w", encoding="utf-8") as f:
            f.write("0")


def load_json_file(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json_file(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def load_items():
    return load_json_file(ITEMS_FILE)


def load_cashiers():
    return load_json_file(CASHIERS_FILE)


def save_cashiers(cashiers):
    unique_cashiers = sorted(set(name.strip() for name in cashiers if name.strip()))
    save_json_file(CASHIERS_FILE, unique_cashiers)


def get_next_receipt_number():
    with open(RECEIPT_COUNTER_FILE, "r+", encoding="utf-8") as f:
        raw = f.read().strip()
        current = int(raw) if raw else 0
        current += 1
        f.seek(0)
        f.write(str(current))
        f.truncate()
    return f"RCP-{current:05d}"


def record_transaction(receipt_number, transaction_id, timestamp, cashier, payment_method, total_amount):
    with open(TRANSACTIONS_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            receipt_number,
            transaction_id,
            timestamp,
            cashier,
            payment_method,
            f"{total_amount:.2f}"
        ])


def record_transaction_items(receipt_number, transaction_id, timestamp, cashier, cart):
    with open(TRANSACTION_ITEMS_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        for item in cart:
            writer.writerow([
                receipt_number,
                transaction_id,
                timestamp,
                cashier,
                item["category"],
                item["product"],
                item["variant"],
                item["note"],
                f"{item['unit_price']:.2f}",
                item["quantity"],
                f"{item['line_total']:.2f}"
            ])


def print_receipt(receipt_number, transaction_id, timestamp, cashier, payment_method, cart, total_amount):
    p = File(PRINTER_DEVICE)

    p.set(align="center", bold=True)
    p.text("_O_MPO EXPERIENCE\n")
    p.text("SALES RECEIPT\n")
    p.text("------------------------------\n")

    p.set(align="left", bold=False)
    p.text(f"Receipt No: {receipt_number}\n")
    p.text(f"Transaction: {transaction_id}\n")
    p.text(f"Time: {timestamp}\n")
    p.text(f"Cashier: {cashier}\n")
    p.text(f"Payment: {payment_method}\n")
    p.text("------------------------------\n")

    for item in cart:
        p.text(f"{item['product']} ({item['variant']})\n")
        if item["note"]:
            p.text(f"  Note: {item['note']}\n")
        p.text(
            f"  {item['quantity']} x {item['unit_price']:.2f} = "
            f"KSh {item['line_total']:.2f}\n"
        )

    p.text("------------------------------\n")
    p.set(bold=True)
    p.text(f"TOTAL: KSh {total_amount:.2f}\n")
    p.set(bold=True)
    p.text("\nPochi la Biashara: 0794350378!\n\n\n")
    p.set(bold=False)
    p.text("\nIt's yours for the taking!\n\n\n")

    try:
        p.cut()
    except Exception:
        pass


class POSApp:
    def __init__(self, root):
        self.root = root
        self.root.title("POS System")
        self.root.geometry("1280x800")
        self.root.configure(bg="#0f0f0f")
        self.root.minsize(1150, 700)

        ensure_files_exist()

        self.items = load_items()
        self.cashiers = load_cashiers()
        self.cart = []

        self.selected_category = tk.StringVar()
        self.selected_product = tk.StringVar()
        self.selected_variant = tk.StringVar()
        self.selected_cashier = tk.StringVar()
        self.payment_method = tk.StringVar(value="Cash")
        self.quantity_var = tk.StringVar(value="1")
        self.note_var = tk.StringVar(value="")

        self.subtotal_var = tk.StringVar(value="KSh 0.00")
        self.today_sales_var = tk.StringVar(value="KSh 0.00")
        self.all_sales_var = tk.StringVar(value="KSh 0.00")
        self.total_receipts_var = tk.StringVar(value="0")

        self._build_styles()
        self._build_ui()
        self._load_cashiers()
        self._load_categories()
        self.refresh_sales_dashboard()

    def _build_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure("Main.TFrame", background="#0f0f0f")
        style.configure("Card.TFrame", background="#1b1b1b")
        style.configure("Panel.TLabelframe", background="#1b1b1b", foreground="white")
        style.configure("Panel.TLabelframe.Label", background="#1b1b1b", foreground="white")
        style.configure("BW.TLabel", background="#1b1b1b", foreground="white", font=("Arial", 10))
        style.configure("Header.TLabel", background="#0f0f0f", foreground="white", font=("Arial", 20, "bold"))
        style.configure("SubHeader.TLabel", background="#0f0f0f", foreground="#d0d0d0", font=("Arial", 10))
        style.configure(
            "BW.TButton",
            background="#e6e6e6",
            foreground="black",
            padding=8,
            font=("Arial", 10, "bold")
        )
        style.map("BW.TButton", background=[("active", "#ffffff")])

        style.configure(
            "Dark.TButton",
            background="#2a2a2a",
            foreground="white",
            padding=8,
            font=("Arial", 10, "bold")
        )
        style.map("Dark.TButton", background=[("active", "#3a3a3a")])

        style.configure(
            "BW.TCombobox",
            fieldbackground="#f4f4f4",
            background="#f4f4f4",
            foreground="black"
        )

        style.configure(
            "Treeview",
            background="#ffffff",
            fieldbackground="#ffffff",
            foreground="black",
            rowheight=30,
            bordercolor="#444444",
            borderwidth=1,
            font=("Arial", 10)
        )
        style.configure(
            "Treeview.Heading",
            background="#d9d9d9",
            foreground="black",
            font=("Arial", 10, "bold")
        )
        style.map("Treeview", background=[("selected", "#444444")], foreground=[("selected", "white")])

    def _build_ui(self):
        outer = ttk.Frame(self.root, style="Main.TFrame", padding=16)
        outer.pack(fill="both", expand=True)

        header_frame = ttk.Frame(outer, style="Main.TFrame")
        header_frame.pack(fill="x", pady=(0, 12))


        content = ttk.Frame(outer, style="Main.TFrame")
        content.pack(fill="both", expand=True)

        left = ttk.Frame(content, style="Card.TFrame", padding=14)
        left.pack(side="left", fill="y", padx=(0, 10))

        right = ttk.Frame(content, style="Card.TFrame", padding=14)
        right.pack(side="right", fill="both", expand=True)

        self._build_left_panel(left)
        self._build_right_panel(right)

    def _build_left_panel(self, parent):
        cashier_box = ttk.LabelFrame(parent, text="Cashier", style="Panel.TLabelframe", padding=10)
        cashier_box.pack(fill="x", pady=(0, 9))

        ttk.Label(cashier_box, text="Select cashier", style="BW.TLabel").pack(anchor="w")
        self.cashier_combo = ttk.Combobox(
            cashier_box,
            textvariable=self.selected_cashier,
            state="readonly",
            style="BW.TCombobox",
            width=26
        )
        self.cashier_combo.pack(fill="x", pady=(3, 7))

        ttk.Button(
            cashier_box,
            text="Add New Cashier",
            style="BW.TButton",
            command=self.add_cashier
        ).pack(fill="x")

        sales_box = ttk.LabelFrame(parent, text="Sales Dashboard", style="Panel.TLabelframe", padding=12)
        sales_box.pack(fill="x", pady=(0, 9))

        ttk.Label(sales_box, text="Today's Sales", style="BW.TLabel").pack(anchor="w")
        today_sales_label = tk.Label(
            sales_box,
            textvariable=self.today_sales_var,
            bg="#1b1b1b",
            fg="white",
            font=("Arial", 14, "bold"),
            anchor="w"
        )
        today_sales_label.pack(fill="x", pady=(3, 7))

        ttk.Label(sales_box, text="All-Time Sales", style="BW.TLabel").pack(anchor="w")
        all_sales_label = tk.Label(
            sales_box,
            textvariable=self.all_sales_var,
            bg="#1b1b1b",
            fg="white",
            font=("Arial", 14, "bold"),
            anchor="w"
        )
        all_sales_label.pack(fill="x", pady=(3, 7))

        ttk.Label(sales_box, text="Total Receipts", style="BW.TLabel").pack(anchor="w")
        receipts_label = tk.Label(
            sales_box,
            textvariable=self.total_receipts_var,
            bg="#1b1b1b",
            fg="white",
            font=("Arial", 14, "bold"),
            anchor="w"
        )
        receipts_label.pack(fill="x", pady=(3, 0))

        menu_box = ttk.LabelFrame(parent, text="Add Item to Cart", style="Panel.TLabelframe", padding=10)
        menu_box.pack(fill="x", pady=(0, 8))

        ttk.Label(menu_box, text="Category", style="BW.TLabel").pack(anchor="w")
        self.category_combo = ttk.Combobox(
            menu_box,
            textvariable=self.selected_category,
            state="readonly",
            style="BW.TCombobox"
        )
        self.category_combo.pack(fill="x", pady=(4, 8))
        self.category_combo.bind("<<ComboboxSelected>>", self.on_category_selected)

        ttk.Label(menu_box, text="Product", style="BW.TLabel").pack(anchor="w")
        self.product_combo = ttk.Combobox(
            menu_box,
            textvariable=self.selected_product,
            state="readonly",
            style="BW.TCombobox"
        )
        self.product_combo.pack(fill="x", pady=(4, 8))
        self.product_combo.bind("<<ComboboxSelected>>", self.on_product_selected)

        ttk.Label(menu_box, text="Variant", style="BW.TLabel").pack(anchor="w")
        self.variant_combo = ttk.Combobox(
            menu_box,
            textvariable=self.selected_variant,
            state="readonly",
            style="BW.TCombobox"
        )
        self.variant_combo.pack(fill="x", pady=(4, 8))

        ttk.Label(menu_box, text="Quantity", style="BW.TLabel").pack(anchor="w")
        qty_entry = tk.Entry(
            menu_box,
            textvariable=self.quantity_var,
            bg="#f4f4f4",
            fg="black",
            insertbackground="black",
            relief="flat",
            font=("Arial", 10)
        )
        qty_entry.pack(fill="x", pady=(4, 8), ipady=6)

        ttk.Label(menu_box, text="Optional note", style="BW.TLabel").pack(anchor="w")
        note_entry = tk.Entry(
            menu_box,
            textvariable=self.note_var,
            bg="#f4f4f4",
            fg="black",
            insertbackground="black",
            relief="flat",
            font=("Arial", 10)
        )
        note_entry.pack(fill="x", pady=(4, 8), ipady=6)

        ttk.Button(
            menu_box,
            text="Add to Cart",
            style="BW.TButton",
            command=self.add_to_cart
        ).pack(fill="x", pady=(4, 0))

        payment_box = ttk.LabelFrame(parent, text="Checkout", style="Panel.TLabelframe", padding=10)
        payment_box.pack(fill="x")

        ttk.Label(payment_box, text="Payment Method", style="BW.TLabel").pack(anchor="w")
        self.payment_combo = ttk.Combobox(
            payment_box,
            textvariable=self.payment_method,
            state="readonly",
            style="BW.TCombobox",
            values=["Cash", "M-Pesa", "Card", "Bank Transfer"]
        )
        self.payment_combo.pack(fill="x", pady=(4, 12))

        ttk.Label(payment_box, text="Live Cart Subtotal", style="BW.TLabel").pack(anchor="w")
        subtotal_display = tk.Label(
            payment_box,
            textvariable=self.subtotal_var,
            bg="#1b1b1b",
            fg="white",
            font=("Arial", 16, "bold"),
            anchor="w"
        )
        subtotal_display.pack(fill="x", pady=(4, 12))

        ttk.Button(
            payment_box,
            text="Checkout & Print",
            style="BW.TButton",
            command=self.checkout
        ).pack(fill="x")
        ttk.Button(
            payment_box,
            text="Clear Cart",
            style="Dark.TButton",
            command=self.clear_cart
        ).pack(fill="x", pady=(6, 0))

    def _build_right_panel(self, parent):
        cart_box = ttk.LabelFrame(parent, text="Current Cart", style="Panel.TLabelframe", padding=12)
        cart_box.pack(fill="both", expand=True)

        columns = ("category", "product", "variant", "note", "unit_price", "quantity", "line_total")
        self.cart_tree = ttk.Treeview(cart_box, columns=columns, show="headings", height=18)

        headings = {
            "category": "Category",
            "product": "Product",
            "variant": "Variant",
            "note": "Note",
            "unit_price": "Unit Price",
            "quantity": "Qty",
            "line_total": "Line Total"
        }

        widths = {
            "category": 110,
            "product": 170,
            "variant": 120,
            "note": 240,
            "unit_price": 100,
            "quantity": 60,
            "line_total": 110
        }

        for col in columns:
            self.cart_tree.heading(col, text=headings[col])
            self.cart_tree.column(col, width=widths[col], anchor="center")

        self.cart_tree.pack(fill="both", expand=True, pady=(0, 12))

        actions = ttk.Frame(cart_box, style="Card.TFrame")
        actions.pack(fill="x")

        ttk.Button(actions, text="Increase Qty", style="BW.TButton", command=self.increase_qty).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Decrease Qty", style="BW.TButton", command=self.decrease_qty).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Edit Note", style="BW.TButton", command=self.edit_note).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Remove Item", style="Dark.TButton", command=self.remove_selected_item).pack(side="left")

    def _load_cashiers(self):
        self.cashiers = load_cashiers()
        self.cashier_combo["values"] = self.cashiers
        if self.cashiers and not self.selected_cashier.get():
            self.selected_cashier.set(self.cashiers[0])

    def _load_categories(self):
        categories = sorted(set(item["category"] for item in self.items))
        self.category_combo["values"] = categories
        if categories:
            self.selected_category.set(categories[0])
            self.on_category_selected()

    def on_category_selected(self, event=None):
        category = self.selected_category.get()
        products = sorted([item["product"] for item in self.items if item["category"] == category])
        self.product_combo["values"] = products
        self.selected_product.set(products[0] if products else "")
        self.on_product_selected()

    def on_product_selected(self, event=None):
        category = self.selected_category.get()
        product = self.selected_product.get()
        variants = []

        for item in self.items:
            if item["category"] == category and item["product"] == product:
                variants = [v["name"] for v in item["variants"]]
                break

        self.variant_combo["values"] = variants
        self.selected_variant.set(variants[0] if variants else "")

    def add_cashier(self):
        new_name = simpledialog.askstring("Add Cashier", "Enter cashier name:", parent=self.root)
        if not new_name:
            return

        new_name = new_name.strip()
        if not new_name:
            messagebox.showerror("Invalid Name", "Cashier name cannot be empty.")
            return

        cashiers = load_cashiers()
        cashiers.append(new_name)
        save_cashiers(cashiers)
        self._load_cashiers()
        self.selected_cashier.set(new_name)
        messagebox.showinfo("Saved", f"Cashier '{new_name}' added successfully.")

    def get_selected_variant_price(self, category, product, variant_name):
        for item in self.items:
            if item["category"] == category and item["product"] == product:
                for variant in item["variants"]:
                    if variant["name"] == variant_name:
                        return float(variant["price"])
        return None

    def add_or_merge_cart_item(self, new_item):
        for existing in self.cart:
            if (
                existing["category"] == new_item["category"]
                and existing["product"] == new_item["product"]
                and existing["variant"] == new_item["variant"]
                and existing["note"].strip().lower() == new_item["note"].strip().lower()
                and existing["unit_price"] == new_item["unit_price"]
            ):
                existing["quantity"] += new_item["quantity"]
                existing["line_total"] = existing["quantity"] * existing["unit_price"]
                self.refresh_cart_tree()
                return

        self.cart.append(new_item)
        self.refresh_cart_tree()

    def add_to_cart(self):
        category = self.selected_category.get()
        product = self.selected_product.get()
        variant = self.selected_variant.get()
        note = self.note_var.get().strip()

        if not category or not product or not variant:
            messagebox.showerror("Missing Selection", "Please choose category, product, and variant.")
            return

        try:
            quantity = int(self.quantity_var.get().strip())
            if quantity <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Quantity", "Quantity must be a whole number greater than zero.")
            return

        price = self.get_selected_variant_price(category, product, variant)
        if price is None:
            messagebox.showerror("Pricing Error", "Could not determine item price.")
            return

        new_item = {
            "category": category,
            "product": product,
            "variant": variant,
            "note": note,
            "unit_price": price,
            "quantity": quantity,
            "line_total": price * quantity
        }

        self.add_or_merge_cart_item(new_item)
        self.quantity_var.set("1")
        self.note_var.set("")

    def refresh_cart_tree(self):
        for row in self.cart_tree.get_children():
            self.cart_tree.delete(row)

        for idx, item in enumerate(self.cart):
            self.cart_tree.insert("", "end", iid=str(idx), values=(
                item["category"],
                item["product"],
                item["variant"],
                item["note"],
                f"{item['unit_price']:.2f}",
                item["quantity"],
                f"{item['line_total']:.2f}"
            ))

        total = sum(item["line_total"] for item in self.cart)
        self.subtotal_var.set(f"KSh {total:.2f}")

    def refresh_sales_dashboard(self):
        today_str = datetime.now().strftime("%Y-%m-%d")
        today_total = 0.0
        all_time_total = 0.0
        total_receipts = 0

        if os.path.exists(TRANSACTIONS_FILE):
            with open(TRANSACTIONS_FILE, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    try:
                        amount = float(row["total_amount"])
                    except (ValueError, KeyError):
                        continue

                    all_time_total += amount
                    total_receipts += 1

                    timestamp = row.get("timestamp", "")
                    if timestamp.startswith(today_str):
                        today_total += amount

        self.today_sales_var.set(f"KSh {today_total:.2f}")
        self.all_sales_var.set(f"KSh {all_time_total:.2f}")
        self.total_receipts_var.set(str(total_receipts))

    def get_selected_cart_index(self):
        selected = self.cart_tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select an item in the cart.")
            return None
        return int(selected[0])

    def remove_selected_item(self):
        idx = self.get_selected_cart_index()
        if idx is None:
            return
        self.cart.pop(idx)
        self.refresh_cart_tree()

    def increase_qty(self):
        idx = self.get_selected_cart_index()
        if idx is None:
            return
        self.cart[idx]["quantity"] += 1
        self.cart[idx]["line_total"] = self.cart[idx]["quantity"] * self.cart[idx]["unit_price"]
        self.refresh_cart_tree()

    def decrease_qty(self):
        idx = self.get_selected_cart_index()
        if idx is None:
            return
        self.cart[idx]["quantity"] -= 1
        if self.cart[idx]["quantity"] <= 0:
            self.cart.pop(idx)
        else:
            self.cart[idx]["line_total"] = self.cart[idx]["quantity"] * self.cart[idx]["unit_price"]
        self.refresh_cart_tree()

    def edit_note(self):
        idx = self.get_selected_cart_index()
        if idx is None:
            return

        current_note = self.cart[idx]["note"]
        new_note = simpledialog.askstring(
            "Edit Note",
            "Enter note:",
            initialvalue=current_note,
            parent=self.root
        )
        if new_note is None:
            return

        item = self.cart.pop(idx)
        item["note"] = new_note.strip()
        self.add_or_merge_cart_item(item)

    def clear_cart(self):
        if not self.cart:
            return
        confirm = messagebox.askyesno("Clear Cart", "Are you sure you want to clear the cart?")
        if confirm:
            self.cart = []
            self.refresh_cart_tree()

    def checkout(self):
        if not self.cart:
            messagebox.showwarning("Empty Cart", "Cart is empty.")
            return

        cashier = self.selected_cashier.get().strip()
        if not cashier:
            messagebox.showwarning("No Cashier", "Please select or add a cashier.")
            return

        payment_method = self.payment_method.get().strip()
        if not payment_method:
            messagebox.showwarning("No Payment Method", "Please choose a payment method.")
            return

        total_amount = sum(item["line_total"] for item in self.cart)
        receipt_number = get_next_receipt_number()
        transaction_id = str(uuid.uuid4())[:8].upper()
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        review_lines = [
            f"Receipt No: {receipt_number}",
            f"Cashier: {cashier}",
            f"Payment: {payment_method}",
            f"Total: KSh {total_amount:.2f}",
            "",
            "Proceed with printing and saving this sale?"
        ]
        confirm = messagebox.askyesno("Confirm Checkout", "\n".join(review_lines))
        if not confirm:
            return

        try:
            record_transaction(
                receipt_number,
                transaction_id,
                timestamp,
                cashier,
                payment_method,
                total_amount
            )
            record_transaction_items(
                receipt_number,
                transaction_id,
                timestamp,
                cashier,
                self.cart
            )
            print_receipt(
                receipt_number,
                transaction_id,
                timestamp,
                cashier,
                payment_method,
                self.cart,
                total_amount
            )
        except Exception as e:
            messagebox.showerror("Checkout Failed", f"Failed to complete sale:\n{e}")
            return

        messagebox.showinfo(
            "Sale Complete",
            f"Receipt printed and saved successfully.\n\nReceipt No: {receipt_number}\nTotal: KSh {total_amount:.2f}"
        )
        self.cart = []
        self.refresh_cart_tree()
        self.refresh_sales_dashboard()


def main():
    ensure_files_exist()
    root = tk.Tk()
    app = POSApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()