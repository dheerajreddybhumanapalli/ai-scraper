import responses

from scraper.services.fetch import Fetcher, FetchError


def make_fetcher(**kwargs):
    kwargs.setdefault("backoff", 0)
    kwargs.setdefault("sleep", lambda _seconds: None)
    return Fetcher(**kwargs)


@responses.activate
def test_retries_server_errors_then_succeeds():
    responses.add(responses.GET, "https://example.gov/data", status=500)
    responses.add(responses.GET, "https://example.gov/data", body="ok", status=200)
    fetcher = make_fetcher(retries=2)
    assert fetcher.get("https://example.gov/data").text == "ok"
    assert len(responses.calls) == 2


@responses.activate
def test_failure_raises_fetch_error():
    responses.add(responses.GET, "https://example.gov/missing", status=404)
    fetcher = make_fetcher(retries=1)
    try:
        fetcher.get("https://example.gov/missing")
    except FetchError as exc:
        assert "missing" in str(exc)
    else:
        raise AssertionError("FetchError not raised")


@responses.activate
def test_download_writes_file(tmp_path):
    responses.add(responses.GET, "https://example.gov/file.csv", body=b"a,b\n1,2\n")
    fetcher = make_fetcher()
    path = fetcher.download("https://example.gov/file.csv", tmp_path / "out" / "file.csv")
    assert path.read_bytes() == b"a,b\n1,2\n"


@responses.activate
def test_links_and_pagination():
    html = '<html><body><a href="/a">A</a><a href="/b">B</a></body></html>'
    responses.add(responses.GET, "https://example.gov/", body=html, status=200)
    fetcher = make_fetcher()
    soup = fetcher.html("https://example.gov/")
    assert fetcher.links(soup, "a", base_url="https://example.gov/") == [
        "https://example.gov/a",
        "https://example.gov/b",
    ]
    assert fetcher.paginate("https://example.gov/list?page={page}", 1, 3) == [
        "https://example.gov/list?page=1",
        "https://example.gov/list?page=2",
        "https://example.gov/list?page=3",
    ]
