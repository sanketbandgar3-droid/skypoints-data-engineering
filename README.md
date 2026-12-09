# SkyPoints Data Engineering Assessment

## Project Overview

This project implements an end-to-end data engineering pipeline for the SkyPoints airline loyalty program using Python, Snowflake, SQL, and Pandas.

The pipeline ingests member profile data from multiple countries, transforms and validates records, loads country-specific target tables, and processes semi-structured mileage redemption JSON transactions.

## Architecture

```text
CSV Files / JSON Feed
        |
        v
   RAW Landing Layer
        |
        v
   STAGING Layer
        |
        |-- Age Calculation
        |-- Stale Member Calculation
        |-- Data Standardization
        |
        v
   Data Quality Validation
        |
        v
   Latest Record Identification
        |
        v
   TARGET Layer
        |
        |-- MEMBER_IND
        |-- MEMBER_USA
        |-- MEMBER_AUS
        |
        v
   Redemption Transactions
        |
        v
   Member Profile Join
```

## Technology Stack

- Python
- Snowflake
- SQL
- Pandas
- Pytest
- Git and GitHub

## Project Structure

```text
skypoints-data-engineering/
|
|-- Data/
|   |-- IND(in).csv
|   |-- USA(in).csv
|   |-- AUS(Sheet1).csv
|   |-- redemption_feed.json
|   |-- redemption_flattened.csv
|
|-- src/
|   |-- ingestion.py
|   |-- load_raw.py
|   |-- transform_staging.py
|   |-- parse_redemption.py
|   |-- load_redemption.py
|
|-- sql/
|   |-- 01_create_tables.sql
|   |-- 02_latest_record_wins.sql
|   |-- 03_data_quality_checks.sql
|
|-- tests/
|   |-- test_parse_redemption.py
|
|-- .gitignore
|-- README.md
```

## Pipeline Steps

1. Ingest country-wise CSV files into the Snowflake RAW landing table.
2. Transform and standardize records into the STAGING table.
3. Calculate Age using Date of Birth.
4. Calculate the Stale Member flag when days since Flight Date exceed 90 days.
5. Perform data quality validations.
6. Identify the latest member record using a source-provided update timestamp.
7. Load the latest eligible member records into country-specific target tables.
8. Parse JSON redemption transactions into a flattened, queryable structure.
9. Load redemption transactions into Snowflake.
10. Support joining redemption transactions back to member profile data using the member identifier.

## Snowflake SQL Scripts

The `sql/` directory contains:

- `01_create_tables.sql` – DDL for RAW, STAGING, TARGET, and REDEMPTION tables.
- `02_latest_record_wins.sql` – Source timestamp validation and latest-record identification logic.
- `03_data_quality_checks.sql` – Data quality validation queries.

## Data Quality Checks

- Mandatory field validation.
- Duplicate member ID identification within each country.
- Missing and invalid date checks.
- Tier code validation.
- Duplicate redemption transaction validation.
- NULL and negative miles validation.
- Missing source update timestamp validation.

## Latest Record Wins – Sample Data Limitation

The supplied sample CSV files do not contain an explicit source update timestamp or country-movement effective date.

The ingestion timestamps of the loaded sample records are also identical. Therefore, ingestion timestamp alone cannot reliably determine which country record is the latest.

To avoid selecting an arbitrary record, the current SQL logic identifies records with a non-NULL `SOURCE_UPDATED_AT` timestamp and excludes records without it from latest-record selection.

For a production implementation:

- The source system should provide a reliable `SOURCE_UPDATED_AT` or effective timestamp.
- The timestamp should be populated during ingestion and transformation.
- The latest record should be selected using `ROW_NUMBER()` partitioned by the globally unique member identifier and ordered by the source update timestamp.
- Older country-specific target records should be removed or updated when a member moves to another country.
- The member identifier must be globally unique across countries, or a reliable enterprise member key must be provided.

## Redemption JSON Processing

The redemption JSON feed is flattened into individual transaction records containing:

- Member ID
- Feed Date
- Transaction ID
- Transaction Date
- Partner
- Miles Redeemed
- Transaction Status

The flattened transactions are loaded into the Snowflake redemption table.

A LEFT JOIN can be used to associate transactions with member profile data while retaining transactions even when a matching profile is unavailable.

## Unit Testing

The redemption JSON parser is covered by unit tests using Pytest.

The tests validate:

- Successful JSON flattening.
- Member and transaction identifiers.
- Miles redeemed values.
- Invalid feed dates.
- Missing transaction fields.
- Negative miles rejection.
- Duplicate transaction ID rejection.

**Test result:** 8 tests passed.

## Execution

Install dependencies:

```bash
pip install pandas snowflake-connector-python python-dotenv pytest
```

Run scripts in the following order for a fresh setup:

```bash
python src/load_raw.py
python src/transform_staging.py
python src/parse_redemption.py
python src/load_redemption.py
```

Run unit tests:

```bash
pytest -v
```

Configure Snowflake credentials in a local `.env` file.

Never commit `.env` files or credentials to GitHub.

**Note:** Do not rerun ingestion scripts against an already populated database without implementing or verifying batch-level idempotency. Doing so may create duplicate records.

## GitHub Repository

https://github.com/sanketbandgar3-droid/skypoints-data-engineering