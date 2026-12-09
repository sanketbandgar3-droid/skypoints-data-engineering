
# SkyPoints Data Engineering Assessment

## Project Overview
This project implements an end-to-end data engineering pipeline for the SkyPoints airline loyalty program using Python, Snowflake, SQL, and Pandas.

The pipeline ingests member profile data from multiple countries, transforms and validates the records, applies the Latest Record Wins logic, and processes semi-structured mileage redemption JSON transactions.

## Architecture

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
 Data Quality Validation

## Technology Stack
- Python
- Snowflake
- SQL
- Pandas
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
|-- .gitignore
|-- README.md
```

## Pipeline Steps

1. Ingest country-wise CSV files into Snowflake RAW landing table.
2. Transform and standardize data into the STAGING table.
3. Calculate Age using Date of Birth.
4. Calculate Stale Member flag based on flight activity exceeding 90 days.
5. Apply Latest Record Wins logic using ingestion timestamp and RAW record ID.
6. Load the latest member records into country-specific target tables.
7. Parse JSON redemption transactions into a flattened CSV.
8. Load redemption transactions into Snowflake.
9. Perform data quality validations.

## Data Quality Checks

- Mandatory field validation
- Duplicate member ID identification
- Invalid date validation
- Tier code validation
- Duplicate redemption transaction validation
- NULL and negative miles validation

## Execution

Install dependencies:

```bash
pip install pandas snowflake-connector-python python-dotenv
```

Run scripts:

```bash
python src/load_raw.py
python src/transform_staging.py
python src/parse_redemption.py
python src/load_redemption.py
```

Configure Snowflake credentials in a local `.env` file.

Never commit `.env` or credentials to GitHub.

## Important Design Note

The sample data does not provide an explicit country-movement timestamp. The Latest Record Wins demonstration therefore uses RAW ingestion timestamp and RAW record ID as a deterministic ordering mechanism.

For production implementation, a source-system effective timestamp or last-updated timestamp should be used.

## GitHub Repository

https://github.com/sanketbandgar3-droid/skypoints-data-engineering
