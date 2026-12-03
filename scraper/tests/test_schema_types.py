from datetime import date

from scraper.services.schema_types import (
    Boolean,
    Currency,
    Date,
    Integer,
    String,
    columns_from_specs,
    es_mapping,
    key_for_record,
    record_from_columns,
    to_es_document,
)


def test_string_and_number_coercion():
    assert String("x").coerce(420) == "420"
    assert String("x").coerce("  hello  ") == "hello"
    assert Currency("amount").coerce("$1,234.50") == 1234.50
    assert Currency("amount").coerce("($1,234.50)") == -1234.50
    assert Currency("amount").coerce("n/a") is None
    assert Integer("n").coerce("12.6") == 13


def test_date_and_boolean_coercion():
    assert Date("d").coerce("03/14/2024") == date(2024, 3, 14)
    assert Date("d").coerce("2024-03-14") == date(2024, 3, 14)
    assert Date("d").coerce("not a date") is None
    assert Boolean("b").coerce("YES") is True
    assert Boolean("b").coerce("0") is False


def test_record_key_and_mapping():
    columns = columns_from_specs(
        [
            {"name": "id", "type": "string", "key": True},
            {"name": "amount", "type": "currency", "index": False},
        ]
    )
    record = record_from_columns(columns, {"id": 42, "amount": "$5"})
    assert record == {"id": "42", "amount": 5.0}
    assert key_for_record(columns, record) == key_for_record(columns, {"id": 42, "amount": 99})
    assert es_mapping(columns)["properties"]["amount"] == {"type": "float", "index": False}
    assert to_es_document({"d": date(2024, 1, 2)}) == {"d": "2024-01-02"}
