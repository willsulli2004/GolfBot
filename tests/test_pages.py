import pytest

from golfbot import pages
from tests import fakesite


def test_cloudflare_wait_page_looks_blocked():
    assert pages.looks_blocked("Just a moment...", fakesite.BLOCKED)


def test_captcha_frame_looks_blocked():
    html = '<html><body><iframe src="https://www.google.com/recaptcha/api2/anchor"></iframe></body></html>'
    assert pages.looks_blocked("Sign in", html)


def test_login_page_does_not_look_blocked():
    assert not pages.looks_blocked("Fake Club - Sign in", fakesite.LOGIN)


def test_site_date_is_month_day_year():
    assert pages.site_date("2027-01-23") == "01/23/2027"


def test_site_date_refuses_v1_format():
    with pytest.raises(ValueError):
        pages.site_date("01/23/2027")


@pytest.mark.browser
@pytest.mark.parametrize("path, state", [
    ("/login.aspx", pages.LOGIN),
    ("/member.aspx", pages.MEMBER),
    ("/teetimes", pages.FORM),
    ("/teetimes/search", pages.TIMES),
    ("/teetimes/checkout", pages.CHECKOUT),
    ("/teetimes/confirmation", pages.CONFIRMATION),
    ("/news", pages.UNKNOWN),
])
def test_detect_names_each_fake_page(driver, site, path, state):
    driver.get(site.url + path)
    assert pages.detect(driver) == state


@pytest.mark.browser
def test_found_counts_every_v1_selector(driver, site):
    driver.get(site.url + "/teetimes/search")
    found = pages.found(driver)
    assert found["time"] == 3
    assert found["view_button"] == 3
    assert found["buy"] == 0
    assert set(found) == set(pages.V1)
