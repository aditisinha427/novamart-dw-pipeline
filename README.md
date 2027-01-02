
# NovaMart Retail Sales Data Warehouse

An end-to-end retail data warehousing and ETL solution built using MySQL, Python, object-oriented programming, and dimensional modeling.

The project simulates the transactional operations of a retail organization, transforms raw transactional data into a dimensional data warehouse, and enables business intelligence through analytical SQL queries.

## 1. Project Objectives

- Design a normalized OLTP database using Third Normal Form (3NF).
- Generate reproducible synthetic retail data using Faker.
- Design a dimensional data warehouse using a star schema.
- Implement a modular, object-oriented ETL pipeline.
- Handle data quality issues through cleansing and deduplication.
- Implement Slowly Changing Dimensions (SCD Type 1 and Type 2).
- Ensure referential integrity and idempotent loading.
- Perform business analytics using advanced SQL.
- Follow a structured Git branching workflow.

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.14.5 | ETL pipeline and data generation |
| MySQL 8.0+ | Transactional database and data warehouse |
| MySQL Workbench | Database modeling and SQL execution |
| Faker | Synthetic data generation |
| MySQL Connector/Python | Database connectivity and connection pooling |
| python-dotenv | Environment variable management |
| Git and GitHub | Version control and collaboration |
| VS Code | Development environment |

## 3. System Architecture

```mermaid
flowchart TD
    A[Synthetic Data Generator] --> B[(NovaMart OLTP)]
    B --> C[Extraction Layer]
    C --> D[Transformation Layer]
    D --> E[Loading Layer]
    E --> F[(NovaMart Data Warehouse)]
    F --> G[Business Analytics]
    C --> H[Execution Logs]
    D --> H
    E --> H
```

The architecture separates transactional operations from analytical workloads.

The OLTP database stores normalized retail transactions, while the data warehouse stores transformed and denormalized data optimized for analytical queries.

## 4. Repository Structure

```text
novamart-dw-pipeline/
│
├── docs/
│   ├── novamart_oltp.mwb
│   ├── novamart_dw.mwb
│   ├── oltp_eer_diagram.png
│   ├── dw_star_schema.png
│   └── sample_etl_execution.log
│
├── scripts/
│   └── generate_data.py
│
├── sql/
│   ├── 01_oltp_schema.sql
│   ├── 02_oltp_validation.sql
│   ├── 02_dw_schema.sql
│   ├── 03_analytics_queries.sql
│   └── 04_dw_validation.sql
│
├── src/
│   ├── __init__.py
│   ├── base_etl.py
│   ├── db_manager.py
│   ├── dimension_etl.py
│   ├── exceptions.py
│   ├── fact_etl.py
│   └── main.py
│
├── .env.example
├── .gitignore
├── requirements.txt
├── LICENSE
└── README.md
```

Runtime logs are generated automatically inside the `logs/` directory and excluded from version control.

## 5. Phase 1: OLTP Database Design

Database name: `novamart_oltp`

The transactional database is designed using Third Normal Form (3NF) to minimize redundancy and maintain data integrity.

### 5.1 Entity Relationship Diagram

![OLTP EER Diagram](docs/oltp_eer_diagram.png)

The editable MySQL Workbench model is available at:

[OLTP Workbench Model](docs/novamart_oltp.mwb)

### 5.2 Database Entities

| Table | Description |
|---|---|
| customers | Customer information and loyalty details |
| categories | Product category information |
| products | Product catalog and pricing |
| stores | Store locations, regions and store types |
| orders | Order-level transaction information |
| order_items | Individual products purchased within orders |

### 5.3 Relationships

- One category can contain multiple products.
- One customer can place multiple orders.
- One store can process multiple orders.
- One order can contain multiple order items.
- One product can appear in multiple order items.

Primary keys, foreign keys, unique constraints and appropriate validation constraints are used to maintain database integrity.

### 5.4 Synthetic Data Generation

Synthetic retail data is generated using Faker and Python's random module.

A fixed random seed of 42 is used to support reproducibility.

