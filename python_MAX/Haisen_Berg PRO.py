from datetime import datetime


# ================== USER SYSTEM ==================

users = {}

def register():
    print("\n=== REGISTER ===")
    while True:
        username = input("Enter username: ")

        if username in users:
            print("Username already exists!")
        else:
            password = input("Enter password: ")
            users[username] = password
            print("User registered successfully.")

        again = input("Register another user? (y/n): ").lower()
        if again == "n":
            break



def login():
    print("\n=== LOGIN ===")
    while True:
        username = input("Enter username: ")

        if username not in users:
            print("Username not found. Try again.\n")
            continue

        password = input("Enter password: ")

        if users[username] == password:
            print("Login successful!\n")
            return username
        else:
            print("Wrong password! Try again.\n")



products = [
    {"code": 1, "name": "Soda", "price": 100000},
    {"code": 2, "name": "Sausage", "price": 75000},
    {"code": 3, "name": "Chocolate", "price": 5000},
    {"code": 4, "name": "Yogurt", "price": 60000},
    {"code": 5, "name": "Chai", "price": 150000},
    {"code": 6, "name": "Orange juice", "price": 100000},
    {"code": 7, "name": "Banana juice", "price": 120000},
    {"code": 8, "name": "Mango juice", "price": 150000},
    {"code": 9, "name": "Chips", "price": 45000},
    {"code": 10, "name": "Cheese crunch", "price": 30000},
    {"code": 11, "name": "Spicy crunch", "price": 35000},
    {"code": 12, "name": "Detergent", "price": 110000},
    {"code": 13, "name": "Ice cream", "price": 40000},
    {"code": 14, "name": "Ice drink", "price": 120000},
    {"code": 15, "name": "Mineral water", "price": 20000}
]



def show_products():
    print("\nAvailable products:")
    print(f"{'Code':<6}{'Product':<20}{'Price':>10}")
    print("-" * 40)
    for p in products:
        print(f"{p['code']:<6}{p['name']:<20}{p['price']:>10,}")



def shopping():
    selected_items = {}

    while True:
        user_input = input("\nEnter product code (or 'done'): ")

        if user_input.lower() == "done":
            break

        if not user_input.isdigit():
            print("Please enter a valid number!")
            continue

        code = int(user_input)
        product = next((p for p in products if p["code"] == code), None)

        if not product:
            print("Invalid product code!")
            continue

        qty_input = input("Enter quantity: ")

        if not qty_input.isdigit() or int(qty_input) <= 0:
            print("Invalid quantity!")
            continue

        quantity = int(qty_input)

        if code in selected_items:
            selected_items[code]["quantity"] += quantity
        else:
            selected_items[code] = {
                "name": product["name"],
                "price": product["price"],
                "quantity": quantity
            }

        print(f"Added: {product['name']} x {quantity}")

    return selected_items



def apply_discount(total_price):
    discount_code = input("Enter discount code (if none, press Enter): ")
    discount_percent = 0

    if discount_code == "SAVE10":
        discount_percent = 10
    elif discount_code == "SAVE20":
        discount_percent = 20
    elif discount_code != "":
        print("Invalid discount code.")

    discount_amount = (total_price * discount_percent) // 100
    final_price = total_price - discount_amount

    return discount_percent, discount_amount, final_price



def print_invoice(username, selected_items):
    if not selected_items:
        print("No items selected.")
        return

    now = datetime.now()
    current_time = now.strftime("%Y-%m-%d %H:%M:%S")

    print("\n" + "="*70)
    print(" " * 25 + "🧾 SALES INVOICE")
    print("="*70)
    print(f"Customer: {username}")
    print(f"Date & Time: {current_time}")
    print(f"{'Code':<6}{'Product':<20}{'Qty':<6}{'Price':>12}{'Total':>15}")
    print("-"*70)

    total_price = 0

    for code, item in selected_items.items():
        item_total = item["price"] * item["quantity"]
        total_price += item_total

        print(f"{code:<6}{item['name']:<20}{item['quantity']:<6}"
              f"{item['price']:>12,}{item_total:>15,}")

    print("-"*70)

    discount_percent, discount_amount, final_price = apply_discount(total_price)

    print(f"{'Total:':<44}{total_price:>25,}")
    print(f"{'Discount (' + str(discount_percent) + '%):':<44}{'-' + format(discount_amount, ','):>25}")
    print("="*70)
    print(f"{'Final Price:':<44}{final_price:>25,}")
    print("="*70)



register()
logged_user = login()
show_products()
cart = shopping()
print_invoice(logged_user, cart)