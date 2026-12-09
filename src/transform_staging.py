
import json
import os
import snowflake.connector

from datetime import date, datetime
from dotenv import load_dotenv

load_dotenv()


# 1. Snowflake connection
def get_connection():

    return snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        password=os.getenv("SNOWFLAKE_PASSWORD"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
        database="SKYPOINTS_DB",
        schema="RAW",
        role=os.getenv("SNOWFLAKE_ROLE"),
        enable_server_session_keep_alive_auto_detection=True
    )


# 2. Date conversion
def parse_date(value, country):

    if value is None or str(value).strip().upper() in ("", "NULL"):
        return None

    value = str(value).strip()

    try:

        if country == "IND":
            return datetime.strptime(
                value, "%m/%d/%Y"
            ).date()

        elif country == "USA":

            if len(value) == 7:
                formatted = f"{value[0]}/{value[1:3]}/{value[3:]}"
            elif len(value) == 8:
                formatted = f"{value[:2]}/{value[2:4]}/{value[4:]}"
            else:
                return None

            return datetime.strptime(
                formatted, "%m/%d/%Y"
            ).date()

        elif country == "AUS":
            return datetime.strptime(
                value, "%Y-%m-%d"
            ).date()

    except ValueError:
        return None

    return None


# 3. Calculate age
def calculate_age(dob):

    if dob is None:
        return None

    today = date.today()

    age = today.year - dob.year

    if (today.month, today.day) < (dob.month, dob.day):
        age -= 1

    return age


# 4. Calculate stale member
def calculate_stale_member(flight_date):

    if flight_date is None:
        return None

    days_since_flight = (date.today() - flight_date).days

    return days_since_flight > 90


# 5. Country-wise mapping
def normalize_record(country, raw):

    if country == "IND":

        member_id = raw.get("ID")
        name = raw.get("Name")
        dob = raw.get("DOB")
        enrollment = raw.get("EnrollmentDate")
        flight = raw.get("Flight Date")
        tier = raw.get("TierCode")
        member_type = raw.get("Individual or Corporate")

    elif country == "USA":

        member_id = raw.get("ID")
        name = raw.get("Name")
        dob = None
        enrollment = raw.get("EnrollmentDate")
        flight = raw.get("FlightDate")
        tier = raw.get("TierCode")
        member_type = None

    elif country == "AUS":

        member_id = raw.get("Unique ID")
        name = raw.get("Member Name")
        dob = raw.get("Date of Birth")
        enrollment = raw.get("Date of Enrollment")
        flight = raw.get("Date of Flight")
        tier = raw.get("Tier Type")
        member_type = None

    else:
        raise ValueError(f"Unsupported country: {country}")

    dob_date = parse_date(dob, country)
    enrollment_date = parse_date(enrollment, country)
    flight_date = parse_date(flight, country)

    return {
        "SOURCE_MEMBER_ID": member_id,
        "MEMBER_NAME": name,
        "DOB": dob_date,
        "ENROLLMENT_DATE": enrollment_date,
        "FLIGHT_DATE": flight_date,
        "TIER_CODE": tier,
        "MEMBER_TYPE": member_type,
        "AGENT_NAME": raw.get("Agent_Name"),
        "STATE": raw.get("State"),
        "POST_CODE": raw.get("Post Code"),
        "IS_ACTIVE": raw.get("Is_Active"),
        "AGE": calculate_age(dob_date),
        "STALE_MEMBER": calculate_stale_member(flight_date)
    }


# 6. Read RAW data
def read_raw_data(conn):

    query = """
        SELECT
            RAW_ID,
            SOURCE_COUNTRY,
            SOURCE_FILE,
            RAW_RECORD,
            INGESTED_AT,
            BATCH_ID
        FROM SKYPOINTS_DB.RAW.RAW_MEMBER_LANDING
        ORDER BY RAW_ID
    """

    cursor = conn.cursor()

    try:
        cursor.execute(query)
        return cursor.fetchall()

    finally:
        cursor.close()


