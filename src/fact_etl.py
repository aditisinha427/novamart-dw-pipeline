from decimal import Decimal

from src.base_etl import BaseETL
from src.exceptions import DataValidationError


class SalesETL(BaseETL):

    def __init__(self, db, customer_id_map):

        super().__init__(db)

        self.customer_id_map = customer_id_map

    def extract(self):

        query = """
            SELECT
                oi.order_item_id,
                o.order_id,
                o.customer_id,
                o.store_id,
                o.order_date,
                oi.product_id,
                oi.quantity,
                oi.unit_price,
                oi.discount_amount
            FROM order_items oi
            JOIN orders o
                ON oi.order_id = o.order_id
            ORDER BY oi.order_item_id
        """

        return self.db.fetch_all(query)

    def transform(self, data):

        # Load dimension lookup tables

        product_rows = self.db.fetch_all(
            """
            SELECT product_id, product_key
            FROM dim_product
            """,
            database="dw"
        )

        store_rows = self.db.fetch_all(
            """
            SELECT store_id, store_key
            FROM dim_store
            """,
            database="dw"
        )

        customer_rows = self.db.fetch_all(
            """
            SELECT
                customer_id,
                customer_key,
                effective_date,
                expiry_date
            FROM dim_customer
            ORDER BY customer_id, effective_date
            """,
            database="dw"
        )

        date_rows = self.db.fetch_all(
            """
            SELECT date_key
            FROM dim_date
            """,
            database="dw"
        )

        # Build lookup dictionaries

        product_lookup = {
            row["product_id"]: row["product_key"]
            for row in product_rows
        }

        store_lookup = {
            row["store_id"]: row["store_key"]
            for row in store_rows
        }

        date_lookup = {
            row["date_key"]
            for row in date_rows
        }

        # Group customer versions by natural key

        customer_lookup = {}

        for row in customer_rows:

            customer_lookup.setdefault(
                row["customer_id"], []
            ).append(row)

        records = []

        negative_discounts_corrected = 0
        duplicate_customer_references = 0

        total_revenue = Decimal("0.00")

        for row in data:

            order_item_id = row["order_item_id"]
            order_date = row["order_date"]

            # Resolve duplicate customer IDs

            source_customer_id = row["customer_id"]

            canonical_customer_id = self.customer_id_map.get(
                source_customer_id
            )

            if canonical_customer_id is None:

                raise DataValidationError(
                    f"Missing customer mapping for "
                    f"order item {order_item_id}"
                )

            if source_customer_id != canonical_customer_id:
                duplicate_customer_references += 1

            # Resolve historical customer surrogate key

            customer_versions = customer_lookup.get(
                canonical_customer_id, []
            )

            matching_versions = [
                version
                for version in customer_versions
                if version["effective_date"] <= order_date
                and (
                    version["expiry_date"] is None
                    or order_date < version["expiry_date"]
                )
            ]

            if len(matching_versions) != 1:

                raise DataValidationError(
                    f"Expected one customer version for "
                    f"order item {order_item_id}, "
                    f"found {len(matching_versions)}"
                )

            customer_key = matching_versions[0]["customer_key"]

            # Resolve product and store surrogate keys

            product_key = product_lookup.get(
                row["product_id"]
            )

            store_key = store_lookup.get(
                row["store_id"]
            )

            if product_key is None:

                raise DataValidationError(
                    f"Missing product key for "
                    f"order item {order_item_id}"
                )

            if store_key is None:

                raise DataValidationError(
                    f"Missing store key for "
                    f"order item {order_item_id}"
                )

            # Generate and validate date key

            date_key = int(
                order_date.strftime("%Y%m%d")
            )

            if date_key not in date_lookup:

                raise DataValidationError(
                    f"Missing date key for "
                    f"order item {order_item_id}"
                )

            # Validate transaction measures

            quantity = row["quantity"]

            unit_price = Decimal(
                str(row["unit_price"])
            )

            discount = Decimal(
                str(row["discount_amount"])
            )

            if quantity <= 0:

                raise DataValidationError(
                    f"Invalid quantity for "
                    f"order item {order_item_id}"
                )

            if unit_price <= 0:

                raise DataValidationError(
                    f"Invalid unit price for "
                    f"order item {order_item_id}"
                )

            # Correct negative discounts

            if discount < 0:

                discount = Decimal("0.00")

                negative_discounts_corrected += 1

            # Calculate revenue

            gross_amount = quantity * unit_price

            if discount > gross_amount:

                raise DataValidationError(
                    f"Discount exceeds gross amount for "
                    f"order item {order_item_id}"
                )

            revenue = (
                gross_amount - discount
            ).quantize(Decimal("0.01"))

            total_revenue += revenue

            records.append((
                order_item_id,
                row["order_id"],
                date_key,
                customer_key,
                product_key,
                store_key,
                quantity,
                unit_price,
                discount,
                revenue
            ))

        self.metrics["negative_discounts_corrected"] = (
            negative_discounts_corrected
        )

        self.metrics["duplicate_customer_references"] = (
            duplicate_customer_references
        )

        self.metrics["total_revenue"] = str(total_revenue)

        self.logger.info(
            "Negative discounts corrected: %d",
            negative_discounts_corrected
        )

        self.logger.info(
            "Duplicate customer references resolved: %d",
            duplicate_customer_references
        )

        self.logger.info(
            "Total revenue calculated: %s",
            total_revenue
        )

        return records

    def load(self, data):

        query = """
            INSERT INTO fact_sales (
                order_item_id,
                order_id,
                date_key,
                customer_key,
                product_key,
                store_key,
                quantity,
                unit_price,
                discount_amount,
                revenue
            )
            VALUES (
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s
            )
            ON DUPLICATE KEY UPDATE
                sales_key = sales_key
        """

        self.db.execute_many(query, data)

        return len(data)