| Entity | Generated Records |
|---|---:|
| Categories | 8 |
| Products | 80 |
| Stores | 12 |
| Customers | 258 |
| Orders | 1,000 |
| Order Items | 2,455 |
| **Total** | **3,813** |

The dataset includes four geographical regions:

- North
- South
- East
- West

Stores are classified into Flagship, Express and Online store types.

The transaction period covers January 2025 through June 2026.

### 5.5 Intentional Data Quality Issues

To simulate real-world data quality challenges, the source dataset contains deliberately introduced anomalies.

| Data Quality Issue | Observed Count |
|---|---:|
| Missing customer emails | 20 |
| Duplicate customer records | 8 |
| Customer names requiring normalization | 34 |
| Product names requiring normalization | 8 |
| Negative discount amounts | 49 |

Customer name normalization counts include records affected by the generated duplicate customers.

The source database permits selected anomalies so that they can be handled during ETL transformation.

## 6. Phase 2: Dimensional Data Warehouse

Database name: `novamart_dw`

The analytical database follows a star schema architecture consisting of one central fact table and four dimension tables.

### 6.1 Star Schema Diagram

![Data Warehouse Star Schema](docs/dw_star_schema.png)

The editable MySQL Workbench model is available at:

[Data Warehouse Workbench Model](docs/novamart_dw.mwb)

### 6.2 Dimension Tables

| Dimension | Description | Strategy |
|---|---|---|
| dim_date | Calendar and date attributes | Generated calendar |
| dim_customer | Customer attributes and historical versions | SCD Type 2 |
| dim_product | Product and category attributes | SCD Type 1 |
| dim_store | Store and geographical attributes | SCD Type 1 |

Dimension tables use surrogate keys, while retaining source identifiers for business entity identification.

The date dimension uses an integer date key in YYYYMMDD format.

### 6.3 Fact Table

Fact table: `fact_sales`

**Grain:** One record per individual source order item.

The fact table contains foreign keys referencing all four dimensions.

| Column | Purpose |
|---|---|
| sales_key | Surrogate primary key |
| order_item_id | Unique source order item identifier |
| order_id | Degenerate dimension for order identification |
| date_key | Date dimension reference |
| customer_key | Customer dimension reference |
| product_key | Product dimension reference |
| store_key | Store dimension reference |
| quantity | Number of units purchased |
| unit_price | Transaction-level unit price |
| discount_amount | Corrected discount amount |
| revenue | Calculated net sales revenue |

Revenue is calculated as:

```text
Revenue = (Quantity × Unit Price) - Discount Amount
```

The unique constraint on `order_item_id` prevents duplicate fact records during repeated pipeline execution.

### 6.4 Slowly Changing Dimensions

#### SCD Type 1

Implemented for product and store dimensions.

When an existing source attribute changes, the corresponding dimension record is updated without maintaining historical versions.

#### SCD Type 2

Implemented for the customer dimension.

Customer history is maintained using:

- effective_date
- expiry_date
- is_current

When a tracked customer attribute changes:

1. The existing current record is expired.
2. Its is_current flag is set to 0.
3. A new dimension record is inserted with a new surrogate key.
4. The new record is marked as current.

Historical fact records retain their original customer surrogate keys.

## 7. Phase 3: Object-Oriented ETL Pipeline

The ETL pipeline follows a modular object-oriented architecture.

### 7.1 Class Architecture

```mermaid
classDiagram
    class BaseETL {
        +extract()
        +transform(data)
        +load(data)
        +run()
    }

    class DatabaseManager {
        +get_connection()
        +transaction()
        +fetch_all()
        +execute()
        +execute_many()
    }

    class DateETL
    class CustomerETL
    class ProductETL
    class StoreETL
    class SalesETL

    BaseETL <|-- DateETL
    BaseETL <|-- CustomerETL
    BaseETL <|-- ProductETL
    BaseETL <|-- StoreETL
    BaseETL <|-- SalesETL

    BaseETL --> DatabaseManager : uses
    CustomerETL ..> SalesETL : customer ID mapping
```

### 7.2 ETL Components

