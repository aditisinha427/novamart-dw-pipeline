
import os
import random
from datetime import datetime, timedelta
from decimal import Decimal

import mysql.connector
from faker import Faker
from dotenv import load_dotenv

load_dotenv()

fake = Faker()
Faker.seed(42)
random.seed(42)


def get_connection():
    connection = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("OLTP_DB")
    )

    return connection

def generate_categories(cursor):
    categories = [
        ("Electronics", "Electronic devices and accessories"),
        ("Apparel", "Clothing and fashion products"),
        ("Groceries", "Food and daily essentials"),
        ("Beauty", "Skincare and personal care products"),
        ("Home & Kitchen", "Household and kitchen products"),
        ("Sports", "Sports and fitness equipment"),
        ("Books", "Books and educational materials"),
        ("Furniture", "Home and office furniture")
    ]

    query = """
        INSERT INTO categories
        (category_name, description)
        VALUES (%s, %s)
    """

    cursor.executemany(query, categories)

    print(f"Inserted {cursor.rowcount} categories.")


def generate_stores(cursor):
    locations = [
        ("New Delhi", "North"),
        ("Chandigarh", "North"),
        ("Lucknow", "North"),
        ("Bengaluru", "South"),
        ("Chennai", "South"),
        ("Hyderabad", "South"),
        ("Kolkata", "East"),
        ("Ranchi", "East"),
        ("Bhubaneswar", "East"),
        ("Mumbai", "West"),
        ("Pune", "West"),
        ("Ahmedabad", "West")
    ]

    stores = []

    for city, region in locations:
        store_name = f"NovaMart {city}"
        manager_name = fake.name()

        store_type = random.choice([
            "Flagship",
            "Express",
            "Online"
        ])

        stores.append((
            store_name,
            city,
            region,
            manager_name,
            store_type
        ))

    query = """
        INSERT INTO stores
        (store_name, city, region, manager_name, store_type)
        VALUES (%s, %s, %s, %s, %s)
    """

    cursor.executemany(query, stores)

    print(f"Inserted {cursor.rowcount} stores.")

def generate_products(cursor):
    product_catalog = {
        "Electronics": [
            "Laptop", "Headphones", "Smartphone",
            "Keyboard", "Monitor"
        ],
        "Apparel": [
            "T-Shirt", "Jeans", "Jacket",
            "Dress", "Sweater"
        ],
        "Groceries": [
            "Rice", "Coffee", "Olive Oil",
            "Pasta", "Cereal"
        ],
        "Beauty": [
            "Face Wash", "Sunscreen", "Shampoo",
            "Moisturizer", "Serum"
        ],
        "Home & Kitchen": [
            "Cookware Set", "Blender", "Dinner Set",
            "Kettle", "Water Bottle"
        ],
        "Sports": [
            "Yoga Mat", "Dumbbells", "Football",
            "Tennis Racket", "Running Shoes"
        ],
        "Books": [
            "Fiction Book", "History Book", "Cookbook",
            "Science Book", "Biography"
        ],
        "Furniture": [
            "Office Chair", "Study Table", "Bookshelf",
            "Coffee Table", "Sofa"
        ]
    }

    cursor.execute("""
        SELECT category_id, category_name
        FROM categories
        ORDER BY category_id
    """)

    categories = cursor.fetchall()
    products = []

    for category_id, category_name in categories:
        for item in product_catalog[category_name]:
            for variant in ["Standard", "Premium"]:
                product_name = f"{item} {variant}"

                unit_price = Decimal(
                    str(round(random.uniform(5, 1200), 2))
                )

                sku = f"SKU-{len(products) + 1:04d}"

                products.append((
                    category_id,
                    product_name,
                    unit_price,
                    sku
                ))

    # Inject inconsistent names into 10% of products
    anomaly_indices = random.sample(
        range(len(products)),
        int(len(products) * 0.10)
    )

    for i in anomaly_indices:
        category_id, name, price, sku = products[i]

        products[i] = (
            category_id,
            f"  {name.upper()}  ",
            price,
            sku
        )

    query = """
        INSERT INTO products
        (category_id, product_name, unit_price, sku)
        VALUES (%s, %s, %s, %s)
    """

    cursor.executemany(query, products)

    print(f"Inserted {cursor.rowcount} products.")

