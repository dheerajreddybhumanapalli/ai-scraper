from pathlib import Path

from django.conf import settings


class Browser:
    """Thin Selenium wrapper. Imported lazily so tests never need Chrome."""

    def __init__(self, proxy_url="", user_agent="", headless=True, page_load_timeout=60):
        self.proxy_url = proxy_url
        self.user_agent = user_agent
        self.headless = headless
        self.page_load_timeout = page_load_timeout
        self._driver = None

    @property
    def driver(self):
        if self._driver is None:
            import os

            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options

            options = Options()
            if self.headless:
                options.add_argument("--headless=new")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--disable-gpu")
            if self.user_agent:
                options.add_argument(f"--user-agent={self.user_agent}")
            if self.proxy_url:
                options.add_argument(f"--proxy-server={self.proxy_url}")
            service = None
            executable = os.environ.get("CHROMEDRIVER_PATH", "/usr/bin/chromedriver")
            if Path(executable).exists():
                from selenium.webdriver.chrome.service import Service

                service = Service(executable_path=executable)
            self._driver = webdriver.Chrome(service=service, options=options)
            self._driver.set_page_load_timeout(self.page_load_timeout)
        return self._driver

    def navigate(self, url, wait_selector=None):
        self.driver.get(url)
        if wait_selector:
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait

            WebDriverWait(self.driver, 20).until(
                lambda d: d.find_elements(By.CSS_SELECTOR, wait_selector)
            )
        return self.driver.page_source

    def html(self):
        return self.driver.page_source

    def click(self, selector):
        from selenium.webdriver.common.by import By

        self.driver.find_element(By.CSS_SELECTOR, selector).click()

    def fill(self, selector, text):
        from selenium.webdriver.common.by import By

        element = self.driver.find_element(By.CSS_SELECTOR, selector)
        element.clear()
        element.send_keys(text)

    def screenshot(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.driver.save_screenshot(str(path))
        return path

    def close(self):
        if self._driver is not None:
            self._driver.quit()
            self._driver = None

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        self.close()