from scraper.services.browser import Browser


class FakeDriver:
    def __init__(self):
        self.page_source = "<html>js</html>"
        self.url = None
        self.quit_called = False

    def get(self, url):
        self.url = url

    def set_page_load_timeout(self, value):
        self.timeout = value

    def quit(self):
        self.quit_called = True


def test_browser_navigates_and_closes(monkeypatch):
    fake = FakeDriver()
    browser = Browser(headless=True)
    monkeypatch.setattr(Browser, "driver", property(lambda self: fake))
    assert browser.navigate("https://example.gov/") == "<html>js</html>"
    assert fake.url == "https://example.gov/"
    browser._driver = fake
    browser.close()
    assert fake.quit_called is True
