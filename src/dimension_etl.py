import calendar

from datetime import timedelta
from datetime import datetime

from src.base_etl import BaseETL
from src.exceptions import DataValidationError


class DateETL(BaseETL):

    def extract(self):

        query = """
            SELECT
                MIN(DATE(order_date)) AS min_date,
                MAX(DATE(order_date)) AS max_date
            FROM orders
        """

        return self.db.fetch_all(query)
    def transform(self, data):

        if not data or data[0]["min_date"] is None:
            raise DataValidationError(
                "No order dates found in source database"
            )

        min_date = data[0]["min_date"]
        max_date = data[0]["max_date"]

        start_date = min_date.replace(day=1)

        last_day = calendar.monthrange(
            max_date.year,
            max_date.month
        )[1]

        end_date = max_date.replace(day=last_day)

        records = []

        current_date = start_date

        while current_date <= end_date:

            record = (
                int(current_date.strftime("%Y%m%d")),
                current_date,
                current_date.day,
                calendar.day_name[current_date.weekday()],
                current_date.isoweekday(),
                current_date.month,
                calendar.month_name[current_date.month],
                (current_date.month - 1) // 3 + 1,
                current_date.year,
                int(current_date.isoweekday() >= 6)
            )

            records.append(record)

            current_date += timedelta(days=1)

        self.logger.info(
            "Generated calendar from %s to %s",
            start_date,
            end_date
        )

        return records

    def load(self, data):

        query = """
            INSERT INTO dim_date (
                date_key,
                full_date,
                day_of_month,
                day_name,
                day_of_week,
                month_number,
                month_name,
                quarter,
                year,
                is_weekend
            )
            VALUES (
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s
            )
            ON DUPLICATE KEY UPDATE
                date_key = date_key
        """

        self.db.execute_many(query, data)

        return len(data)

class CustomerETL(BaseETL):

    def __init__(self, db):
        super().__init__(db)
        self.customer_id_map = {}

    def extract(self):

        query = """
            SELECT
                customer_id,
                full_name,
                email,
                city,
                address,
                loyalty_tier,
                signup_date
            FROM customers
            ORDER BY customer_id
        """

        return self.db.fetch_all(query)

    def transform(self, data):

        records = []
        seen_customers = {}

        self.customer_id_map = {}

        duplicates_removed = 0
        missing_emails = 0
        names_cleaned = 0

        for row in data:

            customer = row.copy()

            customer_id = customer["customer_id"]

            original_name = customer["full_name"]

            customer["full_name"] = " ".join(
                original_name.split()
            ).title()

            if customer["full_name"] != original_name:
                names_cleaned += 1

            if customer["email"]:
                customer["email"] = (
                    customer["email"].strip().lower() or None
                )
            else:
                customer["email"] = None

            if customer["email"] is None:
                missing_emails += 1

            customer["city"] = " ".join(
                customer["city"].split()
            ).title()

            customer["address"] = " ".join(
                customer["address"].split()
            )

            if not customer["full_name"]:
                raise DataValidationError(
                    f"Empty name for customer {customer_id}"
                )

            # Deduplicate only when email is available
            if customer["email"] is not None:

                duplicate_key = (
                    customer["full_name"].casefold(),
                    customer["email"]
                )

                if duplicate_key in seen_customers:

                    canonical_id = seen_customers[
                        duplicate_key
                    ]

                    self.customer_id_map[
                        customer_id
                    ] = canonical_id

                    duplicates_removed += 1

                    continue

                seen_customers[duplicate_key] = customer_id

            self.customer_id_map[customer_id] = customer_id

            records.append(customer)

        self.metrics["duplicates_removed"] = duplicates_removed
        self.metrics["missing_emails"] = missing_emails
        self.metrics["names_cleaned"] = names_cleaned

        self.logger.info(
            "Duplicate customers removed: %d",
            duplicates_removed
        )

        self.logger.info(
            "Missing emails detected: %d",
            missing_emails
        )

        self.logger.info(
            "Customer names normalized: %d",
            names_cleaned
        )

        return records

    def load(self, data):

        tracked_columns = (
            "full_name",
            "email",
            "city",
            "address",
            "loyalty_tier",
            "signup_date"
        )

        select_query = """
            SELECT
                customer_key,
                customer_id,
                full_name,
                email,
                city,
                address,
                loyalty_tier,
                signup_date,
                effective_date
            FROM dim_customer
            WHERE is_current = 1
            FOR UPDATE
        """

        insert_query = """
            INSERT INTO dim_customer (
                customer_id,
                full_name,
                email,
                city,
                address,
                loyalty_tier,
                signup_date,
                effective_date,
                expiry_date,
                is_current
            )
            VALUES (
                %s, %s, %s, %s, %s,
                %s, %s, %s, NULL, 1
            )
        """

        expire_query = """
            UPDATE dim_customer
            SET
                expiry_date = %s,
                is_current = 0
            WHERE customer_key = %s
              AND is_current = 1
        """

        inserted = 0
        updated = 0
        unchanged = 0

        # DATETIME precision in the warehouse is seconds
        current_time = datetime.now().replace(microsecond=0)

        with self.db.transaction("dw") as connection:

            cursor = connection.cursor(dictionary=True)

            try:
                cursor.execute(select_query)

                current_customers = {}

                for row in cursor.fetchall():

                    customer_id = row["customer_id"]

                    if customer_id in current_customers:
                        raise DataValidationError(
                            f"Multiple current versions for "
                            f"customer {customer_id}"
                        )

                    current_customers[customer_id] = row

                for customer in data:

                    customer_id = customer["customer_id"]

                    existing = current_customers.get(
                        customer_id
                    )

                    values = (
                        customer_id,
                        customer["full_name"],
                        customer["email"],
                        customer["city"],
                        customer["address"],
                        customer["loyalty_tier"],
                        customer["signup_date"]
                    )

                    # Case 1: New customer
                    if existing is None:

                        # Initial version must cover historical sales
                        effective_date = datetime(1900, 1, 1)

                        cursor.execute(
                            insert_query,
                            values + (effective_date,)
                        )

                        inserted += 1

                    # Case 2: Existing customer
                    else:

                        has_changed = any(
                            customer[column] != existing[column]
                            for column in tracked_columns
                        )

                        if has_changed:

                            if current_time <= existing["effective_date"]:
                                raise DataValidationError(
                                    f"Invalid version timestamp for "
                                    f"customer {customer_id}"
                                )

                            # Expire previous version
                            cursor.execute(
                                expire_query,
                                (
                                    current_time,
                                    existing["customer_key"]
                                )
                            )

                            # Insert new current version
                            cursor.execute(
                                insert_query,
                                values + (current_time,)
                            )

                            updated += 1

                        # Case 3: No changes
                        else:
                            unchanged += 1

            finally:
                cursor.close()

        self.metrics["new_customers"] = inserted
        self.metrics["scd2_updates"] = updated
        self.metrics["unchanged_customers"] = unchanged

        self.logger.info(
            "New customers inserted: %d",
            inserted
        )

        self.logger.info(
            "SCD Type 2 updates: %d",
            updated
        )

        self.logger.info(
            "Unchanged customers: %d",
            unchanged
        )

        return inserted + updated
