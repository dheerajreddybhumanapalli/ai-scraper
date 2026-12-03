import csv
import json
from pathlib import Path

from bs4 import BeautifulSoup


def read_text(path):
    return Path(path).read_text(encoding="utf-8", errors="replace")


def read_records(path):
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return _read_csv(path)
    if suffix == ".json":
        return _read_json(path)
    if suffix in {".jsonl", ".ndjson"}:
        return _read_jsonl(path)
    if suffix in {".xlsx", ".xlsm"}:
        return _read_xlsx(path)
    if suffix == ".pdf":
        return _read_pdf(path)
    if suffix in {".html", ".htm"}:
        return _read_html(path)
    return [{"text": read_text(path)}]


def _read_csv(path):
    with path.open(newline="", encoding="utf-8-sig", errors="replace") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def _read_json(path):
    payload = json.loads(read_text(path))
    if isinstance(payload, list):
        return [row for row in payload if isinstance(row, dict)]
    if isinstance(payload, dict):
        for key in ("data", "results", "records", "items"):
            if isinstance(payload.get(key), list):
                return [row for row in payload[key] if isinstance(row, dict)]
        return [payload]
    return []


def _read_jsonl(path):
    rows = []
    for line in read_text(path).splitlines():
        line = line.strip()
        if line:
            value = json.loads(line)
            if isinstance(value, dict):
                rows.append(value)
    return rows


def _read_xlsx(path):
    from openpyxl import load_workbook

    workbook = load_workbook(filename=str(path), read_only=True, data_only=True)
    sheet = workbook.active
    rows = sheet.iter_rows(values_only=True)
    try:
        headers = [
            str(value).strip() if value is not None else f"column_{i}"
            for i, value in enumerate(next(rows))
        ]
    except StopIteration:
        return []
    records = []
    for row in rows:
        if row is None or all(value is None for value in row):
            continue
        records.append({headers[i]: row[i] for i in range(min(len(headers), len(row)))})
    return records


def _read_pdf(path):
    import pdfplumber

    pages = []
    with pdfplumber.open(str(path)) as pdf:
        for number, page in enumerate(pdf.pages, start=1):
            pages.append({"page": number, "text": page.extract_text() or ""})
    return pages


def _read_html(path):
    soup = BeautifulSoup(read_text(path), "lxml")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return [{"text": soup.get_text(" ", strip=True)}]