# 7. Load STAGING data
def load_staging_data(conn, records):

    insert_sql = """
        INSERT INTO SKYPOINTS_DB.STAGING.STG_MEMBERS
        (
            SOURCE_COUNTRY,
            SOURCE_MEMBER_ID,
            MEMBER_NAME,
            ENROLLMENT_DATE,
            FLIGHT_DATE,
            TIER_CODE,
            AGENT_NAME,
            STATE,
            POST_CODE,
            DOB,
            IS_ACTIVE,
            MEMBER_TYPE,
            AGE,
            STALE_MEMBER,
            SOURCE_FILE,
            INGESTED_AT,
            BATCH_ID
        )
        VALUES (
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s,
            %s, %s
        )
    """

    values = []

    for record in records:

        values.append((
            record["SOURCE_COUNTRY"],
            record["SOURCE_MEMBER_ID"],
            record["MEMBER_NAME"],
            record["ENROLLMENT_DATE"],
            record["FLIGHT_DATE"],
            record["TIER_CODE"],
            record["AGENT_NAME"],
            record["STATE"],
            record["POST_CODE"],
            record["DOB"],
            record["IS_ACTIVE"],
            record["MEMBER_TYPE"],
            record["AGE"],
            record["STALE_MEMBER"],
            record["SOURCE_FILE"],
            record["INGESTED_AT"],
            record["BATCH_ID"]
        ))

    cursor = conn.cursor()

    try:

        cursor.executemany(insert_sql, values)
        conn.commit()

        print(
            f"{len(values)} records loaded into STAGING!"
        )

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()


