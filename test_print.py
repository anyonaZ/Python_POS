from escpos.printer import File

PRINTER_DEVICE = "/dev/usb/lp0"

try:
    p = File(PRINTER_DEVICE)
    p.text("OMPO SHOP\n")
    p.text("SALES RECEIPT\n")
    p.text("--------------------------\n")
    p.text("SALES RECEIPT\n")
    p.text("Time: 2026-03-13 16:40:12\n\n")
    p.text("Cashier: Anyona\n")
    p.text("--------------------------\n")
    p.text("Mojito (Regular)\n")
    p.text("    2 x 250.00 = KSh 500.00\n")
    p.text("African Coffee (Milk)\n")
    p.text("    1 x 180.00 = KSh 180.00\n")
    p.text("Burger (Beef + Fries)\n")
    p.text("    1 x 650.00 = KSh 650.00\n")
    p.text("--------------------------\n")
    p.text("TOTAL: KSh 1330.00\n\n")
    p.text("Thank you!\n\n")
    p.cut()
    print("Print job sent successfully.")
except Exception as e:
    print(f"Printing failed: {e}")