class ProductETL(BaseETL):

    def extract(self):

        query = """
            SELECT
                p.product_id,
                p.product_name,
                p.sku,
                p.unit_price,
                c.category_id,
                c.category_name,
                c.description AS category_description
            FROM products p
            JOIN categories c
                ON p.category_id = c.category_id
            ORDER BY p.product_id
        """

        return self.db.fetch_all(query)

    def transform(self, data):

        records = []
        names_cleaned = 0

        for row in data:

            product = row.copy()

            original_name = product["product_name"]

            product["product_name"] = " ".join(
                original_name.split()
            ).title()

            if product["product_name"] != original_name:
                names_cleaned += 1

            product["category_name"] = " ".join(
                product["category_name"].split()
            ).title()

            if not product["product_name"]:
                raise DataValidationError(
                    f"Empty product name for product "
                    f"{product['product_id']}"
                )

            if product["unit_price"] is None or product["unit_price"] <= 0:
                raise DataValidationError(
                    f"Invalid price for product "
                    f"{product['product_id']}"
                )

            records.append((
                product["product_id"],
                product["product_name"],
                product["sku"],
                product["unit_price"],
                product["category_id"],
                product["category_name"],
                product["category_description"]
            ))

        self.metrics["names_cleaned"] = names_cleaned

        self.logger.info(
            "Product names normalized: %d",
            names_cleaned
        )

        return records

    def load(self, data):

        query = """
            INSERT INTO dim_product (
                product_id,
                product_name,
                sku,
                unit_price,
                category_id,
                category_name,
                category_description
            )
            VALUES (
                %s, %s, %s, %s, %s, %s, %s
            ) AS incoming
            ON DUPLICATE KEY UPDATE
                product_name = incoming.product_name,
                sku = incoming.sku,
                unit_price = incoming.unit_price,
                category_id = incoming.category_id,
                category_name = incoming.category_name,
                category_description = incoming.category_description
        """

        self.db.execute_many(query, data)

        return len(data)

class StoreETL(BaseETL):

    def extract(self):

        query = """
            SELECT
                store_id,
                store_name,
                city,
                region,
                manager_name,
                store_type
            FROM stores
            ORDER BY store_id
        """

        return self.db.fetch_all(query)

    def transform(self, data):

        records = []

        valid_regions = {
            "North", "South", "East", "West"
        }

        valid_store_types = {
            "Flagship", "Express", "Online"
        }

        for row in data:

            store = row.copy()

            for column in (
                "store_name",
                "city",
                "manager_name",
                "region",
                "store_type"
            ):

                store[column] = " ".join(
                    store[column].split()
                ).title()

            if store["region"] not in valid_regions:

                raise DataValidationError(
                    f"Invalid region for store "
                    f"{store['store_id']}"
                )

            if store["store_type"] not in valid_store_types:

                raise DataValidationError(
                    f"Invalid store type for store "
                    f"{store['store_id']}"
                )

            records.append((
                store["store_id"],
                store["store_name"],
                store["city"],
                store["region"],
                store["manager_name"],
                store["store_type"]
            ))

        return records

    def load(self, data):

        query = """
            INSERT INTO dim_store (
                store_id,
                store_name,
                city,
                region,
                manager_name,
                store_type
            )
            VALUES (
                %s, %s, %s, %s, %s, %s
            ) AS incoming
            ON DUPLICATE KEY UPDATE
                store_name = incoming.store_name,
                city = incoming.city,
                region = incoming.region,
                manager_name = incoming.manager_name,
                store_type = incoming.store_type
        """

        self.db.execute_many(query, data)

        return len(data)