# 8. Main execution
def main():

    conn = get_connection()

    try:

        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT COUNT(*)
                FROM SKYPOINTS_DB.STAGING.STG_MEMBERS
            """)

            existing_count = cursor.fetchone()[0]

        finally:
            cursor.close()

        if existing_count > 0:

            print(
                f"STAGING already contains {existing_count} records. "
                "Load skipped to prevent duplicates."
            )

            return

        rows = read_raw_data(conn)

        print(f"Total RAW records fetched: {len(rows)}")

        normalized_records = []

        for row in rows:

            raw_id = row[0]
            country = row[1]
            source_file = row[2]
            raw = row[3]
            ingested_at = row[4]
            batch_id = row[5]

            if isinstance(raw, str):
                raw = json.loads(raw)

            normalized = normalize_record(country, raw)

            normalized.update({
                "SOURCE_COUNTRY": country,
                "SOURCE_FILE": source_file,
                "INGESTED_AT": ingested_at,
                "BATCH_ID": batch_id
            })

            normalized_records.append(normalized)

        print("Country-wise mapping completed!")
        print("Age and Stale Member calculation completed!")

        load_staging_data(conn, normalized_records)

        print("STAGING transformation completed successfully!")

    finally:
        conn.close()


if __name__ == "__main__":
    main()

import json
import os
import snowflake.connector

from datetime import date, datetime
from dotenv import load_dotenv

load_dotenv()


# 1. Snowflake connection
def get_connection():

    return snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        password=os.getenv("SNOWFLAKE_PASSWORD"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
        database="SKYPOINTS_DB",
        schema="RAW",
        role=os.getenv("SNOWFLAKE_ROLE"),
        enable_server_session_keep_alive_auto_detection=True
    )


# 2. Date conversion
def parse_date(value, country):

    if value is None or str(value).strip().upper() in ("", "NULL"):
        return None

    value = str(value).strip()

    try:

        if country == "IND":
            return datetime.strptime(
                value, "%m/%d/%Y"
            ).date()

        elif country == "USA":

            if len(value) == 7:
                formatted = f"{value[0]}/{value[1:3]}/{value[3:]}"
            elif len(value) == 8:
                formatted = f"{value[:2]}/{value[2:4]}/{value[4:]}"
            else:
                return None

            return datetime.strptime(
                formatted, "%m/%d/%Y"
            ).date()

        elif country == "AUS":
            return datetime.strptime(
                value, "%Y-%m-%d"
            ).date()

    except ValueError:
        return None

    return None


# 3. Calculate age
def calculate_age(dob):

    if dob is None:
        return None

    today = date.today()

    age = today.year - dob.year

    if (today.month, today.day) < (dob.month, dob.day):
        age -= 1

    return age


# 4. Calculate stale member
def calculate_stale_member(flight_date):

    if flight_date is None:
        return None

    days_since_flight = (date.today() - flight_date).days

    return days_since_flight > 90


# 5. Country-wise mapping
def normalize_record(country, raw):

    if country == "IND":

        member_id = raw.get("ID")
        name = raw.get("Name")
        dob = raw.get("DOB")
        enrollment = raw.get("EnrollmentDate")
        flight = raw.get("Flight Date")
        tier = raw.get("TierCode")
        member_type = raw.get("Individual or Corporate")

    elif country == "USA":

        member_id = raw.get("ID")
        name = raw.get("Name")
        dob = None
        enrollment = raw.get("EnrollmentDate")
        flight = raw.get("FlightDate")
        tier = raw.get("TierCode")
        member_type = None

    elif country == "AUS":

        member_id = raw.get("Unique ID")
        name = raw.get("Member Name")
        dob = raw.get("Date of Birth")
        enrollment = raw.get("Date of Enrollment")
        flight = raw.get("Date of Flight")
        tier = raw.get("Tier Type")
        member_type = None

    else:
        raise ValueError(f"Unsupported country: {country}")

    dob_date = parse_date(dob, country)
    enrollment_date = parse_date(enrollment, country)
    flight_date = parse_date(flight, country)

    return {
        "SOURCE_MEMBER_ID": member_id,
        "MEMBER_NAME": name,
        "DOB": dob_date,
        "ENROLLMENT_DATE": enrollment_date,
        "FLIGHT_DATE": flight_date,
        "TIER_CODE": tier,
        "MEMBER_TYPE": member_type,
        "AGENT_NAME": raw.get("Agent_Name"),
        "STATE": raw.get("State"),
        "POST_CODE": raw.get("Post Code"),
        "IS_ACTIVE": raw.get("Is_Active"),
        "AGE": calculate_age(dob_date),
        "STALE_MEMBER": calculate_stale_member(flight_date)
    }


# 6. Read RAW data
def read_raw_data(conn):

    query = """
        SELECT
            RAW_ID,
            SOURCE_COUNTRY,
            SOURCE_FILE,
            RAW_RECORD,
            INGESTED_AT,
            BATCH_ID
        FROM SKYPOINTS_DB.RAW.RAW_MEMBER_LANDING
        ORDER BY RAW_ID
    """

    cursor = conn.cursor()

    try:
        cursor.execute(query)
        return cursor.fetchall()

    finally:
        cursor.close()


# 7. Load STAGING data
def load_staging_data(conn, records):

    insert_sql = """
        INSERT INTO SKYPOINTS_DB.STAGING.STG_MEMBERS
        (
            SOURCE_COUNTRY,
            SOURCE_MEMBER_ID,
            MEMBER_NAME,
            ENROLLMENT_DATE,
            FLIGHT_DATE,
            TIER_CODE,
            AGENT_NAME,
            STATE,
            POST_CODE,
            DOB,
            IS_ACTIVE,
            MEMBER_TYPE,
            AGE,
            STALE_MEMBER,
            SOURCE_FILE,
            INGESTED_AT,
            BATCH_ID
        )
        VALUES (
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s,
            %s, %s
        )
    """

    values = []

    for record in records:

        values.append((
            record["SOURCE_COUNTRY"],
            record["SOURCE_MEMBER_ID"],
            record["MEMBER_NAME"],
            record["ENROLLMENT_DATE"],
            record["FLIGHT_DATE"],
            record["TIER_CODE"],
            record["AGENT_NAME"],
            record["STATE"],
            record["POST_CODE"],
            record["DOB"],
            record["IS_ACTIVE"],
            record["MEMBER_TYPE"],
            record["AGE"],
            record["STALE_MEMBER"],
            record["SOURCE_FILE"],
            record["INGESTED_AT"],
            record["BATCH_ID"]
        ))

    cursor = conn.cursor()

    try:

        cursor.executemany(insert_sql, values)
        conn.commit()

        print(
            f"{len(values)} records loaded into STAGING!"
        )

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()


# 8. Main execution
def main():

    conn = get_connection()

    try:

        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT COUNT(*)
                FROM SKYPOINTS_DB.STAGING.STG_MEMBERS
            """)

            existing_count = cursor.fetchone()[0]

        finally:
            cursor.close()

        if existing_count > 0:

            print(
                f"STAGING already contains {existing_count} records. "
                "Load skipped to prevent duplicates."
            )

            return

        rows = read_raw_data(conn)

        print(f"Total RAW records fetched: {len(rows)}")

        normalized_records = []

        for row in rows:

            raw_id = row[0]
            country = row[1]
            source_file = row[2]
            raw = row[3]
            ingested_at = row[4]
            batch_id = row[5]

            if isinstance(raw, str):
                raw = json.loads(raw)

            normalized = normalize_record(country, raw)

            normalized.update({
                "SOURCE_COUNTRY": country,
                "SOURCE_FILE": source_file,
                "INGESTED_AT": ingested_at,
                "BATCH_ID": batch_id
            })

            normalized_records.append(normalized)

        print("Country-wise mapping completed!")
        print("Age and Stale Member calculation completed!")

        load_staging_data(conn, normalized_records)

        print("STAGING transformation completed successfully!")

    finally:
        conn.close()


