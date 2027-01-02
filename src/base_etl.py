import logging
import time

from abc import ABC, abstractmethod

from src.exceptions import (
    ExtractionError,
    TransformationError,
    LoadError
)


class BaseETL(ABC):

    def __init__(self, db):

        self.db = db

        self.logger = logging.getLogger(
            self.__class__.__name__
        )

        self.metrics = {
            "extracted": 0,
            "transformed": 0,
            "loaded": 0,
            "duration_seconds": 0
        }

    @abstractmethod
    def extract(self):
        pass

    @abstractmethod
    def transform(self, data):
        pass

    @abstractmethod
    def load(self, data):
        pass

    def run(self):

        start_time = time.perf_counter()

        self.metrics = {
            "extracted": 0,
            "transformed": 0,
            "loaded": 0,
            "duration_seconds": 0
        }

        self.logger.info("ETL started")

        try:
            # Extract
            try:
                self.logger.info("Extraction started")

                raw_data = self.extract()

                self.metrics["extracted"] = len(raw_data)

                self.logger.info(
                    "Extracted %d records",
                    self.metrics["extracted"]
                )

            except Exception as e:
                raise ExtractionError(
                    "Extraction failed"
                ) from e

            # Transform
            try:
                self.logger.info("Transformation started")

                transformed_data = self.transform(raw_data)

                self.metrics["transformed"] = len(
                    transformed_data
                )

                self.logger.info(
                    "Transformed %d records",
                    self.metrics["transformed"]
                )

            except TransformationError:
                raise

            except Exception as e:
                raise TransformationError(
                    "Transformation failed"
                ) from e

            # Load
            try:
                self.logger.info("Loading started")

                self.metrics["loaded"] = self.load(
                    transformed_data
                )

                self.logger.info(
                    "Loaded %d records",
                    self.metrics["loaded"]
                )

            except Exception as e:
                raise LoadError(
                    "Loading failed"
                ) from e

            self.logger.info("ETL completed successfully")

        except Exception:
            self.logger.exception("ETL execution failed")
            raise

        finally:
            self.metrics["duration_seconds"] = round(
                time.perf_counter() - start_time, 4
            )

            self.logger.info(
                "Execution metrics: %s",
                self.metrics
            )

        return self.metrics.copy()