import csv
import io
import json
import re
from pathlib import Path

from langchain_core.tools import tool

from scraper.agents.context import get_context
from scraper.services.files import read_records


def _store_text(context, key, text):
    context.memory.set(context.job.id, key, text)


@tool
def navigate_to_url(url: str, wait_selector: str = "") -> str:
    """Open a URL in a real browser and store the rendered HTML in memory.

    Use for pages that need JavaScript. The HTML is stored under key
    'current_html'. Returns a short summary, never the page itself.
    """
    context = get_context()
    html = context.browser.navigate(url, wait_selector or None)
    _store_text(context, "current_html", html)
    return f"Fetched {len(html)} characters from {url}; HTML stored in key current_html"


@tool
def http_request(url: str, method: str = "GET", body_json: str = "", headers_json: str = "") -> str:
    """Perform a plain HTTP request and store the response body in memory.

    Use for APIs, CSV/JSON endpoints and static HTML. The body is stored under
    key 'current_response'. Returns status code and length only.
    """
    context = get_context()
    headers = json.loads(headers_json) if headers_json else {}
    method = method.upper()
    if method == "GET":
        response = context.fetcher.get(url, headers=headers)
    else:
        body = json.loads(body_json) if body_json else None
        response = context.fetcher.post(url, json=body, headers=headers)
    text = response.text
    _store_text(context, "current_response", text)
    return f"HTTP {response.status_code}: {len(text)} characters stored in key current_response"


@tool
def download_file(url: str, filename: str = "") -> str:
    """Download a file into the job directory and return its absolute path.

    The path is also stored in memory under key 'last_download_path'.
    """
    context = get_context()
    if not filename:
        filename = (
            re.sub(r"[^A-Za-z0-9._-]+", "_", url.split("?")[0].rsplit("/", 1)[-1]) or "download"
        )
    destination = Path(context.output_dir) / filename
    path = context.fetcher.download(url, destination)
    context.memory.set(context.job.id, "last_download_path", str(path))
    return str(path)


@tool
def read_file(path: str, memory_key: str = "file_records") -> str:
    """Parse a local CSV, JSON, JSONL, XLSX, PDF or HTML file into records.

    Records are stored in memory under memory_key (default 'file_records').
    PDFs are stored as page text records for AI extraction.
    """
    context = get_context()
    records = read_records(path)
    context.memory.set(context.job.id, memory_key, records)
    return f"Read {len(records)} records from {path} into key {memory_key}"


@tool
def parse_response(
    format: str = "auto", source_key: str = "current_response", output_key: str = "extracted_data"
) -> str:
    """Parse a stored HTTP response body into a list of records.

    format: auto | json | csv. JSON may be a list or an object containing
    'results', 'data', 'records' or 'items'. Records are stored under output_key.
    """
    context = get_context()
    text = context.memory.get(context.job.id, source_key)
    if not isinstance(text, str) or not text.strip():
        return f"Error: memory key {source_key!r} does not contain text"
    chosen = format.lower()
    if chosen == "auto":
        chosen = "json" if text.lstrip()[:1] in "[{" else "csv"
    try:
        if chosen == "json":
            payload = json.loads(text)
            if isinstance(payload, list):
                records = payload
            elif isinstance(payload, dict):
                records = next(
                    (
                        payload[key]
                        for key in ("results", "data", "records", "items")
                        if isinstance(payload.get(key), list)
                    ),
                    [payload],
                )
            else:
                return "Error: JSON response is not an object or array"
        else:
            records = list(csv.DictReader(io.StringIO(text)))
    except (json.JSONDecodeError, csv.Error) as exc:
        return f"Error: could not parse response: {exc}"
    context.memory.set(context.job.id, output_key, records)
    return f"Parsed {len(records)} records into key {output_key}"
