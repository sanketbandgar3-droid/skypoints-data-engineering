
import json
import os
import pandas as pd

# Project root directory
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# JSON file path
json_file = os.path.join(BASE_DIR, "Data", "redemption_feed.json")

# Read JSON file
with open(json_file, "r", encoding="utf-8") as file:
    data = json.load(file)

# Extract member-level details
member_id = data["member_id"]
feed_date = data["feed_date"]

# Flatten redemption transactions
records = []

for redemption in data["redemptions"]:
    records.append({
        "MEMBER_ID": member_id,
        "FEED_DATE": feed_date,
        "TXN_ID": redemption["txn_id"],
        "TXN_DATE": redemption["txn_date"],
        "PARTNER": redemption["partner"],
        "MILES_REDEEMED": redemption["miles_redeemed"],
        "STATUS": redemption["status"]
    })

# Convert to DataFrame
df = pd.DataFrame(records)

print("Flattened Redemption Data:")
print(df.to_string(index=False))

# Save flattened output
output_file = os.path.join(BASE_DIR, "Data", "redemption_flattened.csv")
df.to_csv(output_file, index=False)

print("\nRedemption JSON flattened successfully!")
print(f"Output saved at: {output_file}")
