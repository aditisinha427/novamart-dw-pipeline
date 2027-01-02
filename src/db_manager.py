import os
import logging

from dotenv import load_dotenv
from mysql.connector import Error
from mysql.connector.pooling import MySQLConnectionPool
from contextlib import contextmanager

from src.exceptions import DatabaseConnectionError


load_dotenv()

logger = logging.getLogger(__name__)


class DatabaseManager:

    def __init__(self, pool_size=5):

        self._config = {
            "host": os.getenv("DB_HOST", "localhost"),
            "port": int(os.getenv("DB_PORT", "3306")),
            "user": os.getenv("DB_USER"),
            "password": os.getenv("DB_PASSWORD")
        }

        self._oltp_db = os.getenv("OLTP_DB")
        self._dw_db = os.getenv("DW_DB")

        self._pool_size = pool_size

        self._oltp_pool = None
        self._dw_pool = None

        self._initialize_pools()
    
    def _initialize_pools(self):

        try:
            self._oltp_pool = MySQLConnectionPool(
                pool_name="oltp_pool",
                pool_size=self._pool_size,
                database=self._oltp_db,
                **self._config
            )

            self._dw_pool = MySQLConnectionPool(
                pool_name="dw_pool",
                pool_size=self._pool_size,
                database=self._dw_db,
                **self._config
            )

            logger.info(
                "Database connection pools initialized successfully"
            )

        except Error as e:
            logger.error(
                "Failed to initialize database connection pools"
            )

            raise DatabaseConnectionError(
                "Unable to initialize database connection pools"
            ) from e

    @contextmanager
    def get_connection(self, database="oltp"):

        if database == "oltp":
            pool = self._oltp_pool

        elif database == "dw":
            pool = self._dw_pool

        else:
            raise ValueError(
                f"Invalid database selection: {database}"
            )

        try:
            connection = pool.get_connection()

        except Error as e:
            raise DatabaseConnectionError(
                f"Failed to acquire {database} connection"
            ) from e

        try:
            yield connection

        finally:
            connection.close()

    @contextmanager
    def transaction(self, database="dw"):

        with self.get_connection(database) as connection:

            try:
                connection.start_transaction()

                yield connection

                connection.commit()

            except Exception:
                connection.rollback()

                logger.exception(
                    "Transaction rolled back in %s",
                    database
                )

                raise

    def fetch_all(self, query, params=None, database="oltp"):

        with self.get_connection(database) as connection:

            cursor = connection.cursor(dictionary=True)

            try:
                cursor.execute(query, params)
                return cursor.fetchall()

            finally:
                cursor.close()

    def execute_many(self, query, data, database="dw"):

        if not data:
            return 0

        with self.transaction(database) as connection:

            cursor = connection.cursor()

            try:
                cursor.executemany(query, data)
                return cursor.rowcount

            finally:
                cursor.close()