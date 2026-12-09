
import json
import pandas as pd

from pathlib import Path
from datetime import datetime


# 1. Project paths
BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = BASE_DIR / "Data" / "redemption_feed.json"
OUTPUT_FILE = BASE_DIR / "Data" / "redemption_flattened.csv"


# 2. Date validation
def validate_date(value, field_name):

    try:
        datetime.strptime(value, "%Y%m%d")
        return value

    except (ValueError, TypeError):
        raise ValueError(
            f"Invalid {field_name}: {value}. Expected YYYYMMDD."
        )


# 3. Read and validate JSON
def read_json_file():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Redemption JSON file not found: {INPUT_FILE}"
        )

    try:
        with open(INPUT_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

    except json.JSONDecodeError as error:
        raise ValueError(
            f"Invalid JSON format: {error}"
        )

    required_fields = [
        "member_id",
        "feed_date",
        "redemptions"
    ]

    for field in required_fields:

        if field not in data or data[field] is None:
            raise ValueError(
                f"Missing required field: {field}"
            )

    if not isinstance(data["redemptions"], list):
        raise ValueError(
            "Redemptions must be a JSON array."
        )

    return data


# 4. Flatten redemption transactions
def flatten_redemptions(data):

    member_id = data["member_id"]
    feed_date = validate_date(
        data["feed_date"], "feed_date"
    )

    records = []

    required_transaction_fields = [
        "txn_id",
        "txn_date",
        "partner",
        "miles_redeemed",
        "status"
    ]

    for index, redemption in enumerate(
        data["redemptions"], start=1
    ):

        for field in required_transaction_fields:

            if field not in redemption or redemption[field] is None:
                raise ValueError(
                    f"Missing field '{field}' "
                    f"in redemption record {index}"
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

        records.append({
            "MEMBER_ID": str(member_id),
            "FEED_DATE": feed_date,
            "TXN_ID": redemption["txn_id"],
            "TXN_DATE": txn_date,
            "PARTNER": redemption["partner"],
            "MILES_REDEEMED": miles,
            "STATUS": redemption["status"]
        })

    return records


# 5. Main execution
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

        df.to_csv(
            OUTPUT_FILE,
            index=False
        )

        print("\nRedemption JSON flattened successfully!")
        print(f"Total transactions: {len(df)}")
        print(f"Output saved at: {OUTPUT_FILE}")

    except Exception as error:

        print("Redemption processing failed:", error)
        raise


if __name__ == "__main__":
    main()