| Component | Responsibility |
|---|---|
| BaseETL | Abstract interface and reusable ETL execution workflow |
| DatabaseManager | Connection pooling, transactions and database operations |
| DateETL | Continuous calendar dimension generation |
| CustomerETL | Customer cleansing, deduplication and SCD Type 2 |
| ProductETL | Product-category denormalization and SCD Type 1 |
| StoreETL | Store attribute validation and SCD Type 1 |
| SalesETL | Surrogate key resolution and fact loading |
| main.py | Pipeline orchestration and execution logging |
| exceptions.py | Custom exception hierarchy |

### 7.3 Object-Oriented Programming Principles

**Abstraction**

BaseETL defines abstract extract, transform and load methods that concrete ETL classes must implement.

**Inheritance**

All dimension and fact ETL classes inherit reusable functionality from BaseETL.

**Polymorphism**

Each ETL class implements its own transformation and loading logic while exposing a common execution interface.

**Encapsulation**

Database connections, configuration and transaction management are centralized within DatabaseManager.

**Dependency Injection**

A shared DatabaseManager instance is passed to all ETL classes, allowing connection pools to be reused.

### 7.4 Pipeline Execution Order

```mermaid
flowchart TD
    A[Initialize Logging] --> B[Initialize DatabaseManager]
    B --> C[DateETL]
    C --> D[CustomerETL]
    D --> E[ProductETL]
    E --> F[StoreETL]
    F --> G[SalesETL]
    D -. Customer ID Mapping .-> G
    G --> H[Execution Summary]
```

Dimension tables are populated before the fact table to ensure that all required surrogate keys are available.

### 7.5 Data Transformation Rules

#### Date Dimension

- Generate a continuous calendar covering the source transaction period.
- Derive day, month, quarter and year attributes.
- Identify weekdays and weekends.
- Generate integer date keys in YYYYMMDD format.

#### Customer Dimension

- Remove leading, trailing and excessive internal whitespace.
- Normalize customer name capitalization.
- Normalize email addresses.
- Preserve missing emails as NULL.
- Identify duplicate customers using normalized name and email.
- Retain the lowest source customer ID as the canonical identifier.
- Maintain a mapping from duplicate IDs to canonical IDs.
- Track customer attribute changes using SCD Type 2.

#### Product Dimension

- Normalize product and category names.
- Join product and category source tables.
- Validate product prices.
- Denormalize category attributes into the product dimension.
- Apply SCD Type 1 updates.

#### Store Dimension

- Normalize store attributes.
- Validate geographical regions.
- Validate store types.
- Apply SCD Type 1 updates.

#### Sales Fact

- Resolve dimension surrogate keys.
- Map duplicate customer references to canonical customers.
- Resolve the appropriate historical customer version.
- Replace negative discount amounts with zero.
- Validate quantities, prices and discount amounts.
- Calculate net sales revenue using Decimal arithmetic.
- Prevent duplicate fact insertion.

### 7.6 Database Connection Management

DatabaseManager provides:

- Separate connection pools for OLTP and warehouse databases.
- Reusable database connections.
- Context-managed connections and cursors.
- Transaction management.
- Automatic rollback on transaction failure.
- Batch insertion using executemany().

Database credentials are loaded from environment variables rather than hardcoded into the source code.

### 7.7 Exception Handling

The pipeline implements a custom exception hierarchy.

```text
ETLError
├── DatabaseConnectionError
├── ExtractionError
├── TransformationError
│   └── DataValidationError
└── LoadError
```

The pipeline follows a fail-fast execution strategy. If an ETL stage fails, subsequent stages are not executed.

Transactions are managed at the loading-stage level.

### 7.8 Idempotency

The pipeline supports repeated execution without creating duplicate warehouse records.

- Date records are protected by unique date keys.
- Product and store records are inserted or updated using source identifiers.
- Unchanged customers do not generate additional SCD Type 2 versions.
- Fact records are protected by unique source order item identifiers.

## 8. Phase 4: Business Analytics

The analytical queries are available in:

[03_analytics_queries.sql](sql/03_analytics_queries.sql)

### 8.1 Month-over-Month Revenue Growth

Calculates monthly revenue, previous-month revenue, absolute revenue change and percentage growth.

SQL concepts:

- Common Table Expressions
- LAG()
- GROUP BY
- NULLIF()

