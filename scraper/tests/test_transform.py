from datetime import date

import pytest

from scraper.services.transform import apply_operations


@pytest.fixture
def rows():
    return [
        {"Name": " alice ", "Amount": "$1,200.00", "Date": "03/14/2024", "City": "Austin, TX"},
        {"Name": "BOB", "Amount": "($50)", "Date": "2024-03-15", "City": "Dallas, TX"},
        {"Name": "alice", "Amount": "$1,200.00", "Date": "03/14/2024", "City": "Austin, TX"},
    ]


def test_full_pipeline(rows):
    result = apply_operations(
        rows,
        [
            {"operation": "rename", "from": "Name", "to": "name"},
            {"operation": "rename", "from": "Amount", "to": "amount"},
            {"operation": "rename", "from": "Date", "to": "date"},
            {"operation": "strip", "columns": ["name"]},
            {"operation": "lower", "columns": ["name"]},
            {"operation": "map", "column": "amount", "type": "currency"},
            {"operation": "map", "column": "date", "type": "date"},
            {
                "operation": "split",
                "column": "City",
                "separator": ", ",
                "targets": ["city", "state"],
            },
            {"operation": "dedupe", "columns": ["name", "date", "amount"]},
            {"operation": "sort", "by": ["name"]},
            {"operation": "filter", "column": "amount", "op": "gt", "value": 0},
            {"operation": "validate", "required": ["name", "amount"]},
        ],
    )
    assert result == [
        {
            "name": "alice",
            "amount": 1200.0,
            "date": date(2024, 3, 14),
            "city": "Austin",
            "state": "TX",
        }
    ]


def test_unknown_operation_raises():
    with pytest.raises(ValueError, match="Unknown operation"):
        apply_operations([], [{"operation": "explode"}])


def test_validate_can_drop_rows():
    result = apply_operations(
        [{"a": 1}, {"a": None}],
        [{"operation": "validate", "required": ["a"], "on_error": "drop"}],
    )
    assert result == [{"a": 1}]