def generate_customers(cursor):
    customers = []

    for _ in range(250):
        full_name = fake.name()
        email = fake.unique.email()
        city = fake.city()
        address = fake.street_address()

        loyalty_tier = random.choice([
            "Standard", "Silver", "Gold"
        ])

        signup_date = fake.date_between(
            start_date=datetime(2021, 1, 1).date(),
            end_date=datetime(2024, 12, 31).date()
        )

        customers.append([
            full_name,
            email,
            city,
            address,
            loyalty_tier,
            signup_date
        ])

    # Anomaly 1: Missing emails (8%)
    null_indices = random.sample(
        range(250), 20
    )

    for i in null_indices:
        customers[i][1] = None

    # Anomaly 2: Inconsistent names (10%)
    name_indices = random.sample(
        range(250), 25
    )

    for i in name_indices:
        customers[i][0] = (
            f"  {customers[i][0].upper()}  "
        )

    # Anomaly 3: Duplicate customers (~3%)
    valid_indices = [
        i for i in range(250)
        if customers[i][1] is not None
    ]

    duplicate_indices = random.sample(
        valid_indices, 8
    )

    for i in duplicate_indices:
        customers.append(customers[i].copy())

    query = """
        INSERT INTO customers
        (
            full_name,
            email,
            city,
            address,
            loyalty_tier,
            signup_date
        )
        VALUES (%s, %s, %s, %s, %s, %s)
    """

    cursor.executemany(query, customers)

    print(f"Inserted {cursor.rowcount} customers.")

def generate_orders(cursor):
    cursor.execute("""
        SELECT customer_id, signup_date
        FROM customers
        ORDER BY customer_id
    """)
    customers = cursor.fetchall()

    cursor.execute("""
        SELECT store_id
        FROM stores
        ORDER BY store_id
    """)
    store_ids = [row[0] for row in cursor.fetchall()]

    orders = []

    start_date = datetime(2025, 1, 1)
    end_date = datetime(2026, 6, 30, 23, 59, 59)

    for _ in range(1000):
        customer_id, signup_date = random.choice(customers)
        store_id = random.choice(store_ids)

        earliest_date = max(
            start_date,
            datetime.combine(
                signup_date, datetime.min.time()
            )
        )

        total_seconds = int(
            (end_date - earliest_date).total_seconds()
        )

        order_date = earliest_date + timedelta(
            seconds=random.randint(0, total_seconds)
        )

        orders.append((
            customer_id,
            store_id,
            order_date
        ))

    query = """
        INSERT INTO orders
        (customer_id, store_id, order_date)
        VALUES (%s, %s, %s)
    """

    cursor.executemany(query, orders)

    print(f"Inserted {cursor.rowcount} orders.")

def generate_order_items(cursor):
    cursor.execute("""
        SELECT order_id
        FROM orders
        ORDER BY order_id
    """)
    order_ids = [row[0] for row in cursor.fetchall()]

    cursor.execute("""
        SELECT product_id, unit_price
        FROM products
        ORDER BY product_id
    """)
    products = cursor.fetchall()

    order_items = []

    for order_id in order_ids:
        num_items = random.choices(
            [1, 2, 3, 4, 5],
            weights=[20, 30, 30, 15, 5],
            k=1
        )[0]

        selected_products = random.sample(
            products, num_items
        )

        for product_id, unit_price in selected_products:
            quantity = random.randint(1, 10)

            gross_amount = unit_price * quantity

            discount_rate = random.choice([
                Decimal("0.00"),
                Decimal("0.05"),
                Decimal("0.10"),
                Decimal("0.15"),
                Decimal("0.20")
            ])

            discount_amount = (
                gross_amount * discount_rate
            ).quantize(Decimal("0.01"))

            order_items.append([
                order_id,
                product_id,
                quantity,
                unit_price,
                discount_amount
            ])

    # Inject negative discounts into 2% of records
    anomaly_indices = random.sample(
        range(len(order_items)),
        round(len(order_items) * 0.02)
    )

    for i in anomaly_indices:
        order_items[i][4] = -Decimal(
            str(random.randint(1, 50))
        )

    query = """
        INSERT INTO order_items
        (
            order_id,
            product_id,
            quantity,
            unit_price,
            discount_amount
        )
        VALUES (%s, %s, %s, %s, %s)
    """

    cursor.executemany(query, order_items)

    print(f"Inserted {cursor.rowcount} order items.")
    print(f"Injected {len(anomaly_indices)} negative discounts.")

def reset_seeds():
    random.seed(42)
    fake.seed_instance(42)
    fake.unique.clear()

def main():
    connection = get_connection()
    cursor = connection.cursor()

    try:
        tables = (
            "categories",
            "stores",
            "products",
            "customers",
            "orders",
            "order_items"
        )

        # Ensure the database is empty
        for table in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")

            if cursor.fetchone()[0] > 0:
                raise ValueError(
                    f"{table} already contains data. "
                    "Run the generator on an empty database."
                )

        # Stage 1: Categories and Stores
        reset_seeds()
        generate_categories(cursor)
        generate_stores(cursor)

        # Stage 2: Products and Customers
        reset_seeds()
        generate_products(cursor)
        generate_customers(cursor)

        # Stage 3: Orders and Order Items
        reset_seeds()
        generate_orders(cursor)
        generate_order_items(cursor)

        connection.commit()

        print("All tables populated successfully!")

    except Exception as e:
        connection.rollback()
        print(f"Error: {e}")
        raise

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    main()