
import os
import snowflake.connector
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def create_snowflake_connection():
    try:
        conn = snowflake.connector.connect(
            account=os.getenv("SNOWFLAKE_ACCOUNT"),
            user=os.getenv("SNOWFLAKE_USER"),
            password=os.getenv("SNOWFLAKE_PASSWORD"),
            warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
            database=os.getenv("SNOWFLAKE_DATABASE"),
            schema=os.getenv("SNOWFLAKE_SCHEMA"),
            role=os.getenv("SNOWFLAKE_ROLE")
        )

        print("Snowflake connection successful!")

        cursor = conn.cursor()
        cursor.execute("SELECT CURRENT_DATABASE(), CURRENT_SCHEMA(), CURRENT_ROLE()")

        result = cursor.fetchone()
        print("Connection Details:", result)

        cursor.close()
        return conn

    except Exception as e:
        print("Snowflake connection failed:", e)
        return None


if __name__ == "__main__":
    connection = create_snowflake_connection()

    if connection:
        connection.close()
        print("Connection closed successfully.")
