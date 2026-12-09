
import os
import json
import uuid
import pandas as pd
import snowflake.connector

from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "Data"

FILES = {
    "IND": "IND(in).csv",
    "USA": "USA(in).csv",
    "AUS": "AUS(Sheet1).csv"
}


def get_connection():

    return snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        password=os.getenv("SNOWFLAKE_PASSWORD"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
        database=os.getenv("SNOWFLAKE_DATABASE", "SKYPOINTS_DB"),
        schema="RAW",
        role=os.getenv("SNOWFLAKE_ROLE"),
        enable_server_session_keep_alive_auto_detection=True
    )


def load_csv_to_raw(conn, country, filename, batch_id):

    file_path = DATA_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(
            f"Source file not found: {file_path}"
        )

    df = pd.read_csv(
        file_path,
        dtype=str,
        keep_default_na=False
    )

    insert_sql = """
        INSERT INTO SKYPOINTS_DB.RAW.RAW_MEMBER_LANDING
        (
            SOURCE_COUNTRY,
            SOURCE_FILE,
            SOURCE_ROW_NUM,
            RAW_RECORD,
            BATCH_ID
        )
        SELECT
            %s,
            %s,
            %s,
            PARSE_JSON(%s),
            %s
    """

    records = []

    for row_num, row in enumerate(
        df.to_dict(orient="records"), start=2
    ):

        clean_record = {}

        for key, value in row.items():

            if value is None or str(value).strip().upper() in ("", "NULL"):
                value = None

            clean_record[key] = value

        records.append((
            country,
            filename,
            row_num,
            json.dumps(clean_record, default=str),
            batch_id
        ))

    cursor = conn.cursor()

    try:

        for record in records:
            cursor.execute(insert_sql, record)

        print(
            f"{country}: {len(records)} records loaded "
            f"(Batch: {batch_id})"
        )

    finally:
        cursor.close()


def main():

    conn = get_connection()
    batch_id = str(uuid.uuid4())

    try:

        for country, filename in FILES.items():

            load_csv_to_raw(
                conn,
                country,
                filename,
                batch_id
            )

        conn.commit()

        print("All CSV files loaded successfully!")

    except Exception as error:

        conn.rollback()

        print("RAW ingestion failed:", error)
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    main()
