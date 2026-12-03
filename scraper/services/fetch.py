import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from django.conf import settings


class FetchError(Exception):
    pass


class Fetcher:
    """HTTP client with retries, proxy, user-agent and file download support."""

    def __init__(
        self,
        proxy_url="",
        user_agent="",
        timeout=None,
        retries=None,
        backoff=1.5,
        session=None,
        sleep=time.sleep,
    ):
        self.proxy_url = proxy_url
        self.user_agent = user_agent or "Mozilla/5.0 (compatible; ScraperPlatform/1.0)"
        self.timeout = timeout or settings.HTTP_TIMEOUT
        self.retries = settings.HTTP_RETRIES if retries is None else retries
        self.backoff = backoff
        self.sleep = sleep
        self.session = session or requests.Session()

    def _headers(self, headers=None):
        merged = {"User-Agent": self.user_agent, "Accept": "*/*"}
        merged.update(headers or {})
        return merged

    def _proxies(self):
        if not self.proxy_url:
            return None
        return {"http": self.proxy_url, "https": self.proxy_url}

    def request(self, method, url, **kwargs):
        last_error = None
        for attempt in range(self.retries + 1):
            try:
                response = self.session.request(
                    method,
                    url,
                    timeout=self.timeout,
                    headers=self._headers(kwargs.pop("headers", None)),
                    proxies=self._proxies(),
                    **kwargs,
                )
                if response.status_code >= 500 and attempt < self.retries:
                    last_error = FetchError(f"HTTP {response.status_code} from {url}")
                    self.sleep(self.backoff**attempt)
                    continue
                response.raise_for_status()
                return response
            except requests.RequestException as exc:
                last_error = exc
                if attempt >= self.retries:
                    break
                self.sleep(self.backoff**attempt)
        raise FetchError(f"Request failed after {self.retries + 1} attempts: {url}") from last_error

    def get(self, url, **kwargs):
        return self.request("GET", url, **kwargs)

    def post(self, url, **kwargs):
        return self.request("POST", url, **kwargs)

    def download(self, url, destination):
        response = self.get(url, stream=True)
        path = Path(destination)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=65536):
                if chunk:
                    handle.write(chunk)
        return path

    def html(self, url):
        return BeautifulSoup(self.get(url).content, "lxml")

    def links(self, soup, selector, base_url=""):
        found = []
        for node in soup.select(selector):
            href = node.get("href")
            if not href:
                continue
            if base_url:
                from urllib.parse import urljoin

                href = urljoin(base_url, href)
            if href not in found:
                found.append(href)
        return found

    def paginate(self, template, start, end, step=1):
        """Build page URLs from a template containing {page} or a printf-style %s."""
        urls = []
        for page in range(start, end + 1, step):
            if "{page}" in template:
                urls.append(template.format(page=page))
            else:
                urls.append(template % page)
        return urls
