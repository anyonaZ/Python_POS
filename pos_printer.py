import csv
import json
import os
import uuid
from datetime import datetime
from getpass import getuser

from escpos.printer import File

PRINTER_DEVICE = "/dev/usb/lp0"
ITEMS_FILE = "items.json"
TRANSACTIONS_FILE = "transactions.csv"
TRANSACTION_ITEMS_FILE = "transaction_items.csv"
RECEIPT_COUNTER_FILE = "receipt_counter.txt"


def ensure_files_exist():
    if not os.path.exists(ITEMS_FILE):
        with open(ITEMS_FILE, "w", encoding="utf-8") as f:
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
                "unit_price",
                "quantity",
                "line_total"
            ])

    if not os.path.exists(RECEIPT_COUNTER_FILE):
        with open(RECEIPT_COUNTER_FILE, "w", encoding="utf-8") as f:
            f.write("0")


def load_items():
    with open(ITEMS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_items(items):
    with open(ITEMS_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2)


def list_catalog(items):
    if not items:
        print("\nNo products found.\n")
        return

    print("\n=== MENU CATALOG ===")
    for i, item in enumerate(items, start=1):
        print(f"{i}. [{item['category']}] {item['product']}")
        for j, variant in enumerate(item["variants"], start=1):
            print(f"    {j}. {variant['name']} - KSh {variant['price']:.2f}")
    print()


def add_new_product():
    items = load_items()

    category = input("Enter category (e.g. Cocktails, Coffee, Food): ").strip()
    product = input("Enter product name: ").strip()

    if not category or not product:
        print("Category and product name are required.")
        return

    variants = []
    while True:
        variant_name = input("Enter variant name (or 'done' to finish): ").strip()
        if variant_name.lower() == "done":
            break

        if not variant_name:
            print("Variant name cannot be empty.")
            continue

        try:
            price = float(input(f"Enter price for '{variant_name}': ").strip())
        except ValueError:
            print("Invalid price.")
            continue

        variants.append({
            "name": variant_name,
            "price": price
        })

    if not variants:
        print("No variants added. Product not saved.")
        return

    items.append({
        "category": category,
        "product": product,
        "variants": variants
    })

    save_items(items)
    print(f"Added product '{product}' under '{category}' successfully.\n")


def select_from_list(options, prompt):
    for idx, option in enumerate(options, start=1):
        print(f"{idx}. {option}")
    choice = input(prompt).strip()

    try:
        selected_index = int(choice) - 1
        if 0 <= selected_index < len(options):
            return options[selected_index]
    except ValueError:
        pass

    return None


def get_next_receipt_number():
    with open(RECEIPT_COUNTER_FILE, "r+", encoding="utf-8") as f:
        raw = f.read().strip()
        current = int(raw) if raw else 0
        current += 1
        f.seek(0)
        f.write(str(current))
        f.truncate()

    return f"RCP-{current:05d}"


def display_cart(cart):
    if not cart:
        print("\nCart is empty.\n")
        return

    print("\n=== CURRENT CART ===")
    for idx, item in enumerate(cart, start=1):
        print(
            f"{idx}. [{item['category']}] "
            f"{item['product']} ({item['variant']}) | "
            f"{item['quantity']} x KSh {item['unit_price']:.2f} = "
            f"KSh {item['line_total']:.2f}"
        )

    total = sum(item["line_total"] for item in cart)
    print(f"------------------------------")
    print(f"TOTAL: KSh {total:.2f}\n")


def remove_item_from_cart(cart):
    if not cart:
        print("Cart is empty. Nothing to remove.")
        return

    display_cart(cart)
    choice = input("Enter cart item number to remove: ").strip()

    try:
        idx = int(choice) - 1
        if 0 <= idx < len(cart):
            removed = cart.pop(idx)
            print(
                f"Removed: {removed['product']} "
                f"({removed['variant']}) x {removed['quantity']}"
            )
        else:
            print("Invalid item number.")
    except ValueError:
        print("Please enter a valid number.")


def choose_payment_method():
    methods = ["Cash", "M-Pesa", "Card", "Bank Transfer"]
    print("\nChoose payment method:")
    payment_method = select_from_list(methods, "Select payment method number: ")
    if not payment_method:
        print("Invalid payment method selected.")
        return None
    return payment_method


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
        p.text(
            f"  {item['quantity']} x {item['unit_price']:.2f} = "
            f"KSh {item['line_total']:.2f}\n"
        )

    p.text("------------------------------\n")
    p.set(bold=True)
    p.text(f"TOTAL: KSh {total_amount:.2f}\n")
    p.set(bold=True)
    p.text("\nPochi la Biashara: 0794350378")
    p.set(bold=False)
    p.text("\nIt's yours for the taking!\n\n\n")

    try:
        p.cut()
    except Exception:
        pass


def create_sale():
    items = load_items()
    if not items:
        print("No products available. Add products first.\n")
        return

    cashier = input("Enter cashier/user name (leave blank for system user): ").strip()
    if not cashier:
        cashier = getuser()

    cart = []

    while True:
        print("\nWhat would you like to do?")
        print("1. Add item to cart")
        print("2. Review cart")
        print("3. Remove item from cart")
        print("4. Finish cart and continue")
        print("5. Cancel sale")

        action = input("Choose an option: ").strip()

        if action == "1":
            categories = sorted(set(item["category"] for item in items))
            print("\nSelect category:")
            category = select_from_list(categories, "Choose category number: ")
            if not category:
                print("Invalid category choice.")
                continue

            products_in_category = [item for item in items if item["category"] == category]
            product_names = [item["product"] for item in products_in_category]

            print(f"\nSelect product in '{category}':")
            selected_product_name = select_from_list(product_names, "Choose product number: ")
            if not selected_product_name:
                print("Invalid product choice.")
                continue

            selected_product = next(
                item for item in products_in_category
                if item["product"] == selected_product_name
            )

            variant_names = [variant["name"] for variant in selected_product["variants"]]
            print(f"\nSelect variant for '{selected_product_name}':")
            selected_variant_name = select_from_list(variant_names, "Choose variant number: ")
            if not selected_variant_name:
                print("Invalid variant choice.")
                continue

            selected_variant = next(
                v for v in selected_product["variants"]
                if v["name"] == selected_variant_name
            )

            try:
                quantity = int(input("Enter quantity: ").strip())
                if quantity <= 0:
                    print("Quantity must be greater than zero.")
                    continue
            except ValueError:
                print("Invalid quantity.")
                continue

            line_total = selected_variant["price"] * quantity

            cart.append({
                "category": category,
                "product": selected_product_name,
                "variant": selected_variant_name,
                "unit_price": selected_variant["price"],
                "quantity": quantity,
                "line_total": line_total
            })

            print(
                f"Added: {selected_product_name} ({selected_variant_name}) "
                f"x {quantity} = KSh {line_total:.2f}"
            )

        elif action == "2":
            display_cart(cart)

        elif action == "3":
            remove_item_from_cart(cart)

        elif action == "4":
            if not cart:
                print("Cart is empty. Add at least one item first.")
                continue
            break

        elif action == "5":
            print("Sale cancelled.\n")
            return

        else:
            print("Invalid option.")

    print("\nReview cart before checkout:")
    display_cart(cart)

    confirm_review = input("Proceed to payment? (y/n): ").strip().lower()
    if confirm_review != "y":
        print("Sale cancelled before payment.\n")
        return

    payment_method = choose_payment_method()
    if not payment_method:
        print("Sale cancelled due to invalid payment method.\n")
        return

    total_amount = sum(item["line_total"] for item in cart)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    transaction_id = str(uuid.uuid4())[:8].upper()
    receipt_number = get_next_receipt_number()

    print("\n=== FINAL CONFIRMATION ===")
    print(f"Receipt No: {receipt_number}")
    print(f"Cashier: {cashier}")
    print(f"Payment Method: {payment_method}")
    print(f"Total: KSh {total_amount:.2f}")
    final_confirm = input("Confirm and print receipt? (y/n): ").strip().lower()

    if final_confirm != "y":
        print("Sale cancelled before printing.\n")
        return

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
        cart
    )

    print_receipt(
        receipt_number,
        transaction_id,
        timestamp,
        cashier,
        payment_method,
        cart,
        total_amount
    )

    print("\nSale completed successfully.")
    print(f"Receipt No: {receipt_number}")
    print(f"Transaction ID: {transaction_id}")
    print(f"Payment Method: {payment_method}")
    print(f"Total: KSh {total_amount:.2f}\n")


def main():
    ensure_files_exist()

    while True:
        print("==== SIMPLE POS MENU ====")
        print("1. List catalog")
        print("2. Add new product")
        print("3. Create sale and print receipt")
        print("4. Exit")

        choice = input("Choose an option: ").strip()

        if choice == "1":
            list_catalog(load_items())
        elif choice == "2":
            add_new_product()
        elif choice == "3":
            create_sale()
        elif choice == "4":
            print("Goodbye.")
            break
        else:
            print("Invalid choice.\n")


if __name__ == "__main__":
    main()