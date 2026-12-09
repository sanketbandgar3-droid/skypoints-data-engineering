
import os
import snowflake.connector
from dotenv import load_dotenv

load_dotenv()


def create_snowflake_connection():

    required_variables = [
        "SNOWFLAKE_ACCOUNT",
        "SNOWFLAKE_USER",
        "SNOWFLAKE_PASSWORD",
        "SNOWFLAKE_WAREHOUSE",
        "SNOWFLAKE_ROLE"
    ]

    missing_variables = [
        variable for variable in required_variables
        if not os.getenv(variable)
    ]

    if missing_variables:
        raise ValueError(
            f"Missing environment variables: {missing_variables}"
        )

    conn = None

    try:
        conn = snowflake.connector.connect(
            account=os.getenv("SNOWFLAKE_ACCOUNT"),
            user=os.getenv("SNOWFLAKE_USER"),
            password=os.getenv("SNOWFLAKE_PASSWORD"),
            warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
            database=os.getenv("SNOWFLAKE_DATABASE", "SKYPOINTS_DB"),
            schema=os.getenv("SNOWFLAKE_SCHEMA", "RAW"),
            role=os.getenv("SNOWFLAKE_ROLE"),
            enable_server_session_keep_alive_auto_detection=True,
            login_timeout=30,
            network_timeout=60
        )

        print("Snowflake connection successful!")

        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    CURRENT_DATABASE(),
                    CURRENT_SCHEMA(),
                    CURRENT_ROLE()
            """)

            result = cursor.fetchone()
            print("Connection Details:", result)

        return conn

    except Exception as e:

        if conn:
            conn.close()

        print("Snowflake connection failed:", e)
        raise


if __name__ == "__main__":

    connection = create_snowflake_connection()

    try:
        print("Connection test completed successfully!")
    finally:
        connection.close()
        print("Connection closed successfully.")
