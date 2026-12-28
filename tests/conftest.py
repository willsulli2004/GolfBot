import os

import pytest

from tests.fakesite import FakeSite


@pytest.fixture
def site():
    with FakeSite() as s:
        yield s


@pytest.fixture(scope="session")
def browser():
    """One headless Chrome for the whole test run, started the way the bot starts it."""
    if not (os.environ.get("CHROME_BIN") and os.environ.get("CHROMEDRIVER_BIN")):
        pytest.skip("no Chrome: set CHROME_BIN and CHROMEDRIVER_BIN, or run the tests in the image")
    from golfbot.browser import start_browser

    driver = start_browser(headless=True)
    yield driver
    driver.quit()


@pytest.fixture
def driver(browser):
    browser.delete_all_cookies()
    yield browser
    browser.get("about:blank")
    browser.delete_all_cookies()
