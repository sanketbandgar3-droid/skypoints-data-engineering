
import pytest

from src.parse_redemption import flatten_redemptions


def valid_data():
    return {
        "member_id": "223457",
        "feed_date": "20240115",
        "redemptions": [
            {
                "txn_id": "RX10091",
                "txn_date": "20240110",
                "partner": "AeroLink",
                "miles_redeemed": 12000,
                "status": "COMPLETED"
            },
            {
                "txn_id": "RX10092",
                "txn_date": "20240113",
                "partner": "SkyPoints",
                "miles_redeemed": 5000,
                "status": "PENDING"
            }
        ]
    }


def test_flatten_redemptions_count():
    records = flatten_redemptions(valid_data())
    assert len(records) == 2


def test_flatten_redemptions_member_id():
    records = flatten_redemptions(valid_data())
    assert records[0]["MEMBER_ID"] == "223457"


def test_flatten_redemptions_transaction_id():
    records = flatten_redemptions(valid_data())
    assert records[0]["TXN_ID"] == "RX10091"


def test_flatten_redemptions_miles():
    records = flatten_redemptions(valid_data())
    assert records[0]["MILES_REDEEMED"] == 12000


def test_invalid_feed_date():
    data = valid_data()
    data["feed_date"] = "20241350"

    with pytest.raises(ValueError):
        flatten_redemptions(data)


def test_missing_transaction_field():
    data = valid_data()
    del data["redemptions"][0]["txn_id"]

    with pytest.raises(ValueError):
        flatten_redemptions(data)


def test_negative_miles_rejected():
    data = valid_data()
    data["redemptions"][0]["miles_redeemed"] = -100

    with pytest.raises(ValueError, match="Negative miles"):
        flatten_redemptions(data)


def test_duplicate_transaction_id_rejected():
    data = valid_data()
    data["redemptions"][1]["txn_id"] = "RX10091"

    with pytest.raises(ValueError, match="Duplicate transaction"):
        flatten_redemptions(data)