### 8.2 Top Three Products per Category per Region

Identifies the highest-revenue products within each geographical region and product category.

SQL concepts:

- Common Table Expressions
- DENSE_RANK()
- PARTITION BY
- Aggregation

Tied products receive the same rank.

### 8.3 Customer Lifetime Spending and Segmentation

Aggregates customer spending across historical dimension versions using the canonical customer identifier.

Customers are classified into spending-based segments.

| Segment | Lifetime Spending |
|---|---|
| Platinum | $50,000 and above |
| Gold | $25,000 to below $50,000 |
| Silver | $10,000 to below $25,000 |
| Bronze | Below $10,000 |

These analytical segments are independent of the source loyalty tiers.

### 8.4 Weekend vs Weekday Performance

Compares purchasing behavior using:

- Total orders
- Total units sold
- Total revenue
- Average order value
- Average daily revenue

Distinct order identifiers are counted to avoid overcounting orders containing multiple products.

## 9. Installation and Setup

### 9.1 Prerequisites

- Python 3.14.5, as used in the development environment
- MySQL Server 8.0.19 or later
- MySQL Workbench
- Git

### 9.2 Clone the Repository

Clone this repository using its GitHub URL and navigate to the project directory.

```bash
git clone <repository-url>
cd novamart-dw-pipeline
```

Replace `<repository-url>` with the actual repository URL.

### 9.3 Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the environment on Windows CMD:

```cmd
.venv\Scripts\activate
```

For Linux or macOS:

```bash
source .venv/bin/activate
```

### 9.4 Install Dependencies

```bash
pip install -r requirements.txt
```

Verify dependency compatibility:

```bash
pip check
```

### 9.5 Configure Environment Variables

Create a `.env` file using `.env.example` as a template.

Windows CMD:

```cmd
copy .env.example .env
```

Linux or macOS:

```bash
cp .env.example .env
```

