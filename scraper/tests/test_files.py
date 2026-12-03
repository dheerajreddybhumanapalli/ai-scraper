from scraper.services.files import read_records


def test_csv(csv_file):
    assert read_records(csv_file) == [
        {"name": "Alice", "amount": "10"},
        {"name": "Bob", "amount": "20"},
    ]


def test_json(json_file):
    assert read_records(json_file) == [{"name": "Alice"}, {"name": "Bob"}]


def test_xlsx(xlsx_file):
    assert read_records(xlsx_file) == [
        {"name": "Alice", "amount": 10},
        {"name": "Bob", "amount": 20},
    ]


def test_html_text_extraction(html_file):
    rows = read_records(html_file)
    assert rows == [{"text": "Title Body text"}]
