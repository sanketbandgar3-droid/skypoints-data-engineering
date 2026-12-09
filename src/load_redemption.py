
import os
import csv
import snowflake.connector

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CSV_FILE = os.path.join(
    BASE_DIR,
    "Data",
    "redemption_flattened.csv"
)

REQUIRED_COLUMNS = [
    "MEMBER_ID",
    "FEED_DATE",
    "TXN_ID",
    "TXN_DATE",
    "PARTNER",
    "MILES_REDEEMED",
    "STATUS"
]


def get_connection():

    required_env = [
        "SNOWFLAKE_ACCOUNT",
        "SNOWFLAKE_USER",
        "SNOWFLAKE_PASSWORD",
        "SNOWFLAKE_WAREHOUSE",
        "SNOWFLAKE_ROLE"
    ]

    for variable in required_env:
        if not os.getenv(variable):
            raise ValueError(
                f"Missing environment variable: {variable}"
            )

    return snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        password=os.getenv("SNOWFLAKE_PASSWORD"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
        database="SKYPOINTS_DB",
        schema="REDEMPTION",
        role=os.getenv("SNOWFLAKE_ROLE"),
        enable_server_session_keep_alive_auto_detection=True,
        login_timeout=30,
        network_timeout=60
    )


def load_redemptions(conn):

    if not os.path.exists(CSV_FILE):
        raise FileNotFoundError(
            f"Redemption CSV not found: {CSV_FILE}"
        )

    insert_sql = """
        INSERT INTO SKYPOINTS_DB.REDEMPTION.REDEMPTION_TRANSACTIONS
        (
            MEMBER_ID,
            FEED_DATE,
            TXN_ID,
            TXN_DATE,
            PARTNER,
            MILES_REDEEMED,
            STATUS
        )
        SELECT
            %s,
            TO_DATE(%s, 'YYYYMMDD'),
            %s,
            TO_DATE(%s, 'YYYYMMDD'),
            %s,
            %s,
            %s
        WHERE NOT EXISTS (
            SELECT 1
            FROM SKYPOINTS_DB.REDEMPTION.REDEMPTION_TRANSACTIONS
            WHERE TXN_ID = %s
        )
    """

    cursor = conn.cursor()

    try:

        with open(CSV_FILE, "r", encoding="utf-8") as file:

            reader = csv.DictReader(file)

            if not reader.fieldnames:
                raise ValueError("CSV file is empty.")

            missing_columns = [
                col for col in REQUIRED_COLUMNS
                if col not in reader.fieldnames
            ]

            if missing_columns:
                raise ValueError(
                    f"Missing CSV columns: {missing_columns}"
                )

            count = 0

            for row_number, row in enumerate(reader, start=2):

                for column in REQUIRED_COLUMNS:
                    if not row.get(column):
                        raise ValueError(
                            f"Missing value in {column}, "
                            f"CSV row {row_number}"
                        )

                miles = int(row["MILES_REDEEMED"])

                if miles < 0:
                    raise ValueError(
                        f"Negative miles in CSV row {row_number}"
                    )

                values = (
                    row["MEMBER_ID"],
                    row["FEED_DATE"],
                    row["TXN_ID"],
                    row["TXN_DATE"],
                    row["PARTNER"],
                    miles,
                    row["STATUS"],
                    row["TXN_ID"]
                )

                cursor.execute(insert_sql, values)

                count += max(cursor.rowcount, 0)

        conn.commit()

        print(
            f"{count} new redemption records loaded successfully!"
        )

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()


def main():

    conn = get_connection()

    try:
        load_redemptions(conn)

    finally:
        conn.close()


if __name__ == "__main__":
    main()
