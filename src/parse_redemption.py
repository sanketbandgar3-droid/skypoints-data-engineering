
import json
import pandas as pd

from pathlib import Path
from datetime import datetime


BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = BASE_DIR / "Data" / "redemption_feed.json"
OUTPUT_FILE = BASE_DIR / "Data" / "redemption_flattened.csv"


def validate_date(value, field_name):

    try:
        datetime.strptime(value, "%Y%m%d")
        return value

    except (ValueError, TypeError):
        raise ValueError(
            f"Invalid {field_name}: {value}. Expected YYYYMMDD."
        )


def read_json_file():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Redemption JSON file not found: {INPUT_FILE}"
        )

    try:
        with open(INPUT_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

    except json.JSONDecodeError as error:
        raise ValueError(f"Invalid JSON format: {error}")

    required_fields = [
        "member_id",
        "feed_date",
        "redemptions"
    ]

    for field in required_fields:
        if field not in data or data[field] is None:
            raise ValueError(f"Missing required field: {field}")

    if not isinstance(data["redemptions"], list):
        raise ValueError("Redemptions must be a JSON array.")

    return data


def flatten_redemptions(data):

    member_id = data["member_id"]

    if not str(member_id).strip():
        raise ValueError("Member ID cannot be empty.")

    feed_date = validate_date(data["feed_date"], "feed_date")

    records = []

    required_transaction_fields = [
        "txn_id",
        "txn_date",
        "partner",
        "miles_redeemed",
        "status"
    ]

    for index, redemption in enumerate(data["redemptions"], start=1):

        if not isinstance(redemption, dict):
            raise ValueError(
                f"Invalid redemption record at index {index}"
            )

        for field in required_transaction_fields:

            if field not in redemption or redemption[field] is None:
                raise ValueError(
                    f"Missing field '{field}' in redemption record {index}"
                )

        txn_id = str(redemption["txn_id"]).strip()
        partner = str(redemption["partner"]).strip()
        status = str(redemption["status"]).strip()

        if not txn_id or not partner or not status:
            raise ValueError(
                f"Empty required value in redemption record {index}"
            )

        txn_date = validate_date(
            redemption["txn_date"], "txn_date"
        )

        try:
            miles = int(redemption["miles_redeemed"])

        except (ValueError, TypeError):
            raise ValueError(
                f"Invalid miles_redeemed in record {index}"
            )

        if miles < 0:
            raise ValueError(
                f"Negative miles_redeemed in record {index}"
            )

        records.append({
            "MEMBER_ID": str(member_id),
            "FEED_DATE": feed_date,
            "TXN_ID": txn_id,
            "TXN_DATE": txn_date,
            "PARTNER": partner,
            "MILES_REDEEMED": miles,
            "STATUS": status
        })

    transaction_ids = [record["TXN_ID"] for record in records]

    if len(transaction_ids) != len(set(transaction_ids)):
        raise ValueError("Duplicate transaction IDs found in JSON.")

    return records


def main():

    try:
        data = read_json_file()
        records = flatten_redemptions(data)

        columns = [
            "MEMBER_ID",
            "FEED_DATE",
            "TXN_ID",
            "TXN_DATE",
            "PARTNER",
            "MILES_REDEEMED",
            "STATUS"
        ]

        df = pd.DataFrame(records, columns=columns)

        print("\nFlattened Redemption Data:")
        print(df.to_string(index=False))

        df.to_csv(OUTPUT_FILE, index=False)

        print("\nRedemption JSON flattened successfully!")
        print(f"Total transactions: {len(df)}")
        print(f"Output saved at: {OUTPUT_FILE}")

    except Exception as error:
        print("Redemption processing failed:", error)
        raise


if __name__ == "__main__":
    main()