Configure the database credentials:

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=your_username
DB_PASSWORD=your_password
OLTP_DB=novamart_oltp
DW_DB=novamart_dw
```

Replace the placeholder credentials with valid MySQL credentials.

The configured MySQL user must have the required permissions to create, read and modify the project databases.

Never commit the `.env` file to version control.

## 10. Execution Instructions

### Step 1: Create the OLTP Database

Open MySQL Workbench and execute:

```text
sql/01_oltp_schema.sql
```

### Step 2: Generate Synthetic Data

From the project root, execute:

```bash
python scripts/generate_data.py
```

Run the data generator against a newly initialized, empty OLTP database.

### Step 3: Validate Source Data

Execute:

```text
sql/02_oltp_validation.sql
```

### Step 4: Create the Data Warehouse

Execute:

```text
sql/02_dw_schema.sql
```

### Step 5: Execute the ETL Pipeline

From the project root, execute:

```bash
python -m src.main
```

The pipeline automatically executes all dimension ETLs followed by the sales fact ETL.

### Step 6: Validate the Data Warehouse

Execute:

```text
sql/04_dw_validation.sql
```

### Step 7: Execute Analytical Queries

Execute:

```text
sql/03_analytics_queries.sql
```

## 11. Data Validation

The project includes source and warehouse validation scripts.

Warehouse validation covers:

- Table record counts.
- Source-to-target fact count reconciliation.
- Source-to-target revenue reconciliation.
- Invalid quantities, prices and discounts.
- Incorrect revenue calculations.
- Duplicate fact records.
- Orphaned foreign keys.
- Customer SCD Type 2 version consistency.
- Overlapping historical customer versions.
- Historical customer surrogate key validity.
- Duplicate current customers.
- Calendar completeness.

### Expected Warehouse Record Counts

| Table | Expected Records |
|---|---:|
| dim_date | 546 |
| dim_customer | 250 current versions |
| dim_product | 80 |
| dim_store | 12 |
| fact_sales | 2,455 |

The total number of physical customer dimension records may increase when historical versions are created through SCD Type 2.

## 12. Sample ETL Execution Results

A representative successful pipeline rerun was recorded on January 2, 2027.

| ETL Class | Extracted | Transformed | Loaded | Duration (seconds) |
|---|---:|---:|---:|---:|
| DateETL | 1 | 546 | 546 | 0.0281 |
| CustomerETL | 258 | 250 | 0 | 0.0126 |
| ProductETL | 80 | 80 | 80 | 0.0152 |
| StoreETL | 12 | 12 | 12 | 0.0090 |
| SalesETL | 2,455 | 2,455 | 2,455 | 0.1741 |

**Pipeline status:** SUCCESS

**Total execution time:** 0.4639 seconds

DateETL extracts one aggregate record containing the source date range.

CustomerETL reports newly inserted customer versions as loaded records. The remaining ETL classes report successfully processed loading records, including existing records handled through idempotent operations.

The sample execution represents a rerun against an already populated warehouse, which explains why no new customer versions were inserted.

### Data Quality Transformation Results

| Metric | Result |
|---|---:|
| Duplicate customers removed | 8 |
| Missing emails identified | 20 |
| Customer names normalized | 34 |
| Product names normalized | 8 |
| Negative discounts corrected | 49 |
| Duplicate customer references resolved | 62 |

### Business Metrics

| Metric | Result |
|---|---:|
| Total orders | 1,000 |
| Total sales line items | 2,455 |
| Unique current customers | 250 |
| Total calculated revenue | $6,949,881.37 |
| Average order value | $6,949.88 |

The complete execution log is available here:

[Sample ETL Execution Log](docs/sample_etl_execution.log)

Execution times may vary depending on hardware, database configuration and system workload.

## 13. Logging and Monitoring

The pipeline generates timestamped execution logs in the following format:

```text
logs/etl_YYYYMMDD_HHMMSS.log
```

Each execution records:

- Pipeline initialization.
- Extraction, transformation and loading stages.
- Record counts.
- Data quality corrections.
- Individual ETL execution durations.
- Exception details.
- Total pipeline execution time.
- Final execution status.

Logs are written to both the console and a file.

The pipeline returns exit code 0 on success and exit code 1 on failure.

## 14. Git Branching Strategy

The project follows a feature-based Git workflow.

```text
main
└── develop
    ├── feature/project-setup
    ├── feature/er-modeling
    ├── feature/dw-modeling
    ├── feature/etl-pipeline
    ├── feature/analytics-queries
    └── feature/documentation
```

- main: Stable submission-ready version.
- develop: Integration branch.
- feature branches: Individual implementation phases.

Feature branches are integrated into develop through pull requests before final integration into main.

Sensitive credentials, virtual environments, runtime logs, Python caches and MySQL Workbench backup files are excluded from version control.

## 15. Assumptions and Limitations

- The project uses synthetic retail data rather than production data.
- The ETL pipeline uses batch processing rather than real-time streaming.
- The initial customer SCD Type 2 effective date uses a historical baseline because source attribute-change history is unavailable.
- Subsequent customer changes are tracked from the time they are observed by the ETL pipeline.
- Customer deduplication relies on normalized names and non-null email addresses.
- Completed sales transactions are treated as immutable. Existing fact records are not updated when source transactions are modified.
- Product and store dimensions retain only their latest attribute values.
- Transactions provide atomicity at the individual ETL loading-stage level rather than across the entire pipeline.
- Customer segmentation thresholds are illustrative business rules selected for the synthetic dataset.
- Lifetime spending represents observed historical spending, not predicted customer lifetime value.
- The pipeline is designed for a single execution process rather than concurrent ETL runs.

## 16. Future Enhancements

- Incremental extraction using watermarks.
- Change Data Capture (CDC).
- Automated ETL scheduling.
- Automated unit and integration testing.
- Dedicated data quality audit tables.
- Dashboard integration using Power BI.
- Support for larger datasets and distributed processing.
- Automated CI/CD workflows.

## 17. Conclusion

The NovaMart Retail Sales Data Warehouse demonstrates a complete data engineering workflow, from normalized transactional database design to dimensional modeling, data transformation and business analytics.

The project applies object-oriented programming, database management, data quality handling, historical dimension tracking, analytical SQL and version control practices within a unified data warehousing solution.

## Author

**Aditi Sinha**

