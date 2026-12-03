import pytest
from openpyxl import Workbook


@pytest.fixture(autouse=True)
def _isolated_media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    settings.JOB_ROOT = tmp_path / "jobs"
    yield


@pytest.fixture
def csv_file(tmp_path):
    path = tmp_path / "records.csv"
    path.write_text("name,amount\nAlice,10\nBob,20\n", encoding="utf-8")
    return path


@pytest.fixture
def json_file(tmp_path):
    path = tmp_path / "records.json"
    path.write_text('{"results": [{"name": "Alice"}, {"name": "Bob"}]}', encoding="utf-8")
    return path


@pytest.fixture
def xlsx_file(tmp_path):
    path = tmp_path / "records.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["name", "amount"])
    sheet.append(["Alice", 10])
    sheet.append(["Bob", 20])
    workbook.save(path)
    return path


@pytest.fixture
def html_file(tmp_path):
    path = tmp_path / "page.html"
    path.write_text(
        "<html><head><style>x{}</style></head><body><h1>Title</h1><p>Body text</p></body></html>",
        encoding="utf-8",
    )
    return path
