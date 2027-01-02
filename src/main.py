import logging
import time
import sys

from pathlib import Path
from datetime import datetime

from src.db_manager import DatabaseManager
from src.dimension_etl import (
    DateETL,
    CustomerETL,
    ProductETL,
    StoreETL
)
from src.fact_etl import SalesETL
from src.exceptions import ETLError


def setup_logging():

    project_root = Path(__file__).resolve().parent.parent

    log_dir = project_root / "logs"

    log_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    log_file = log_dir / f"etl_{timestamp}.log"

    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s | %(levelname)s | "
            "%(name)s | %(message)s"
        ),
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.FileHandler(
                log_file,
                encoding="utf-8"
            ),
            logging.StreamHandler()
        ]
    )

    return logging.getLogger(__name__)


def main():

    logger = setup_logging()

    start_time = time.perf_counter()

    pipeline_metrics = {}

    logger.info("=" * 65)
    logger.info("NOVAMART DATA WAREHOUSE ETL PIPELINE")
    logger.info("=" * 65)

    try:

        # Initialize database connection pools

        db = DatabaseManager()

        # Initialize dimension ETL objects

        date_etl = DateETL(db)
        customer_etl = CustomerETL(db)
        product_etl = ProductETL(db)
        store_etl = StoreETL(db)

        # Execute dimension ETLs

        dimension_etls = [
            date_etl,
            customer_etl,
            product_etl,
            store_etl
        ]

        for etl in dimension_etls:

            etl_name = etl.__class__.__name__

            logger.info("-" * 65)
            logger.info("Executing %s", etl_name)

            pipeline_metrics[etl_name] = etl.run()

        # Execute fact ETL after all dimensions

        logger.info("-" * 65)
        logger.info("Executing SalesETL")

        sales_etl = SalesETL(
            db,
            customer_etl.customer_id_map
        )

        pipeline_metrics["SalesETL"] = sales_etl.run()

        # Generate pipeline execution summary

        logger.info("=" * 65)
        logger.info("PIPELINE EXECUTION SUMMARY")
        logger.info("=" * 65)

        for etl_name, metrics in pipeline_metrics.items():

            logger.info(
                "%s | Extracted: %d | Transformed: %d | "
                "Loaded: %d | Duration: %.4f seconds",
                etl_name,
                metrics["extracted"],
                metrics["transformed"],
                metrics["loaded"],
                metrics["duration_seconds"]
            )

        total_duration = time.perf_counter() - start_time

        logger.info("-" * 65)

        logger.info(
            "Total execution time: %.4f seconds",
            total_duration
        )

        logger.info("Pipeline status: SUCCESS")

        return 0

    except ETLError:

        logger.exception(
            "Pipeline failed due to an ETL error"
        )

        logger.error("Pipeline status: FAILED")

        return 1

    except Exception:

        logger.exception(
            "Pipeline failed due to an unexpected error"
        )

        logger.error("Pipeline status: FAILED")

        return 1

    finally:

        logger.info(
            "Total elapsed time: %.4f seconds",
            time.perf_counter() - start_time
        )

        logger.info("=" * 65)


if __name__ == "__main__":

    sys.exit(main())