
import os
import csv
import snowflake.connector
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_FILE = os.path.join(BASE_DIR, "Data", "redemption_flattened.csv")


def get_connection():
    return snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        password=os.getenv("SNOWFLAKE_PASSWORD"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
        database="SKYPOINTS_DB",
        schema="REDEMPTION",
        role=os.getenv("SNOWFLAKE_ROLE"),
        enable_server_session_keep_alive_auto_detection=True
    )


def load_redemptions(conn):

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

            count = 0

            for row in reader:
                values = (
                    row["MEMBER_ID"],
                    row["FEED_DATE"],
                    row["TXN_ID"],
                    row["TXN_DATE"],
                    row["PARTNER"],
                    int(row["MILES_REDEEMED"]),
                    row["STATUS"],
                    row["TXN_ID"]
                )

                cursor.execute(insert_sql, values)
                count += cursor.rowcount

        conn.commit()
        print(f"{count} new redemption records loaded successfully!")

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