if __name__ == "__main__":
    main()

import json
import os
import snowflake.connector

from datetime import date, datetime
from dotenv import load_dotenv

load_dotenv()


# 1. Snowflake connection
def get_connection():

    return snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        password=os.getenv("SNOWFLAKE_PASSWORD"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
        database="SKYPOINTS_DB",
        schema="RAW",
        role=os.getenv("SNOWFLAKE_ROLE"),
        enable_server_session_keep_alive_auto_detection=True
    )


# 2. Date conversion
def parse_date(value, country):

    if value is None or str(value).strip().upper() in ("", "NULL"):
        return None

    value = str(value).strip()

    try:

        if country == "IND":
            return datetime.strptime(
                value, "%m/%d/%Y"
            ).date()

        elif country == "USA":

            if len(value) == 7:
                formatted = f"{value[0]}/{value[1:3]}/{value[3:]}"
            elif len(value) == 8:
                formatted = f"{value[:2]}/{value[2:4]}/{value[4:]}"
            else:
                return None

            return datetime.strptime(
                formatted, "%m/%d/%Y"
            ).date()

        elif country == "AUS":
            return datetime.strptime(
                value, "%Y-%m-%d"
            ).date()

    except ValueError:
        return None

    return None


# 3. Calculate age
def calculate_age(dob):

    if dob is None:
        return None

    today = date.today()

    age = today.year - dob.year

    if (today.month, today.day) < (dob.month, dob.day):
        age -= 1

    return age


# 4. Calculate stale member
def calculate_stale_member(flight_date):

    if flight_date is None:
        return None

    days_since_flight = (date.today() - flight_date).days

    return days_since_flight > 90


# 5. Country-wise mapping
def normalize_record(country, raw):

    if country == "IND":

        member_id = raw.get("ID")
        name = raw.get("Name")
        dob = raw.get("DOB")
        enrollment = raw.get("EnrollmentDate")
        flight = raw.get("Flight Date")
        tier = raw.get("TierCode")
        member_type = raw.get("Individual or Corporate")

    elif country == "USA":

        member_id = raw.get("ID")
        name = raw.get("Name")
        dob = None
        enrollment = raw.get("EnrollmentDate")
        flight = raw.get("FlightDate")
        tier = raw.get("TierCode")
        member_type = None

    elif country == "AUS":

        member_id = raw.get("Unique ID")
        name = raw.get("Member Name")
        dob = raw.get("Date of Birth")
        enrollment = raw.get("Date of Enrollment")
        flight = raw.get("Date of Flight")
        tier = raw.get("Tier Type")
        member_type = None

    else:
        raise ValueError(f"Unsupported country: {country}")

    dob_date = parse_date(dob, country)
    enrollment_date = parse_date(enrollment, country)
    flight_date = parse_date(flight, country)

    return {
        "SOURCE_MEMBER_ID": member_id,
        "MEMBER_NAME": name,
        "DOB": dob_date,
        "ENROLLMENT_DATE": enrollment_date,
        "FLIGHT_DATE": flight_date,
        "TIER_CODE": tier,
        "MEMBER_TYPE": member_type,
        "AGENT_NAME": raw.get("Agent_Name"),
        "STATE": raw.get("State"),
        "POST_CODE": raw.get("Post Code"),
        "IS_ACTIVE": raw.get("Is_Active"),
        "AGE": calculate_age(dob_date),
        "STALE_MEMBER": calculate_stale_member(flight_date)
    }


