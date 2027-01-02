class ETLError(Exception):
    """Base exception for ETL pipeline errors."""
    pass


class DatabaseConnectionError(ETLError):
    """Raised when a database connection cannot be established."""
    pass


class ExtractionError(ETLError):
    """Raised when source data extraction fails."""
    pass


class TransformationError(ETLError):
    """Raised when data transformation fails."""
    pass


class LoadError(ETLError):
    """Raised when loading data into the warehouse fails."""
    pass


class DataValidationError(TransformationError):
    """Raised when data fails validation checks."""
    pass