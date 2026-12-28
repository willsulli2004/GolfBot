import random
import re

import pytest

from golfbot import browser


def test_user_agent_is_desktop_chrome_of_the_installed_major():
    ua = browser.user_agent("159.0.8154.112", random.Random(1))
    assert re.fullmatch(r"Mozilla/5\.0 \((Windows NT 10\.0; Win64; x64|Macintosh; Intel Mac OS X 10_15_7|"
                        r"X11; Linux x86_64)\) AppleWebKit/537\.36 \(KHTML, like Gecko\) "
                        r"Chrome/159\.0\.0\.0 Safari/537\.36", ua)


def test_user_agent_varies_between_runs():
    agents = {browser.user_agent("159.0.8154.112", random.Random(seed)) for seed in range(30)}
    assert len(agents) == 3


def test_chrome_version_reads_the_number():
    assert browser.parse_version("Google Chrome 159.0.8154.112 \n") == "159.0.8154.112"


@pytest.mark.browser
def test_started_browser_shows_a_desktop_user_agent_not_headless(driver, site):
    driver.get(site.url + "/news")
    ua = driver.execute_script("return navigator.userAgent")
    assert "Headless" not in ua
    assert re.search(r"\((Windows NT|Macintosh|X11)", ua)
    major = driver.capabilities["browserVersion"].split(".")[0]
    assert "Chrome/%s.0.0.0" % major in ua


@pytest.mark.browser
def test_started_browser_does_not_say_it_is_automated(driver, site):
    driver.get(site.url + "/news")
    assert not driver.execute_script("return navigator.webdriver")