# 6. Read RAW data
def read_raw_data(conn):

    query = """
        SELECT
            RAW_ID,
            SOURCE_COUNTRY,
            SOURCE_FILE,
            RAW_RECORD,
            INGESTED_AT,
            BATCH_ID
        FROM SKYPOINTS_DB.RAW.RAW_MEMBER_LANDING
        ORDER BY RAW_ID
    """

    cursor = conn.cursor()

    try:
        cursor.execute(query)
        return cursor.fetchall()

    finally:
        cursor.close()


# 7. Load STAGING data
def load_staging_data(conn, records):

    insert_sql = """
        INSERT INTO SKYPOINTS_DB.STAGING.STG_MEMBERS
        (
            SOURCE_COUNTRY,
            SOURCE_MEMBER_ID,
            MEMBER_NAME,
            ENROLLMENT_DATE,
            FLIGHT_DATE,
            TIER_CODE,
            AGENT_NAME,
            STATE,
            POST_CODE,
            DOB,
            IS_ACTIVE,
            MEMBER_TYPE,
            AGE,
            STALE_MEMBER,
            SOURCE_FILE,
            INGESTED_AT,
            BATCH_ID
        )
        VALUES (
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s,
            %s, %s
        )
    """

    values = []

    for record in records:

        values.append((
            record["SOURCE_COUNTRY"],
            record["SOURCE_MEMBER_ID"],
            record["MEMBER_NAME"],
            record["ENROLLMENT_DATE"],
            record["FLIGHT_DATE"],
            record["TIER_CODE"],
            record["AGENT_NAME"],
            record["STATE"],
            record["POST_CODE"],
            record["DOB"],
            record["IS_ACTIVE"],
            record["MEMBER_TYPE"],
            record["AGE"],
            record["STALE_MEMBER"],
            record["SOURCE_FILE"],
            record["INGESTED_AT"],
            record["BATCH_ID"]
        ))

    cursor = conn.cursor()

    try:

        cursor.executemany(insert_sql, values)
        conn.commit()

        print(
            f"{len(values)} records loaded into STAGING!"
        )

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()


# 8. Main execution
def main():

    conn = get_connection()

    try:

        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT COUNT(*)
                FROM SKYPOINTS_DB.STAGING.STG_MEMBERS
            """)

            existing_count = cursor.fetchone()[0]

        finally:
            cursor.close()

        if existing_count > 0:

            print(
                f"STAGING already contains {existing_count} records. "
                "Load skipped to prevent duplicates."
            )

            return

        rows = read_raw_data(conn)

        print(f"Total RAW records fetched: {len(rows)}")

        normalized_records = []

        for row in rows:

            raw_id = row[0]
            country = row[1]
            source_file = row[2]
            raw = row[3]
            ingested_at = row[4]
            batch_id = row[5]

            if isinstance(raw, str):
                raw = json.loads(raw)

            normalized = normalize_record(country, raw)

            normalized.update({
                "SOURCE_COUNTRY": country,
                "SOURCE_FILE": source_file,
                "INGESTED_AT": ingested_at,
                "BATCH_ID": batch_id
            })

            normalized_records.append(normalized)

        print("Country-wise mapping completed!")
        print("Age and Stale Member calculation completed!")

        load_staging_data(conn, normalized_records)

        print("STAGING transformation completed successfully!")

    finally:
        conn.close()


if __name__ == "__main__":
    main()
